# 通知機能

言語:

- 日本語（このページ）
- English: [notification.md](notification.md)
- 한국어: [notification.ko.md](notification.ko.md)

← [マニュアルトップに戻る](index.ja.md)

---

## 目次

- [Android](#android)
  - [AndroidNotificationManager](#androidnotificationmanager)
  - [1.x からの変更点](#1x-からの変更点)
  - [セットアップ](#セットアップ)
    - [権限とコンポーネント](#権限とコンポーネント)
    - [初期化](#初期化)
    - [マネージャーの取得](#マネージャーの取得)
  - [パーミッション](#パーミッション)
    - [権限の状態を確認する](#権限の状態を確認する)
    - [権限をリクエストする（コールバック）](#権限をリクエストするコールバック)
    - [権限をリクエストする（コルーチン）](#権限をリクエストするコルーチン)
    - [権限リクエストをキャンセルする](#権限リクエストをキャンセルする)
    - [設定画面を開く](#設定画面を開く)
  - [チャンネル管理](#チャンネル管理)
  - [基本的な通知操作](#基本的な通知操作)
  - [通知スタイル](#通知スタイル)
  - [プラットフォームオプション](#プラットフォームオプション)
  - [カスタムビュースタイル](#カスタムビュースタイル)
  - [グループ通知](#グループ通知)
  - [インタラクション](#インタラクション)
    - [イベントの受け取り](#イベントの受け取り)
    - [本体タップイベント](#本体タップイベント)
    - [アクションボタン](#アクションボタン)
    - [DeleteIntent（削除イベント）](#deleteintent削除イベント)
    - [FullScreenIntent（フルスクリーン表示）](#fullscreenintentフルスクリーン表示)
  - [進捗通知](#進捗通知)
  - [フォアグラウンドサービス通知](#フォアグラウンドサービス通知)
  - [スケジュール通知](#スケジュール通知)
    - [スケジュールのキャンセル](#スケジュールのキャンセル)
    - [スケジュール済み確認](#スケジュール済み確認)
    - [端末再起動後の復元](#端末再起動後の復元)
    - [1.x が保存したスケジュール](#1x-が保存したスケジュール)
  - [C ABI](#c-abi)
    - [初期化・権限・設定](#初期化権限設定)
    - [チャンネルと内容のビルダー](#チャンネルと内容のビルダー)
    - [スタイル・タップ・アクション](#スタイルタップアクション)
    - [スケジュールと進捗](#スケジュールと進捗)
    - [インタラクションと表示イベント](#インタラクションと表示イベント)
    - [通知のエラー](#通知のエラー)
- [iOS](#ios)
  - [IosNotificationManager](#iosnotificationmanager)
  - [1.x からの変更点](#1x-からの変更点-1)
  - [セットアップ](#セットアップ-1)
    - [delegate のインストール](#delegate-のインストール)
    - [起動時のリスナー登録](#起動時のリスナー登録)
  - [パーミッション](#パーミッション-1)
    - [通知権限をリクエストする](#通知権限をリクエストする)
    - [権限の確認](#権限の確認)
    - [認証ステータスの取得](#認証ステータスの取得)
    - [通知設定を開く](#通知設定を開く)
  - [通知の表示](#通知の表示)
    - [即時表示](#即時表示)
    - [添付ファイル付き即時表示](#添付ファイル付き即時表示)
    - [時間間隔トリガー](#時間間隔トリガー)
    - [カレンダートリガー](#カレンダートリガー)
    - [位置情報トリガー](#位置情報トリガー)
  - [更新・キャンセル・削除](#更新キャンセル削除)
  - [スケジュール通知](#スケジュール通知-1)
    - [スケジュールのキャンセル](#スケジュールのキャンセル-1)
  - [クエリ](#クエリ)
  - [バッジ](#バッジ)
  - [カテゴリとアクション](#カテゴリとアクション)
    - [カテゴリの登録](#カテゴリの登録)
    - [カテゴリの削除](#カテゴリの削除)
  - [通知イベント](#通知イベント)
    - [リスナーの追加と削除](#リスナーの追加と削除)
    - [起動時の応答](#起動時の応答)
    - [ほかの通知と以前の delegate](#ほかの通知と以前の-delegate)
  - [エラーと async 形式](#エラーと-async-形式)
    - [userInfo の確認](#userinfo-の確認)
    - [フォアグラウンドからの権限と設定](#フォアグラウンドからの権限と設定)
    - [エラーケース](#エラーケース)
  - [C ABI](#c-abi-1)
    - [delegate のインストールとイベントの受け取り](#delegate-のインストールとイベントの受け取り)
    - [権限と設定](#権限と設定)
    - [内容のビルダー・表示・スケジュール](#内容のビルダー表示スケジュール)
    - [削除と一覧](#削除と一覧)
    - [バッジとカテゴリ](#バッジとカテゴリ)
    - [エラー値と Swift の API](#エラー値と-swift-の-api)
- [Windows](#windows)
  - [NativeToolkit::Notification](#nativetoolkitnotification)
  - [セットアップ](#セットアップ-2)
    - [Package.appxmanifest（パッケージ済みアプリ）](#packageappxmanifestパッケージ済みアプリ)
    - [Manager の作成 パッケージ済みアプリ](#manager-の作成-パッケージ済みアプリ)
    - [Manager の作成 パッケージ無しアプリ](#manager-の作成-パッケージ無しアプリ)
    - [終了](#終了)
  - [初期化 / 設定](#初期化--設定)
    - [通知設定の取得](#通知設定の取得)
    - [通知設定を開く](#通知設定を開く-1)
  - [通知の表示](#通知の表示-1)
    - [基本](#基本)
    - [ボタン付き](#ボタン付き)
    - [画像付き](#画像付き)
    - [入力付き](#入力付き)
    - [進捗バー付き](#進捗バー付き)
    - [有効期限付き](#有効期限付き)
    - [サウンド付き](#サウンド付き)
  - [スケジュール通知](#スケジュール通知-2)
    - [スケジュールのキャンセル](#スケジュールのキャンセル-2)
  - [進捗の更新](#進捗の更新)
  - [バッジ](#バッジ-1)
  - [削除 / クエリ](#削除--クエリ)
    - [全通知の取得](#全通知の取得)
    - [ID 指定削除](#id-指定削除)
    - [タグ指定削除](#タグ指定削除)
    - [全削除](#全削除)
  - [活性化ハンドラー](#活性化ハンドラー)
  - [エラーコード](#エラーコード)
  - [C ABI](#c-abi-2)
    - [ランタイム・マネージャー・活性化](#ランタイムマネージャー活性化)
    - [内容の組み立て・表示・予約](#内容の組み立て表示予約)
    - [進捗・バッジ・OS の設定](#進捗バッジos-の設定)
    - [一覧と削除](#一覧と削除)
- [macOS](#macos)
  - [MacNotificationManager](#macnotificationmanager)
  - [1.x からの変更点](#1x-からの変更点-2)
  - [セットアップ](#セットアップ-3)
    - [delegate のインストール](#delegate-のインストール-1)
    - [起動時のリスナー登録](#起動時のリスナー登録-1)
    - [ほかの通知と以前の delegate](#ほかの通知と以前の-delegate-1)
  - [パーミッション](#パーミッション-2)
    - [通知権限をリクエストする](#通知権限をリクエストする-1)
    - [権限の確認](#権限の確認-1)
    - [認証ステータスの取得](#認証ステータスの取得-1)
    - [通知設定を開く](#通知設定を開く-2)
    - [通知権限のリセット（macOS 26.3）](#通知権限のリセットmacos-263)
  - [通知の表示](#通知の表示-2)
    - [即時表示](#即時表示-1)
    - [時間間隔トリガー](#時間間隔トリガー-1)
    - [カレンダートリガー](#カレンダートリガー-1)
  - [更新・キャンセル・削除](#更新キャンセル削除-1)
  - [スケジュール通知](#スケジュール通知-3)
    - [スケジュールのキャンセル](#スケジュールのキャンセル-3)
  - [クエリ](#クエリ-1)
  - [バッジ](#バッジ-2)
  - [カテゴリとアクション](#カテゴリとアクション-1)
    - [カテゴリの登録](#カテゴリの登録-1)
    - [カテゴリの削除](#カテゴリの削除-1)
  - [通知イベント](#通知イベント-1)
    - [ハンドラーの追加と削除](#ハンドラーの追加と削除)
    - [起動時の応答](#起動時の応答-1)
  - [エラーと async 形式](#エラーと-async-形式-1)
    - [async 形式](#async-形式)
    - [権限リクエストの形式](#権限リクエストの形式)
    - [エラーケース](#エラーケース-1)
  - [C ABI](#c-abi-3)
    - [delegate のインストールとイベントの受け取り](#delegate-のインストールとイベントの受け取り-1)
    - [権限と設定](#権限と設定-1)
    - [内容のビルダー・表示・スケジュール](#内容のビルダー表示スケジュール-1)
    - [削除と一覧](#削除と一覧-1)
    - [バッジとカテゴリ](#バッジとカテゴリ-1)
    - [エラー値と Swift の API](#エラー値と-swift-の-api-1)
---

## Android

Android 12（API 31）以降のローカル通知です。Android ライブラリ 2.0.0 は、1 つの実装の上に 2 つの公開 API を用意しています。サンプルアプリは Kotlin の API を使います。

| API | 名前 | パッケージ / ヘッダー | AAR |
|---|---|---|---|
| Kotlin の API | `AndroidNotificationManager` | `com.jonghyunkim.nativetoolkit.notification` | `android-native-toolkit-2.0.0.aar` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `android-native-toolkit-capi-2.0.0.aar` |

C ABI は、この節の最後の [C ABI](#c-abi) で説明します。1.x から移行する場合は、[1.x からの変更点](#1x-からの変更点) と [Android ライブラリを 2.0.0 へ移行する](index.ja.md#android-ライブラリを-200-へ移行する) を読んでください。

### AndroidNotificationManager

- `AndroidNotificationManager.getInstance(context)` はプロセスに 1 つのマネージャーを返します。保持するのは Application Context だけなので、どの Context を渡しても構いません。
- 通知を表示・変更・削除する操作は `Result<Unit>` を返します。例外は進捗フォアグラウンドサービスの呼び出し（`startProgress`、`updateProgress`、`completeProgress`、`stopProgress`）で、これらは `Unit` を返し、Android がサービスを拒否したときに例外を投げます。問い合わせ（`hasPermission`、`areNotificationsEnabled`、`canScheduleExactAlarms`、`isScheduled`、`getActive`）は値をそのまま返します。これらの呼び出しは同期的で、どのスレッドからでも呼べ、メインスレッドを待つことはありません。
- `schedule`、`cancelScheduled`、`cancelAllScheduled` は、保存済みのスケジュールを呼び出し元のスレッドでファイルに書き込みます。メインスレッドで呼ぶと、そこでディスクにアクセスし、別のスレッドの書き込みを待つことがあります。
- `requestPermission` は非同期です。結果はメインスレッドで届き、呼び出しの中で届くことはありません。
- `interactions` と `shown` はイベントハブ（`EventHub`）です。リスナーの追加と削除はメインスレッドでのみ行います（それ以外では `IllegalStateException`）。リスナーはメインスレッドで呼ばれ、リスナーが投げた例外は捕捉されてログに記録されます。
- `NotificationUseCases`、`NotificationPermissionHelper`、`ProgressForegroundNotifications` は 1.x の動作のまま公開されています。このページではマネージャーを使います。

---

### 1.x からの変更点

| 1.x | 2.0.0 |
|---|---|
| パッケージ `android.library.notification.*` | パッケージ `com.jonghyunkim.nativetoolkit.notification.*`。サブパッケージ（`domain.model`、`application.model`、`presentation.*`）は同じです |
| `NotificationUseCases(context)` | `AndroidNotificationManager.getInstance(context)`。操作名は同じです。`isScheduled(context, id)` は `isScheduled(id, tag)` になります |
| `NotificationPermissionHelper(activity).requestPermission { granted -> }` | `manager.requestPermission { result -> }`、または `suspend` 版。Activity は不要です |
| `openNotificationSettings()` / `openExactAlarmSettings()` | `manager.openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity)` / `manager.openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)` |
| `ProgressForegroundNotifications.start(context, command)` ほか | `manager.startProgress(command)` / `updateProgress` / `completeProgress` / `stopProgress` |
| アクションボタンと消去のための独自の `BroadcastReceiver` | `NotificationEventIntents` と `manager.interactions`（[インタラクション](#インタラクション) を参照） |
| マニフェストに書いたライブラリの `<service>` と `<receiver>` | 不要です。AAR が新しい名前で宣言します。1.x のマニュアルで追加した `android.library.*` のエントリーは削除してください |
| 1.x でスケジュールした通知 | アプリが初めて 2.0.0 で動いたときに一度だけ破棄されます（[1.x が保存したスケジュール](#1x-が保存したスケジュール) を参照） |
| 1.x が表示し、まだ画面に残っている通知 | 更新後はタップにもアクションボタンにも反応しません。指す先のレシーバーのクラス名が変わったためです。必要なら表示し直してください |

---

### セットアップ

[マニュアルトップ](index.ja.md#方法-a-maven-リポジトリ推奨) の説明に従って、AAR をアプリに追加します。

#### 権限とコンポーネント

通知に必要なものはすべて AAR が宣言しており、マニフェストのマージによってアプリに加わります。アプリ自身の `AndroidManifest.xml` に追加するものはありません。

- 権限: `POST_NOTIFICATIONS`、`RECEIVE_BOOT_COMPLETED`、`SCHEDULE_EXACT_ALARM`、`USE_FULL_SCREEN_INTENT`、`FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_DATA_SYNC`、`FOREGROUND_SERVICE_SPECIAL_USE`
- コンポーネント: 通知イベントとスケジュール通知のためのレシーバー（再起動後にスケジュールを復元するものを含みます）、通知からアプリを開くための見えない Activity、必要なときに権限ダイアログを載せる透明な Activity、進捗（`dataSync`）と通話（`specialUse`）のフォアグラウンドサービス

アプリで使わない権限を取り除く方法は、[アプリに加わる権限とコンポーネント](index.ja.md#アプリに加わる権限とコンポーネント) を参照してください。

#### 初期化

ライブラリは、アプリの起動時に AndroidX App Startup を通じて自身を初期化します。App Startup を無効にしたアプリは、最初の Activity の `onCreate` で `LibraryRuntime.ensureInitialized(activity)` を自分で呼び、その Activity を渡します。それまでの間、権限のリクエストは `Failed(NOT_INITIALIZED)` で完了します。ただし、権限がすでに許可されている場合や、端末が Android 12L（API 32）以前の場合は、初期化の前でも `Granted` で完了します。そのほかの操作は初期化なしで動きます。

```kotlin
import com.jonghyunkim.nativetoolkit.common.runtime.LibraryRuntime

// App Startup を無効にした場合だけ、最初の Activity の onCreate で呼びます。Activity を渡します。
// 渡した Activity がフォアグラウンドの Activity として扱われます。
when (LibraryRuntime.ensureInitialized(this)) {
    LibraryRuntime.InitState.DONE -> Unit        // 初期化済み（以後の呼び出しでも同じ）
    LibraryRuntime.InitState.IN_PROGRESS -> Unit // 別のスレッドが初期化中。後でもう一度呼びます
    LibraryRuntime.InitState.ERROR -> Unit       // この呼び出しは失敗し、行ったことを元に戻しました。再試行するにはもう一度呼びます
}
```

#### マネージャーの取得

```kotlin
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager

val manager = AndroidNotificationManager.getInstance(activity)
```

---

### パーミッション

#### 権限の状態を確認する

```kotlin
// 実行時の権限がない Android 12L（API 32）以前では常に true です。
val permissionGranted: Boolean = manager.hasPermission()

// ユーザーが設定でアプリの通知をオフにしていると false です。
val notificationsEnabled: Boolean = manager.areNotificationsEnabled()

// 正確なアラームが許可されているか（「アラームとリマインダー」）。
val exactAlarmAllowed: Boolean = manager.canScheduleExactAlarms()
```

リクエストの前に説明を表示すべきかどうかの判定には Activity が必要なため、`NotificationPermissionHelper` に残っています。ヘルパーは Activity の `onCreate` で作成してください。ヘルパーは Activity Result のランチャーを登録しますが、Activity がそれを受け付けるのは開始される前だけです。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.presentation.permission.NotificationPermissionHelper

class MainActivity : AppCompatActivity() {

    private lateinit var notificationPermissionHelper: NotificationPermissionHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        notificationPermissionHelper = NotificationPermissionHelper(this)
    }

    fun shouldShowRationale(): Boolean =
        notificationPermissionHelper.shouldShowPermissionRationale()
}
```

#### 権限をリクエストする（コールバック）

ライブラリは、アプリのフォアグラウンドの Activity の上にシステムのダイアログを表示します。呼び出し側は Activity を渡しません。どのスレッドからでも呼べ、リクエスト ID を返します。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.PermissionRequestResult

// リクエストは Activity の再生成を越えて続くため、結果はリクエストした画面の状態ではなく、
// 結果が届いたときに表示されている画面に渡します。
val requestId: Long = manager.requestPermission { result ->
    // メインスレッドで、ちょうど 1 回、requestPermission の中ではなく呼ばれます。
    ScreenResults.notificationStatus.deliver(when (result) {
        PermissionRequestResult.Granted -> "Notification permission granted."
        PermissionRequestResult.Denied ->
            "Notification permission is not granted. Use 'Open Notification Settings' above to enable it."
        is PermissionRequestResult.Canceled -> "Permission request ended: ${result.reason}"
        is PermissionRequestResult.Failed -> "Permission request ended: ${result.reason}"
    })
}
```

| 結果 | 条件 |
|---|---|
| `Granted` | ユーザーが許可した、すでに許可されていた、または端末が Android 12L 以前（後の 2 つではダイアログを表示しません） |
| `Denied` | ユーザーが拒否した、またはシステムが確認せずに拒否した |
| `Canceled(CancelReason.REQUESTED)` | `cancelPermissionRequest` が呼ばれた |
| `Canceled(CancelReason.HOST_DESTROYED)` | ダイアログを表示した Activity が破棄された（構成変更によるものを除く） |
| `Failed(UiUnavailableReason.NOT_FOREGROUND)` | アプリの Activity がフォアグラウンドになかった |
| `Failed(UiUnavailableReason.NOT_INITIALIZED)` | ライブラリが初期化されておらず、権限もまだ許可されていない（[初期化](#初期化) を参照） |
| `Failed(UiUnavailableReason.HOST_START_FAILED)` | ライブラリが透明なホスト Activity を開始できなかった |

`CancelReason` と `UiUnavailableReason` は `com.jonghyunkim.nativetoolkit.common.domain` にあります。

- 別のリクエストがダイアログを待っている間に行ったリクエストは、その回答を共有します。
- リクエストは Activity の構成変更を越えて続くため、リクエストした Activity がなくなった後にコールバックが来ることがあります。リクエストした画面の状態には書き込まないでください。サンプルアプリは、そのときに表示されている画面に結果を渡しています（`ScreenResults.notificationStatus`。表示中の画面が接続する小さな保持オブジェクトです）。

#### 権限をリクエストする（コルーチン）

`suspend` 版は権限が許可されているかどうかを返し、回答がないときは例外を投げます。コルーチンをキャンセルすると、リクエストもキャンセルされます。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.error.PermissionRequestDomainError

scope.launch {
    statusText = try {
        if (manager.requestPermission()) {
            "Notification permission granted (coroutine)."
        } else {
            "Notification permission is not granted (coroutine)."
        }
    } catch (e: PermissionRequestDomainError.Canceled) {
        "Permission request ended: ${e.reason}"
    } catch (e: PermissionRequestDomainError.Unavailable) {
        "Permission request ended: ${e.reason}"
    }
}
```

#### 権限リクエストをキャンセルする

リクエストは、まだ結果が出ていなければ `Canceled(REQUESTED)` で完了します。システムのダイアログが表示されている場合は、ほかのリクエストのために残ります。不明な ID は無視されます。

```kotlin
manager.cancelPermissionRequest(requestId)
```

#### 設定画面を開く

`openSettings` はアプリの設定画面の 1 つを開き、求めた画面が使えないときはアプリの詳細画面を代わりに開きます。開く元の Activity を渡します。`null` の場合は Application Context から新しいタスクで開きます。アプリがフォアグラウンドにあるかどうかは確認しません。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsOpenResult
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsTarget

// アプリの通知設定。
val opened = manager.openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity) != NotificationSettingsOpenResult.FAILED

// アプリの詳細画面。
manager.openSettings(NotificationSettingsTarget.APP_DETAILS, activity)

// ユーザーが正確なアラームを許可する「アラームとリマインダー」。
manager.openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)
```

| `NotificationSettingsOpenResult` | 意味 |
|---|---|
| `OPENED` | 求めた画面が開いた |
| `OPENED_FALLBACK` | 求めた画面が使えず、代わりにアプリの詳細画面が開いた |
| `FAILED` | どの画面も開けなかった |

---

### チャンネル管理

通知はチャンネルに投稿されます。`show` は、内容のチャンネルがまだ存在しなければ作成します。チャンネルの設定が登録される時点を制御したい場合は、事前にチャンネルを作成してください。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel

val sampleChannel = NotificationChannel(
    id = "native_toolkit_sample",
    name = "Native Toolkit Sample",
    description = "Notification sample channel"
)

// 作成
manager.createChannel(sampleChannel)
    .onFailure { Log.w(TAG, "[ensureChannel] failed: channelId=${sampleChannel.id}", it) }

// 複数まとめて作成
manager.createChannels(listOf(sampleChannel, scheduleSampleChannel))

// 削除
manager.deleteChannel("native_toolkit_sample")
```

- ここでの `NotificationChannel` はライブラリの型（`com.jonghyunkim.nativetoolkit.notification.domain.model`）で、`android.app.NotificationChannel` ではありません。
- `importance` には `android.app.NotificationManager` の定数を指定します。既定値は `IMPORTANCE_DEFAULT`（3）です。`IMPORTANCE_MAX` のようにライブラリが知らない値は `IMPORTANCE_DEFAULT` になります。
- Android は、チャンネルの重要度・サウンド・バイブレーションを最初に作成したときのまま保持し、以後はユーザーが管理します。変更するには新しいチャンネル ID を使ってください。

---

### 基本的な通知操作

#### 表示

通知は `AndroidNotificationCommand` で表します。内容（`NotificationContent`）と、Android 固有のオプション（`AndroidNotificationPlatformOptions`。[プラットフォームオプション](#プラットフォームオプション) を参照）からなります。

```kotlin
import android.app.PendingIntent
import android.content.Intent
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationStyle

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1001,
        title = "Native Toolkit",
        message = "Default style notification sample",
        channel = sampleChannel,
        subText = "Default",
        style = NotificationStyle.Default
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // 通知をタップすると MainActivity が開きます。
        contentIntent = AndroidPendingIntentRequest(
            intent = Intent(activity, MainActivity::class.java).apply {
                action = "native.toolkit.notification.open"
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            requestCode = 1001,
            flags = PendingIntent.FLAG_UPDATE_CURRENT
        )
    )
)

// 権限がないか通知がオフのとき、show は何も投稿せずに成功します。
if (!manager.hasPermission() || !manager.areNotificationsEnabled()) {
    statusText = "Unable to show notifications. Check permissions or notification settings."
    return
}

manager.show(command)
    .onSuccess { statusText = "Displayed Default style notification." }
    .onFailure { throwable ->
        statusText = "Failed to show notification: ${throwable.message ?: throwable::class.java.simpleName}"
    }
```

- `smallIconResId` を指定しない場合、通知は `android.R.drawable.ic_dialog_info` を使います。
- `NotificationContent` のほかのプロパティ（`tag`、`largeIconResId`、`priority`、`autoCancel`、`ongoing`、`showTimestamp`、`timestampMillis`、`soundUri`、`category`、`visibility`、`color`、`number`、`ticker`、`onlyAlertOnce`、`localOnly`、`silent`、`usesChronometer`、`timeoutAfterMillis`、および後述のグループと進捗のプロパティ）は省略できます。

#### 更新

同じ `id` と `tag` のコマンドを渡すと、表示中の通知を置き換えます。

```kotlin
manager.update(updatedCommand)
```

#### キャンセル

```kotlin
// 1 件の通知を削除
manager.cancel(command.content.id, command.content.tag)
    .onSuccess { statusText = "Deleted Default Style notification." }

// アプリのすべての通知を削除
manager.cancelAll()
```

#### アクティブな通知の取得

アプリが現在表示している通知を返します。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification

val activeList: List<ActiveNotification> = manager.getActive()
activeList.forEach { it.id; it.tag; it.channelId; it.title; it.message; it.isOngoing; it.groupKey }
```

---

### 通知スタイル

`NotificationContent` の `style` プロパティに指定します。以下の値はサンプルアプリのものです。

#### Default

```kotlin
style = NotificationStyle.Default
```

<p align="center">
    <img src="images/android/notification/Example_Default.png" alt="Example_Default" width="400" />
</p>

#### BigText

通知を展開すると長いテキストを表示します。

```kotlin
style = NotificationStyle.BigText(
    bigText = "This is a BigText notification sample from Native Toolkit Example. Expand the notification to verify the full body text rendering.",
    summaryText = "BigText",
    bigContentTitle = "BigText Style"
)
```

<p align="center">
    <img src="images/android/notification/Example_BigText.png" alt="Example_BigText" width="400" />
</p>

#### Inbox

展開すると複数行をリスト形式で表示します。

```kotlin
style = NotificationStyle.Inbox(
    lines = listOf(
        "• Permission status checked",
        "• Channel created successfully",
        "• Immediate notification sent",
        "• Scheduled notification ready"
    ),
    summaryText = "4 sample events",
    bigContentTitle = "Inbox Style"
)
```

<p align="center">
    <img src="images/android/notification/Example_Inbox.png" alt="Example_Inbox" width="400" />
</p>

#### BigPicture

通知を展開すると画像を表示します。画像は `pictureResId` または `pictureUriString` で指定します。

```kotlin
style = NotificationStyle.BigPicture(
    pictureResId = R.mipmap.ic_launcher,
    summaryText = "Launcher image preview",
    bigContentTitle = "BigPicture Style",
    largeIconResId = R.mipmap.ic_launcher_round  // 展開時に表示。hideExpandedLargeIcon = true で非表示
)
```

<p align="center">
    <img src="images/android/notification/Example_BigPicture.png" alt="Example_BigPicture" width="400" />
</p>

#### Messaging

チャットの履歴を会話形式で表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationMessage

val now = System.currentTimeMillis()

style = NotificationStyle.Messaging(
    userDisplayName = "You",
    conversationTitle = "Native Toolkit Example",
    isGroupConversation = true,
    messages = listOf(
        NotificationMessage(
            text = "Can you verify the notification styles?",
            timestampMillis = now - 120_000L,
            senderName = "Alex"
        ),
        NotificationMessage(
            text = "Sure, BigText / Inbox / BigPicture / Messaging are ready.",
            timestampMillis = now - 60_000L,
            senderName = "Jordan"
        ),
        NotificationMessage(
            text = "Confirmed. This is the Messaging sample.",
            timestampMillis = now,
            senderName = "You"         // null = 端末のユーザー
        )
    )
)
```

<p align="center">
    <img src="images/android/notification/Example_Messaging.png" alt="Example_Messaging" width="400" />
</p>

#### Media

メディアプレーヤー形式で表示します。`compactActionIndices` には、折りたたみ表示に出すアクションボタンを指定します（最大 3 個）。

```kotlin
import androidx.core.app.NotificationCompat
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationAction
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationEventIntents

// メディアボタンはタップをイベントとして伝え、アプリを前面に出します。
fun buildMediaActions(notificationId: Int): List<AndroidNotificationAction> {
    fun action(actionId: String, label: String, iconResId: Int) = AndroidNotificationAction(
        title = label,
        pendingIntent = NotificationEventIntents.action(
            context = activity,
            notificationId = notificationId,
            tag = null,
            actionId = actionId,
            data = mapOf("label" to label),
            launchApp = true
        ),
        iconResId = iconResId
    )
    return listOf(
        action("previous", "Previous", android.R.drawable.ic_media_previous),
        action("play", "Play", android.R.drawable.ic_media_play),
        action("next", "Next", android.R.drawable.ic_media_next)
    )
}

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1006,
        title = "Native Toolkit Player",
        message = "Media style notification sample",
        channel = sampleChannel,
        subText = "Media",
        largeIconResId = R.mipmap.ic_launcher_round,
        category = NotificationCompat.CATEGORY_TRANSPORT,
        priority = NotificationCompat.PRIORITY_LOW,
        ongoing = true,
        autoCancel = false,
        style = NotificationStyle.Media(compactActionIndices = listOf(0, 1, 2))
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // buildActivityPendingIntentRequest: プラットフォームオプションを参照
        contentIntent = buildActivityPendingIntentRequest(2000, "native.toolkit.media.open"),
        actions = buildMediaActions(1006)
    )
)
```

<p align="center">
    <img src="images/android/notification/Example_Media.png" alt="Example_Media" width="400" />
</p>

`NotificationStyle.Call`（通話通知）は [Call Style FGS](#call-style-fgs通話通知) で説明します。

---

### プラットフォームオプション

`AndroidNotificationPlatformOptions` は Android だけにあるものを保持します。各 `PendingIntent` は `AndroidPendingIntentRequest` で記述し、ライブラリが通知を投稿するときに `PendingIntent` に変換します。

| プロパティ | 型 | 用途 |
|---|---|---|
| `contentIntent` | `AndroidPendingIntentRequest?` | 通知本体がタップされたときに発行 |
| `deleteIntent` | `AndroidPendingIntentRequest?` | 通知が消去されたときに発行 |
| `fullScreenIntent` | `AndroidPendingIntentRequest?` | フルスクリーン表示（[FullScreenIntent](#fullscreenintentフルスクリーン表示) を参照） |
| `actions` | `List<AndroidNotificationAction>` | アクションボタン |
| `largeIconBitmap` | `Bitmap?` | ビットマップで指定するラージアイコン。`NotificationContent.largeIconResId` と併用しないでください |
| `callStyleOptions` | `AndroidNotificationCallPlatformOptions?` | `NotificationStyle.Call` の通知の `answerIntent`、`declineIntent`、`hangUpIntent` |
| `customViewOptions` | `AndroidNotificationCustomViewPlatformOptions?` | カスタムビューの内容（[カスタムビュースタイル](#カスタムビュースタイル) を参照） |

`AndroidPendingIntentRequest(intent, requestCode, type, flags, mutable)` は、包む `Intent`、リクエストコード、対象（既定は `AndroidPendingIntentType.ACTIVITY`。ほかに `BROADCAST`、`SERVICE`、`FOREGROUND_SERVICE`）、追加の `PendingIntent` フラグ、`PendingIntent` を変更可能にするかどうか（既定は `false`）を受け取ります。サンプルアプリは、Activity 向けのリクエストをヘルパーで作成しています。

```kotlin
import android.app.PendingIntent
import android.content.Intent
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest

fun buildActivityPendingIntentRequest(
    targetActivityClass: Class<*>,
    requestCode: Int,
    action: String
): AndroidPendingIntentRequest {
    return AndroidPendingIntentRequest(
        intent = Intent(activity, targetActivityClass).apply {
            this.action = action
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        },
        requestCode = requestCode,
        flags = PendingIntent.FLAG_UPDATE_CURRENT
    )
}

fun buildActivityPendingIntentRequest(requestCode: Int, action: String): AndroidPendingIntentRequest =
    buildActivityPendingIntentRequest(MainActivity::class.java, requestCode, action)
```

本体のタップ、アクションボタン、消去をコードで受け取りたい場合は、代わりに `NotificationEventIntents` が作成するリクエストを使ってください。ライブラリがそれらをイベントとして届けるため、独自のレシーバーは不要です（[インタラクション](#インタラクション) を参照）。

`AndroidNotificationAction` は `title` と `pendingIntent` を持ち、省略可能な `iconResId`、`allowGeneratedReplies`、`semanticAction`（`NotificationCompat.Action` の定数）、`contextual`、`showsUserInterface` を持ちます。

`NotificationResourceResolver(context)`（`com.jonghyunkim.nativetoolkit.notification.presentation.resource`）は、アイコンやレイアウトの名前をデータで持つアプリ向けに、リソース名を ID に変換します。`resolve(name, type)` は名前を `type`（`drawable`、`mipmap`、`layout`、`id`。`null` の場合は `drawable`、次に `mipmap`）として探し、`defaultSmallIcon()` はアプリのアイコンを返します。

---

### カスタムビュースタイル

独自のレイアウトで通知を表示します。`RemoteViewAction` でビューの内容とクリック対象を設定します。

#### DecoratedCustomView

```kotlin
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCustomViewPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.RemoteViewAction
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationCustomViewStyleData

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1007,
        title = "Native Toolkit",
        message = "Decorated custom view notification sample",
        channel = sampleChannel,
        subText = "DecoratedCustomView",
        style = NotificationStyle.DecoratedCustomView(
            customView = NotificationCustomViewStyleData(
                layoutResId = R.layout.notification_custom_style_sample,             // 折りたたみ時のビュー
                bigLayoutResId = R.layout.notification_custom_style_sample_expanded  // 展開時のビュー（省略可）
            )
        )
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(2100, "native.toolkit.custom.open"),
        customViewOptions = AndroidNotificationCustomViewPlatformOptions(
            viewActions = listOf(
                // テキストを設定
                RemoteViewAction.SetText(R.id.notification_title, "Native Toolkit"),
                RemoteViewAction.SetText(R.id.notification_message, "Decorated custom view sample"),
                // 画像を設定
                RemoteViewAction.SetImage(R.id.notification_icon, R.mipmap.ic_launcher_round),
                // ビューのクリックは、このアクション ID の ACTION イベントとして届きます
                RemoteViewAction.SetClickIntent(
                    viewId = R.id.notification_btn_dismiss,
                    pendingIntent = NotificationEventIntents.action(
                        context = activity,
                        notificationId = 1007,
                        tag = null,
                        actionId = "custom_view_dismiss",
                        data = mapOf("label" to "Dismiss")
                    )
                )
            )
        )
    )
)

manager.show(command)
```

<p align="center">
    <img src="images/android/notification/Example_DecoratedCustomView.png" alt="Example_DecoratedCustomView" width="400" />
</p>

> **注意:** `RemoteViews` の制約により、クリックできる要素には `Button` ではなく `LinearLayout` + `TextView` を使ってください。クリックイベントは `setOnClickPendingIntent` で設定されます。

#### DecoratedMediaCustomView

Media スタイルとカスタムビューを組み合わせます。

```kotlin
style = NotificationStyle.DecoratedMediaCustomView(
    customView = NotificationCustomViewStyleData(
        layoutResId = R.layout.notification_media_custom_style_sample,
        bigLayoutResId = R.layout.notification_media_custom_style_sample_expanded
    ),
    compactActionIndices = listOf(0, 1, 2)
)
```

<p align="center">
    <img src="images/android/notification/Example_DecoratedMediaCustomView.png" alt="Example_DecoratedMediaCustomView" width="400" />
</p>

`customViewOptions` は `DecoratedCustomView` と同じように働き、メディアボタンは [Media](#media) と同じく `actions` に指定します。

---

### グループ通知

複数の通知をまとめて表示します。

```kotlin
val GROUP_SAMPLE_KEY = "native.toolkit.grouping.sample"

// 子通知 1
val child1 = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1101,
        title = "Native Toolkit Group",
        message = "Group child notification #1",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "01"
    )
)

// 子通知 2
val child2 = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1102,
        title = "Native Toolkit Group",
        message = "Group child notification #2",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "02"
    )
)

// サマリー通知（グループのヘッダー）
val summary = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1100,
        title = "Native Toolkit Group Summary",
        message = "2 notifications grouped together",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        isGroupSummary = true,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "00",
        style = NotificationStyle.Inbox(
            lines = listOf("Group child notification #1", "Group child notification #2"),
            summaryText = "2 grouped notifications",
            bigContentTitle = "Grouping / Summary"
        )
    )
)

runCatching {
    listOf(child1, child2, summary).forEach { manager.show(it).getOrThrow() }
}
```

<p align="center">
    <img src="images/android/notification/Example_Group.png" alt="Example_Group" width="400" />
</p>

> **ヒント:** `groupAlertBehavior = GROUP_ALERT_SUMMARY` を設定すると、サウンドとバイブレーションはサマリーだけで鳴り、子通知は鳴りません。

---

### インタラクション

2.0.0 では、ライブラリが本体のタップ、アクションボタン、消去をイベントとしてコードに届けます。それぞれの `AndroidPendingIntentRequest` は `NotificationEventIntents` が作成します。それを `AndroidNotificationPlatformOptions` に指定し、`manager.interactions` でリッスンします。独自の `BroadcastReceiver` は不要で、これらのリクエストはスケジュール通知でも動きます。

| 関数 | 指定先 | `launchApp` の既定値 |
|---|---|---|
| `NotificationEventIntents.bodyTap(context, notificationId, tag, data, launchApp)` | `contentIntent` | `true` |
| `NotificationEventIntents.action(context, notificationId, tag, actionId, data, launchApp)` | `AndroidNotificationAction.pendingIntent`、`RemoteViewAction.SetClickIntent` | `false` |
| `NotificationEventIntents.dismiss(context, notificationId, tag, data)` | `deleteIntent` | - |
| `NotificationEventIntents.fullScreenLaunch(context, notificationId, tag)` | `fullScreenIntent` | - |

- `data` は、イベントと一緒に届く文字列のマップです。
- `launchApp = true` の場合、タップでアプリも開きます。ライブラリは独自の見えない Activity を経由し、イベントを伝えてから、ランチャーと同じようにアプリの起動 Activity を開始します（実行中のアプリは前面に出ます）。通知からのブロードキャストで Activity を開始できない Android 12 以降でも、この方法で動きます。`false` の場合、イベントはブロードキャストで届き、アプリはそのままです。
- `fullScreenLaunch` は、アプリの起動 Activity をフルスクリーンインテントとして開きます。起動 Activity がないアプリでは `null` を返します。イベントは伝えません。
- 各リクエストはデータ URI で区別され、リクエストコード 0 を使います。そのため、2 つの通知が同じ `PendingIntent` を共有することはありません。

#### イベントの受け取り

`manager.interactions` は `NotificationInteraction` を届けます。`kind`（`BODY_TAP`、`ACTION`、`DISMISS`）、`notificationId`、`tag`、`actionId`（`ACTION` のとき）、`data` を持ちます。`manager.shown` は、スケジュール通知が発火したときに `NotificationShown`（`notificationId`、`tag`、`channelId`）を届けます。

サンプルアプリは、`MainActivity.onCreate` でリスナーを登録し、`onDestroy` で削除しています。

```kotlin
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationInteraction

class MainActivity : AppCompatActivity() {

    private var eventRegistrations: List<EventHub.Registration> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val notifications = AndroidNotificationManager.getInstance(this)
        // リスナーがない間にライブラリが保持したイベントは、この呼び出しの中で届きます。
        eventRegistrations = listOf(
            notifications.interactions.addListener { event, _ ->
                val label = event.data["label"] ?: "Notification"
                when (event.kind) {
                    NotificationInteraction.Kind.BODY_TAP -> { /* event.notificationId, event.tag */ }
                    NotificationInteraction.Kind.ACTION -> { /* event.actionId, label */ }
                    NotificationInteraction.Kind.DISMISS -> { /* "$label dismissed (deleteIntent)" */ }
                }
            },
            notifications.shown.addListener { event, _ ->
                // スケジュール通知が発火しました: event.notificationId, event.tag, event.channelId
            }
        )
    }

    override fun onDestroy() {
        eventRegistrations.forEach { it.remove() }
        eventRegistrations = emptyList()
        super.onDestroy()
    }
}
```

- `interactions` は、リスナーがない間、最大 32 件のイベントを保持し（古いものから捨てます）、次に追加されたリスナーへ `addListener` の中で、届いた順に渡します。そのため、アプリを起動したタップは、最初の Activity の `onCreate` で追加したリスナーに届きます。`shown` は何も保持しません。
- `addListener` と `Registration.remove` はメインスレッド専用です。リスナーは自分の `Registration` を 2 番目の引数として受け取り、その中で自分を削除できます。
- `NotificationInteraction.toString()` は `data` の値を伏せます。

#### 本体タップイベント

```kotlin
val EVENT_SAMPLE_NOTIFICATION_ID = 1120

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = EVENT_SAMPLE_NOTIFICATION_ID,
        title = "Native Toolkit Event",
        message = "Tap this notification to send a body tap event.",
        channel = interactionGroupingSampleChannel,
        subText = "Interaction / Body Tap Event"
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // アプリを開き、BODY_TAP を伝えます。
        contentIntent = NotificationEventIntents.bodyTap(
            context = activity,
            notificationId = EVENT_SAMPLE_NOTIFICATION_ID,
            tag = null,
            launchApp = true
        )
    )
)
```

#### アクションボタン

```kotlin
val ACTION_SAMPLE_NOTIFICATION_ID = 1112

fun buildAcceptDeclineActions(): List<AndroidNotificationAction> {
    fun action(actionId: String, label: String, iconResId: Int) = AndroidNotificationAction(
        title = label,
        pendingIntent = NotificationEventIntents.action(
            context = activity,
            notificationId = ACTION_SAMPLE_NOTIFICATION_ID,
            tag = null,
            actionId = actionId,
            data = mapOf("label" to label),
            launchApp = false
        ),
        iconResId = iconResId
    )
    return listOf(
        action("accept", "Accept", android.R.drawable.ic_menu_call),
        action("decline", "Decline", android.R.drawable.ic_menu_close_clear_cancel)
    )
}

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = ACTION_SAMPLE_NOTIFICATION_ID,
        title = "Native Toolkit Action Sample",
        message = "Use Accept / Decline action buttons",
        channel = interactionGroupingSampleChannel,
        autoCancel = false
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(5130, "native.toolkit.notification.grouping.open"),
        actions = buildAcceptDeclineActions()
    )
)

// interactions のリスナーの中で:
// NotificationInteraction.Kind.ACTION -> "Action button pressed: ${event.data["label"]} (id=${event.actionId})"
```

<p align="center">
    <img src="images/android/notification/Example_ActionButtons.png" alt="Example_ActionButtons" width="400" />
</p>

#### DeleteIntent（削除イベント）

ユーザーが通知をスワイプして消すと、`DISMISS` として伝えられます。

```kotlin
platformOptions = AndroidNotificationPlatformOptions(
    contentIntent = buildActivityPendingIntentRequest(5110, "native.toolkit.notification.grouping.open"),
    deleteIntent = NotificationEventIntents.dismiss(
        context = activity,
        notificationId = 1110,
        tag = null,
        data = mapOf("label" to "DeleteIntent Sample")
    )
)
```

#### FullScreenIntent（フルスクリーン表示）

端末がロック中や画面オフのときに、全画面の Activity を起動します（アラーム、着信など）。サンプルアプリは独自の Activity を開きます。

```kotlin
// 高優先度のチャンネルと適切な category が必要です
val fullScreenSampleChannel = NotificationChannel(
    id = "native_toolkit_fullscreen_sample",
    name = "Native Toolkit FullScreen Sample",
    importance = NotificationManager.IMPORTANCE_HIGH,
    description = "Reference fullScreenIntent notification sample channel"
)

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1111,
        title = "Native Toolkit Alarm Sample",
        message = "Reference fullScreenIntent notification sample",
        channel = fullScreenSampleChannel,
        category = NotificationCompat.CATEGORY_ALARM,
        priority = NotificationCompat.PRIORITY_HIGH
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(5120, "native.toolkit.notification.grouping.open"),
        fullScreenIntent = buildActivityPendingIntentRequest(
            targetActivityClass = NotificationFullScreenSampleActivity::class.java,
            requestCode = 5121,
            action = "native.toolkit.notification.fullscreen.open"
        )
    )
)
```

<p align="center">
    <img src="images/android/notification/Example_FullScreenIntent.png" alt="Example_FullScreenIntent" width="400" />
</p>

代わりにアプリの起動 Activity を開くには、`NotificationEventIntents.fullScreenLaunch(activity, 1111, null)` を渡します。

> **注意:** 端末の状態や Android のポリシーによっては、フルスクリーンではなく heads-up 通知として表示される場合があります。

---

### 進捗通知

ダウンロードや時間のかかる処理の進捗をプログレスバーで表示します。同じ `id` で再度表示するとバーが更新されます。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationProgress

fun buildProgressCommand(progressValue: Int, max: Int = 100): AndroidNotificationCommand {
    val safeProgress = progressValue.coerceIn(0, max)
    val isComplete = safeProgress >= max
    return AndroidNotificationCommand(
        content = NotificationContent(
            id = 1009,
            title = "Native Toolkit Download",
            message = if (isComplete) "Download completed" else "Downloading sample asset... $safeProgress%",
            channel = sampleChannel,
            subText = "Progress",
            ongoing = !isComplete,
            autoCancel = isComplete,
            progress = NotificationProgress(max = max, current = safeProgress, indeterminate = false)
        )
    )
}

manager.show(buildProgressCommand(progressValue = 50))

// 不確定のプログレスバー（max と current は無視されます）
val indeterminate = NotificationProgress(max = 0, current = 0, indeterminate = true)
```

<p align="center">
    <img src="images/android/notification/Example_Progress.png" alt="Example_Progress" width="400" />
</p>

---

### フォアグラウンドサービス通知

以下の 2 つのサービスは AAR が宣言しています。マニフェストに追加するものはありません。

#### Progress FGS（長時間バックグラウンド処理）

マネージャーは、`dataSync` のフォアグラウンドサービスに結び付いた進捗通知を表示します。これらの呼び出しは何も返さず、Android がサービスの開始や到達を拒否したとき（たとえばバックグラウンドから開始したとき）に例外を投げるため、`runCatching` などで囲んでください。

```kotlin
val progressForegroundSampleChannel = NotificationChannel(
    id = "native_toolkit_progress_fgs",
    name = "Native Toolkit Progress FGS",
    importance = NotificationManager.IMPORTANCE_LOW,
    description = "Foreground service progress sample channel"
)

// フォアグラウンドサービスを開始（通知の表示も兼ねます）
runCatching { manager.startProgress(buildProgressForegroundCommand(progressValue = 10)) }
    .onFailure { throwable -> statusText = "Failed to start progress foreground service: ${throwable.message}" }

// 進捗を更新
runCatching { manager.updateProgress(buildProgressForegroundCommand(progressValue = 50)) }

// 完了（サービスを停止し、通常の通知を残します）
runCatching { manager.completeProgress(buildProgressForegroundCompleteCommand()) }

// 強制停止（通知も削除します）
runCatching { manager.stopProgress() }
```

`buildProgressForegroundCommand` は、上の `buildProgressCommand` と同じようなコマンドを `id = 1011`、`channel = progressForegroundSampleChannel`、`ongoing = true`、`autoCancel = false` で作成します。`buildProgressForegroundCompleteCommand` は同じ `id` に `ongoing = false`、`autoCancel = true`、`BigText` スタイルを使います。

<p align="center">
    <img src="images/android/notification/Example_ProgressForeground.png" alt="Example_ProgressForeground" width="400" />
</p>

#### Call Style FGS（通話通知）

`CallStyleForegroundService` は、`specialUse` のフォアグラウンドサービスから `CallStyle` の通知（着信、通話中、スクリーニング）を表示します。表示するのは `CallStyleNotificationFactory` の固定のサンプル通話で、デモ用です。実際の通話アプリは `phoneCall` のフォアグラウンドサービスを使い、Android が通話アプリに求める要件を満たす必要があります。

```kotlin
import androidx.core.content.ContextCompat
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleNotificationFactory

// 通話通知が使うチャンネル
manager.createChannel(CallStyleNotificationFactory.createChannel())

// 着信通知を開始
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createIncomingStartIntent(activity))

// 通話中の通知に切り替え
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createOngoingStartIntent(activity))

// スクリーニング中の通知に切り替え
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createScreeningStartIntent(activity))

// 停止
activity.startService(CallStyleForegroundService.createStopIntent(activity))
```

<p align="center">
    <img src="images/android/notification/Example_CallStyle.png" alt="Example_CallStyle" width="400" />
</p>

独自の通話通知を投稿するには、`style = NotificationStyle.Call(callType, person, isVideo, verificationText)` を設定し、ボタンを `callStyleOptions` に指定します。`INCOMING` では `answerIntent` と `declineIntent`、`ONGOING` では `hangUpIntent`、`SCREENING` では `hangUpIntent` と `answerIntent` です。

---

### スケジュール通知

指定した時刻に通知を表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule

manager.createChannel(scheduleSampleChannel)
if (!manager.hasPermission() || !manager.areNotificationsEnabled()) {
    statusText = "Unable to schedule notifications. Check permissions or notification settings."
} else if (!manager.canScheduleExactAlarms()) {
    statusText = "Exact alarms are not allowed. Use 'Open Exact Alarm Settings' above to enable them."
} else {
    val triggerAt = System.currentTimeMillis() + 15_000L // 今から 15 秒後
    manager.schedule(
        buildScheduledCommand(),
        NotificationSchedule(triggerAtMillis = triggerAt)
    ).onSuccess {
        val command = buildScheduledCommand()
        val scheduled = manager.isScheduled(command.content.id, command.content.tag)
        statusText = "Scheduled a high-priority notification for 15 seconds later. (isScheduled=$scheduled)"
    }.onFailure { throwable ->
        statusText = "Failed to schedule notification: ${throwable.message ?: throwable::class.java.simpleName}"
    }
}
```

<p align="center">
    <img src="images/android/notification/Example_Scheduled.png" alt="Example_Scheduled" width="400" />
</p>

| `NotificationSchedule` のプロパティ | 既定値 | 意味 |
|---|---|---|
| `triggerAtMillis` | - | Unix 時間（ミリ秒）。0 より大きい値が必要です（それ以外では `IllegalArgumentException`） |
| `exact` | `true` | 正確なアラーム。正確なアラームの権限がない場合、ライブラリはエラーにせず、不正確なアラームを代わりに使います |
| `allowWhileIdle` | `true` | Doze モード中も発火します |
| `persistAcrossBoot` | `true` | 保存され、再起動やアプリの更新の後に復元されます |
| `alarmType` | `0`（`AlarmManager.RTC_WAKEUP`） | `AlarmManager` のアラームの種類 |

- すでに過ぎた時刻を指定すると、アラームを使わずにすぐ通知を表示します。この場合 `manager.shown` は伝えられません。
- `manager.shown` はアラームが発火したときに伝えられます。権限はその時点で確認されます。権限がない場合は何も表示されませんが、`manager.shown` は伝えられます。
- 保存されたスケジュールは、コマンドを JSON としてアプリのファイル（`files/ntk/notification_schedules.json`。自動バックアップの対象です）に保持します。その中の `Intent`（たとえば `contentIntent` の中のもの）は URI として保存されます。そのため、再起動、アプリの再インストール、端末の移行の後にスケジュールを復元すると、文字列やプリミティブ値以外の extras（`Parcelable`、配列、`Bundle`、`Uri` など）と `ClipData` は失われています。

#### スケジュールのキャンセル

```kotlin
// 1 件のスケジュールをキャンセルし、すでに発火していた場合に備えて通知も削除します。
manager.cancelScheduled(command.content.id, command.content.tag)
    .mapCatching { manager.cancel(command.content.id, command.content.tag).getOrThrow() }

// 保存されたすべてのスケジュールをキャンセル
manager.cancelAllScheduled()
```

`cancelAllScheduled` がキャンセルするのは、保存されたスケジュール（`persistAcrossBoot = true`）だけです。それ以外は ID を指定してキャンセルしてください。

#### スケジュール済み確認

```kotlin
val isScheduled: Boolean = manager.isScheduled(command.content.id, command.content.tag)
```

`isScheduled` が見るのは、保存されたスケジュール（`persistAcrossBoot = true`）だけです。

#### 端末再起動後の復元

ライブラリは、再起動の後（`BOOT_COMPLETED`、`LOCKED_BOOT_COMPLETED`）とアプリの更新の後（`MY_PACKAGE_REPLACED`）に、保存されたスケジュールを自動で復元します。レシーバーは AAR に含まれています。ほかのタイミングで同じことを行うには、次を呼びます。

```kotlin
manager.restoreScheduled()
```

#### 1.x が保存したスケジュール

2.0.0 はスケジュールを新しい形式で保存し、1.x が保存したものは読めません。アプリが初めて 2.0.0 で動いたとき、ライブラリは 1.x が保存したスケジュールのアラームをキャンセルし、それらを一度だけ削除します。更新の後に、スケジュールし直してください。`persistAcrossBoot = false` で作成した 1.x のスケジュールは見つけられないため Android に残りますが、発火しても何も表示しません。

1.x が表示し、更新の後も画面に残っている通知は、タップにもアクションボタンにも反応しません。指す先のレシーバーのクラス名が変わったためです。まだ必要であれば、2.0.0 で表示し直してください。

---

### C ABI

- C から、そして C のライブラリを呼べる言語（C#、Rust、Dart、Go など）から同じ通知を使うための API です。関数は `android-native-toolkit-capi-2.0.0.aar` の `libntk.so` にあり、アプリには `android-native-toolkit-2.0.0.aar` も必要です。要件を含むセットアップは、マニュアルトップの [C ABI](index.ja.md#c-abi) にあります。
- `libntk.so` は 64 ビットの ABI（`arm64-v8a`、`x86_64`）にだけあります。32 ビットとしてインストールされたアプリでは読み込みに失敗しますが、アプリは動き続けます。
- CMake を使う C と C++ は、Prefab を通じてヘッダーとライブラリを得ます。APK と CMake のビルドの両方を 64 ビットの ABI に限定してください。Android Gradle Plugin は CMake がビルドするすべての ABI について Prefab パッケージを確認し、32 ビットの ABI では `CXX1210` で停止します（マニュアルトップの [C ABI](index.ja.md#c-abi) を参照）。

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

```cmake
find_package(ntk REQUIRED CONFIG)
target_link_libraries(your_library PRIVATE ntk::ntk)
```

- **スレッド。** すべての関数はどのスレッドからでも呼べ、メインスレッドを待つものはありません。完了、イベント、受け付けられた登録の `release` は Android のメインスレッドで呼ばれ、それらを登録した呼び出しの中で呼ばれることはありません。メインスレッドから呼んだ場合、完了は関数が戻った後に来ます。別のスレッドから呼んだ場合は関数が戻る前に来ることがあるため、完了は `user_data` で対応付けてください。
- **`release`。** 登録は `user_data` と `release` コールバックを伴い、`release` はちょうど 1 回呼ばれます。入口で拒否された呼び出し（不正な引数、未初期化）はエラーを返し、完了を呼ばず、戻る前に呼び出し元のスレッドで `release` を呼びます。プロセスが終了したときは、完了も `release` も呼ばれません。
- **ハンドル。** 内容とチャンネルのビルダーはライブラリの既定値から始まり、セッターが受け取ったものをコピーします。初期化の前でも使え、スレッドセーフではありません。`ntk_notification_content_free` と `ntk_notification_channel_free` で解放します。コールバックに渡されるイベントのハンドルは受け取った側のものです。コールバックが戻った後も、受け取った側が解放するまで有効です。
- **リクエスト ID** は `uint64_t` で、再利用されません。完了後や不明な ID でのキャンセルは何もしません。
- **初期化。** App Startup がアプリの起動時に C ABI を初期化します。App Startup を無効にしたアプリや、既定のプロセス以外のプロセスから呼ぶアプリは、先に `ntk_android_init` を呼びます。初期化の前、操作は `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` を返します（引数のエラーが先に報告されます。キャンセルは `NONE` を返します）。
- **フォアグラウンド。** `ntk_notification_request_permission`（権限がまだ許可されていない場合）と `ntk_notification_open_settings_async` は、アプリがフォアグラウンドにある必要があります。バックグラウンドから呼ぶと受け付けられ、`NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` で完了します。戻り値が示すのは、リクエストが受け付けられたかどうかだけです。
- **コールバックは例外を投げてはいけません。** コールバックから抜ける C++ の例外、C# の例外、Rust の panic はプロセスを終了させます。
- **黙った補正はしません。** Kotlin の API が値を調整する箇所では、C ABI は `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` を返します。チャンネルの重要度は 0〜4、ロック画面での表示と `visibility` は -1〜1、`priority` は -2〜2、`group_alert_behavior` は 0〜2、タイムスタンプとタイムアウトは 0 以上、確定のプログレスバーは `0 <= current <= max`、`alarm_type` は 0（`RTC_WAKEUP`）か 1（`RTC`）です。文字列は NUL 終端の UTF-8 で、セッターに `NULL` を渡すとその項目は既定値に戻ります。
- **権限の確認。** Kotlin の API が何もせずに成功する箇所では、C ABI は呼び出しの時点で先に確認します。`show`、`update`、時刻が過ぎたスケジュールは、権限がないか通知がオフのときに `PERMISSION_DENIED` を返し、未来の時刻への正確なスケジュールは、正確なアラームの権限がないときに `EXACT_ALARM_NOT_ALLOWED` を返します。確認の後の変化は捉えません。確認と呼び出しの間に通知がオフになった場合や、数ミリ秒先のスケジュールが作成時にはすでに過ぎていた場合は、`NONE` を返して何も表示しないことがあります。
- **リソース名。** アイコン、BigPicture の画像、レイアウト、ビュー ID は名前で指定し、内容が `ntk_notification_show`、`_update`、`_schedule`、進捗の関数に渡されたときに探されます（アイコンと画像は `drawable`、次に `mipmap`、レイアウトは `layout`、ビュー ID は `id` として）。見つからない名前があると、その関数は `RESOURCE_NOT_FOUND` を返します。セッターは名前を探しません。リソースの縮小は名前からしか参照されないリソースを取り除くため、たとえば `res/raw/keep.xml` で残してください。

```xml
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@drawable/ic_notification,@layout/notification_custom_style_sample" />
```

#### 初期化・権限・設定

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>
#include <NativeToolkitC/Notification.h>

/* App Startup を無効にしたアプリか、別のプロセスから呼ぶアプリだけが使います。env は
   呼び出し元のスレッドの JNIEnv*、context は任意の Context です。Activity があれば Activity を渡します。 */
static void initialize_without_startup(void* env, void* context)
{
    ntk_android_error result = ntk_android_init(env, context);
    if (result == NTK_ANDROID_ERROR_IN_PROGRESS || result == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* 待つことはありません。後でもう一度呼びます。CLASS_NOT_FOUND は再試行しても解決しません。 */
    }
}

static void NTK_CALL on_permission(void* user_data, uint64_t request_id, ntk_notification_error error,
                                   uint32_t system_code, ntk_notification_permission_result result)
{
    /* Android のメインスレッドで、受け付けられたリクエストごとに 1 回呼ばれます。system_code は常に 0 です。 */
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_PERMISSION_RESULT_GRANTED) {
        /* 許可された、すでに許可されていた、または不要（Android 12L 以前）。 */
    } else if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_PERMISSION_RESULT_DENIED) {
        /* 拒否された。 */
    } else if (error == NTK_NOTIFICATION_ERROR_NOT_FOREGROUND) {
        /* アプリがバックグラウンドにある間にリクエストした。 */
    } else if (error == NTK_NOTIFICATION_ERROR_CANCELED || error == NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM) {
        /* 呼び出し側がキャンセルした、またはダイアログを表示していた Activity が破棄された。 */
    }
}

static void NTK_CALL on_settings(void* user_data, ntk_notification_error error, uint32_t system_code,
                                 ntk_notification_settings_result result)
{
    (void)user_data; (void)system_code;
    if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_SETTINGS_RESULT_OPENED_FALLBACK) {
        /* 求めた画面が使えず、アプリの詳細画面が開いた。 */
    } else if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* どの画面も開けなかった。 */
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 登録した呼び出しが失敗したときも含め、登録ごとにちょうど 1 回呼ばれます。 */
    (void)user_data;
}

/* ヘッダーのバージョンとライブラリのバージョン。 */
if (ntk_version() != NTK_VERSION) {
    return;
}
if (!ntk_android_is_initialized()) {
    return;   /* App Startup がまだ動いていないか、initialize_without_startup が必要です。 */
}

/* 権限の状態。 */
int32_t granted = 0;
int32_t enabled = 0;
int32_t exact_alarms = 0;
ntk_notification_error error = ntk_notification_has_permission(&granted);
error = ntk_notification_are_enabled(&enabled);
error = ntk_notification_can_schedule_exact_alarms(&exact_alarms);
uint32_t system_code = ntk_last_system_code();   /* Android では常に 0 */

/* 権限のリクエスト。 */
uint64_t request_id = 0;
error = ntk_notification_request_permission(&on_permission, NULL, &release_user_data, &request_id);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 入口で拒否されました。on_permission は呼ばれず、release_user_data はすでに呼ばれています。 */
}

/* 結果が不要になった場合。まだ完了していなければ、リクエストは CANCELED で完了します。 */
error = ntk_notification_cancel_permission_request(request_id);

/* 設定画面: NOTIFICATIONS、APP_DETAILS、EXACT_ALARM のいずれか。 */
error = ntk_notification_open_settings_async(NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM,
                                             &on_settings, NULL, &release_user_data);
```

#### チャンネルと内容のビルダー

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* チャンネル: id、名前、重要度（0〜4。3 は IMPORTANCE_DEFAULT）。 */
ntk_notification_channel* channel = NULL;
if (ntk_notification_channel_create("native_toolkit_sample", "Native Toolkit Sample", 3, &channel)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_channel_set_description(channel, "Notification sample channel");
ntk_notification_channel_set_show_badge(channel, 1);
ntk_notification_channel_set_enable_lights(channel, 1);
ntk_notification_channel_set_light_color(channel, 0xFF2196F3u);   /* ARGB */
ntk_notification_channel_set_enable_vibration(channel, 1);
const int64_t pattern[] = { 0, 200, 100, 200 };                    /* ミリ秒 */
ntk_notification_channel_set_vibration_pattern(channel, pattern, 4);
ntk_notification_channel_set_sound(channel, NULL);                 /* NULL: 既定のサウンド */
ntk_notification_channel_set_lockscreen_visibility(channel, 1);   /* -1〜1 */
ntk_notification_channel_set_group(channel, "samples", "Samples");
ntk_notification_error error = ntk_notification_create_channel(channel);

/* 内容: id、タイトル、メッセージは必須です。 */
ntk_notification_content* content = NULL;
error = ntk_notification_content_create(1001, "Native Toolkit", "Default style notification sample", &content);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_channel_free(channel);
    return;
}
ntk_notification_content_set_channel(content, channel);           /* コピーされます */
ntk_notification_channel_free(channel);

/* 文言と識別子。すべて UTF-8 で、NULL は項目を既定値に戻します。 */
ntk_notification_content_set_tag(content, NULL);
ntk_notification_content_set_sub_text(content, "Default");
ntk_notification_content_set_ticker(content, "Native Toolkit");
ntk_notification_content_set_category(content, "status");
ntk_notification_content_set_sound(content, NULL);

/* アイコンはリソース名で指定し、show、update、schedule、進捗の関数が探します。
   スモールアイコンがなければアプリのアイコンを使います。 */
ntk_notification_content_set_small_icon(content, "ic_notification");
ntk_notification_content_set_large_icon(content, "ic_launcher_round");

/* 数値。priority は -2〜2、visibility は -1〜1。 */
ntk_notification_content_set_priority(content, 0);
ntk_notification_content_set_visibility(content, 1);
ntk_notification_content_set_color(content, 0xFF2196F3u);
ntk_notification_content_set_number(content, 1);
ntk_notification_content_set_timestamp(content, 1760054400000);   /* Unix ミリ秒 */
ntk_notification_content_set_timeout_after(content, 600000);      /* 10 分後に削除 */

/* フラグ。 */
ntk_notification_content_set_auto_cancel(content, 1);
ntk_notification_content_set_ongoing(content, 0);
ntk_notification_content_set_show_timestamp(content, 1);
ntk_notification_content_set_only_alert_once(content, 0);
ntk_notification_content_set_local_only(content, 0);
ntk_notification_content_set_silent(content, 0);
ntk_notification_content_set_uses_chronometer(content, 0);

/* グループ: キー、サマリーかどうか、どの通知が鳴るか（0〜2）、並び順。 */
ntk_notification_content_set_group(content, "native.toolkit.grouping.sample");
ntk_notification_content_set_group_summary(content, 0);
ntk_notification_content_set_group_alert_behavior(content, 1);    /* GROUP_ALERT_SUMMARY */
ntk_notification_content_set_sort_key(content, "01");

/* プログレスバー: max、current、indeterminate。 */
ntk_notification_content_set_progress(content, 100, 50, 0);

/* 表示、置き換え、削除。 */
error = ntk_notification_show(content);
if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
    /* 権限がないか、アプリの通知がオフ。 */
} else if (error == NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND) {
    /* アイコン、画像、レイアウト、ビューのいずれかの名前が見つからなかった。 */
}
error = ntk_notification_update(content);
ntk_notification_content_free(content);

error = ntk_notification_remove(1001, NULL);   /* タグ、または NULL */
error = ntk_notification_remove_all();
error = ntk_notification_delete_channel("native_toolkit_sample");
```

#### スタイル・タップ・アクション

最後に設定したスタイルが有効になります。`add_message` と `add_view_click` は、先にそれぞれのスタイルを設定しておく必要があります。

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
ntk_notification_error error = ntk_notification_content_create(1002, "Native Toolkit",
                                                               "BigText style notification sample", &content);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* BigText: big_text は必須です。 */
ntk_notification_content_set_style_big_text(content,
    "This is a BigText notification sample from Native Toolkit Example.", "BigText", "BigText Style");

/* Inbox。 */
const char* const lines[] = { "Permission status checked", "Channel created successfully" };
ntk_notification_content_set_style_inbox(content, lines, 2, "2 sample events", "Inbox Style");

/* BigPicture: 画像の名前か URI（名前が優先）、次に展開時のラージアイコン。 */
ntk_notification_content_set_style_big_picture(content, "ic_launcher", NULL, "Launcher image preview",
                                               "BigPicture Style", "ic_launcher_round", 0);

/* Messaging: group_conversation が -1 なら未設定のままです。送信者が NULL なら端末のユーザーです。 */
ntk_notification_content_set_style_messaging(content, "You", "Native Toolkit Example", 1);
ntk_notification_content_add_message(content, "Can you verify the notification styles?", 1760054280000, "Alex");
ntk_notification_content_add_message(content, "Confirmed. This is the Messaging sample.", 1760054400000, NULL);

/* DecoratedCustomView: レイアウト名、次に ACTION イベントとして届くクリック。 */
ntk_notification_content_set_style_custom_view(content, "notification_custom_style_sample",
                                               "notification_custom_style_sample_expanded");
ntk_notification_content_add_view_click(content, "notification_btn_dismiss", "custom_view_dismiss");

/* 本体のタップ: OPEN_APP（既定）はアプリを開いて BODY_TAP を送り、
   EVENT_ONLY は BODY_TAP だけを送り、NONE は何もしません。 */
ntk_notification_content_set_tap(content, NTK_NOTIFICATION_TAP_OPEN_APP);

/* この通知のすべてのイベント（タップ、アクション、クリック、消去）と一緒に届く文字列。 */
ntk_notification_content_add_data(content, "label", "Sample");

/* DISMISS イベントは既定で送られます。0 でオフにします。 */
ntk_notification_content_set_dismiss_event(content, 1);

/* アプリの起動 Activity を開くフルスクリーンインテント。 */
ntk_notification_content_set_full_screen(content, 0);

/* アクションボタン。 */
ntk_notification_action accept;
memset(&accept, 0, sizeof(accept));
accept.struct_size = (uint32_t)sizeof(accept);
accept.title = "Accept";
accept.action_id = "accept";        /* ACTION イベントで届きます */
accept.icon_name = NULL;            /* または drawable / mipmap の名前 */
accept.launch_app = 0;              /* 0 以外: アプリも開きます */
error = ntk_notification_content_add_action(content, &accept);

error = ntk_notification_show(content);
ntk_notification_content_free(content);
```

#### スケジュールと進捗

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(1010, "Native Toolkit", "Scheduled notification sample", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* 0 で埋めて trigger_at_millis を設定すると: 正確、Doze 中も発火、再起動後も保持、RTC_WAKEUP。 */
const int64_t now_unix_ms = 1760054400000;   /* 現在時刻。アプリの時計から取得します */
ntk_notification_schedule_options schedule;
memset(&schedule, 0, sizeof(schedule));
schedule.struct_size = (uint32_t)sizeof(schedule);
schedule.trigger_at_millis = now_unix_ms + 15000;

/* 保存済みのスケジュールを呼び出し元のスレッドで書き込みます。 */
ntk_notification_error error = ntk_notification_schedule(content, &schedule);
if (error == NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED) {
    /* NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM でユーザーに求めるか、inexact を設定します。 */
} else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
    /* スケジュールを保存できなかった。 */
}
ntk_notification_content_free(content);

/* Kotlin の API と同じく、保存されたスケジュール（not_persist_across_boot == 0）だけが対象です。 */
int32_t scheduled = 0;
error = ntk_notification_is_scheduled(1010, NULL, &scheduled);
error = ntk_notification_cancel_scheduled(1010, NULL);
error = ntk_notification_cancel_all_scheduled();

/* フォアグラウンドサービスの進捗通知。ongoing、auto cancel、alert once はライブラリが
   設定します。プログレスバーのない内容は INVALID_PARAMETER です。 */
ntk_notification_content* progress = NULL;
if (ntk_notification_content_create(1011, "Native Toolkit Background Sync", "Running background sync... 10%",
                                    &progress) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_progress(progress, 100, 10, 0);
error = ntk_notification_start_progress(progress);
if (error == NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED) {
    /* Android がサービスの開始を拒否した（たとえばバックグラウンドから）。 */
}
ntk_notification_content_set_progress(progress, 100, 50, 0);
error = ntk_notification_update_progress(progress);
error = ntk_notification_complete_progress(progress);   /* バーを満たし、通常の通知が残ります */
ntk_notification_content_free(progress);

error = ntk_notification_stop_progress();               /* 停止して通知を削除します */
```

進捗の関数が伝えるのは、リクエストがサービスに届いたかどうかです。フォアグラウンドサービスの権限がないなど、サービスの中での失敗は logcat にだけ現れます。

#### インタラクションと表示イベント

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* Android のメインスレッドで呼ばれます。イベントは受け取った側のものです。今でも後でもよいので解放します。 */
    ntk_notification_event_kind kind = ntk_notification_interaction_kind(event);
    int32_t id = ntk_notification_interaction_notification_id(event);
    const char* tag = ntk_notification_interaction_tag(event, NULL);              /* NULL: タグなし */
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);  /* ACTION のときだけ */
    size_t count = ntk_notification_interaction_data_count(event);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_interaction_data_key_at(event, i, NULL);
        const char* value = ntk_notification_interaction_data_value_at(event, i, NULL);
        (void)key; (void)value;
    }
    if (kind == NTK_NOTIFICATION_EVENT_KIND_BODY_TAP) {
        /* 本体がタップされた。 */
    } else if (kind == NTK_NOTIFICATION_EVENT_KIND_ACTION) {
        /* ボタンかカスタムビューのクリック: action_id。 */
    } else if (kind == NTK_NOTIFICATION_EVENT_KIND_DISMISS) {
        /* スワイプで消された。 */
    }
    (void)user_data; (void)id; (void)tag; (void)action_id;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_shown(void* user_data, ntk_notification_shown* event)
{
    /* スケジュール通知が発火した。 */
    int32_t id = ntk_notification_shown_notification_id(event);
    const char* tag = ntk_notification_shown_tag(event, NULL);
    const char* channel_id = ntk_notification_shown_channel_id(event, NULL);
    (void)user_data; (void)id; (void)tag; (void)channel_id;
    ntk_notification_shown_free(event);
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* リスナーがない間に来たタップ、アクション、消去（最大 32 件）は、最初に追加された
   リスナーに届きます。表示イベントは保持されません。 */
ntk_notification_listener* interactions = NULL;
ntk_notification_error error = ntk_notification_add_interaction_listener(&on_interaction, NULL,
                                                                         &release_user_data, &interactions);
ntk_notification_listener* shown = NULL;
error = ntk_notification_add_shown_listener(&on_shown, NULL, &release_user_data, &shown);

/* メインスレッドから呼んだ場合、これが戻った後にコールバックへ届くイベントはありません。別の
   スレッドから呼んだ場合は、release_user_data が呼ばれるまでイベントが届くことがあります。
   以後、ハンドルは無効です。ライブラリが自分からリスナーを削除することはありません。 */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(shown);
```

#### 通知のエラー

`ntk_notification_error` です。値 0〜5 は、Android の C ABI のすべての機能で同じ意味です。

| 値 | 名前 | 条件 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 成功 |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 不正な引数: `NULL`、不正な UTF-8、範囲外の値、誤った `struct_size` |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | 初期化の前に呼ばれた |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | このバージョンが知らない部分に、構造体が 0 以外の値を持っている |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | その他の失敗 |
| 5 | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` | メモリが不足した |
| 6 | `NTK_NOTIFICATION_ERROR_CANCELED` | 権限のリクエストが `ntk_notification_cancel_permission_request` でキャンセルされた |
| 7 | `NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM` | 権限ダイアログを表示していた Activity が破棄された |
| 8 | `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` | 権限のリクエストか設定画面を、バックグラウンドから求めた |
| 9 | `NTK_NOTIFICATION_ERROR_HOST_START_FAILED` | ライブラリが透明なホスト Activity を開始できなかった |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 権限がないか通知がオフの状態での `show`、`update`、過去の時刻の `schedule` |
| 11 | `NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED` | 正確なアラームの権限がない状態での、未来の時刻への正確な `schedule` |
| 12 | `NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND` | アイコン、画像、レイアウト、ビューのいずれかの名前が見つからなかった |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | 保存済みのスケジュールを書き込めなかった |
| 14 | `NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED` | Android が進捗フォアグラウンドサービスの開始や到達を拒否した |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | どの設定画面も開けなかった |

`ntk_android_init` は `ntk_android_error` を返します。`NONE`（0）、`INVALID_PARAMETER`（1。`env` か `context` が `NULL`）、`CLASS_NOT_FOUND`（2。AAR のクラスがないか、R8 で名前が変えられた。再試行しても解決しません）、`JNI_FAILURE`（3。一時的なもので、後でもう一度呼びます。詳細は logcat のタグ `ntk` にあります）、`IN_PROGRESS`（4。別のスレッドが初期化中。後でもう一度呼びます）です。

| Kotlin の API | C ABI |
|---|---|
| `AndroidNotificationManager.getInstance` | -（関数はマネージャーを必要としません） |
| `LibraryRuntime.ensureInitialized` | `ntk_android_init` / `ntk_android_is_initialized` |
| `NotificationChannel` | `ntk_notification_channel_create` と 9 個のセッター |
| `AndroidNotificationCommand` | `ntk_notification_content_create` とそのセッター |
| `NotificationEventIntents` | `ntk_notification_content_set_tap` / `_add_action` / `_add_view_click` / `_set_dismiss_event` / `_set_full_screen` / `_add_data` |
| `show` / `update` | `ntk_notification_show` / `ntk_notification_update` |
| `cancel` / `cancelAll` | `ntk_notification_remove` / `ntk_notification_remove_all` |
| `createChannel` / `deleteChannel` | `ntk_notification_create_channel` / `ntk_notification_delete_channel` |
| `schedule` / `cancelScheduled` / `cancelAllScheduled` / `isScheduled` | `ntk_notification_schedule` / `_cancel_scheduled` / `_cancel_all_scheduled` / `_is_scheduled` |
| `startProgress` / `updateProgress` / `completeProgress` / `stopProgress` | `ntk_notification_start_progress` / `_update_progress` / `_complete_progress` / `_stop_progress` |
| `hasPermission` / `areNotificationsEnabled` / `canScheduleExactAlarms` | `ntk_notification_has_permission` / `_are_enabled` / `_can_schedule_exact_alarms` |
| `requestPermission` / `cancelPermissionRequest` | `ntk_notification_request_permission` / `ntk_notification_cancel_permission_request` |
| `openSettings` | `ntk_notification_open_settings_async`（フォアグラウンドの Activity から） |
| `interactions` / `shown` | `ntk_notification_add_interaction_listener` / `ntk_notification_add_shown_listener` |
| `EventHub.Registration.remove` | `ntk_notification_listener_remove` |

C ABI にないもの: `createChannels`、`getActive`、`restoreScheduled`、Media・DecoratedMediaCustomView・Call の各スタイル、`largeIconBitmap`、独自の `PendingIntent`、通話のフォアグラウンドサービスです。

---

## iOS

iOS 18.0 以降のローカル通知です。iOS ライブラリ 2.0.0 は、1 つの実装の上に 2 つの公開 API を用意しています。サンプルアプリは Swift の API を使います。

| API | 名前 | モジュール / ヘッダー | 成果物 |
|---|---|---|---|
| Swift の API | `IosNotificationManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `ios-native-toolkit-capi-2.0.0.xcframework`（`ios-native-toolkit-2.0.0.xcframework` と一緒に使います） |

C ABI は、この節の最後の [C ABI](#c-abi-1) で説明します。1.x から移行する場合は、[1.x からの変更点](#1x-からの変更点-1) と [iOS ライブラリを 2.0.0 へ移行する](index.ja.md#ios-ライブラリを-200-へ移行する) を読んでください。

### IosNotificationManager

- `IosNotificationManager.shared` はプロセスに 1 つのマネージャーです。`Sendable` で、特に記載がない限り、どのメソッドもどのスレッドから呼んでも構いません。
- イベント（タップ、アクションボタン、返信）と、アプリがフォアグラウンドにある間の通知の表示は、システムの通知 delegate を通じて届きます。そのため、起動時に `IosNotificationManager.installDelegate()` が必要です（[セットアップ](#セットアップ-1) を参照）。表示、スケジュール、一覧、削除、バッジ、カテゴリ、権限は、delegate がなくても動きます。
- すべての `completion` はメインスレッドで、ちょうど 1 回呼ばれ、呼び出しの中で呼ばれることはありません。completion の型は `@MainActor @Sendable` なので、SwiftUI のビューに書いたクロージャからビューの状態をそのまま使えます。
- 各操作は、`(isSuccess, errorMessage)` のような 1.x のコールバック形式を保っています。`errorMessage` は `NotificationError` の固定の英語の説明です。各操作には同じ名前の `async` 形式もあります。`show`、`update`、`schedule`、`setBadgeCount`、`requestPermission(options:presenter:)`、`openNotificationSettings(presenter:)` は `async throws` です。`getScheduled`、`getDelivered`、`hasPermission`、`authorizationStatus`、`registerCategory`、`removeCategory` は `async` で、エラーを投げません。
- ライブラリは、自身が追加するすべての通知の userInfo にキー `com.jonghyunkim.nativetoolkit` を加え、自身の通知をほかの通知と区別します。このキーを使うアプリの userInfo は拒否され（`reservedUserInfoKey`）、ライブラリが返すすべての userInfo からこのキーは取り除かれます。
- 通知の権限がないと、システムは `show`、`update`、`schedule` に成功を報告しますが、何も保持しません。保留中のリクエストは残らず、権限が許可される前にスケジュールした通知が後で発火することもありません。先に `authorizationStatus` か `hasPermission` を確認してください。サンプルアプリは、これらの呼び出しの前に毎回 `hasPermission` を確認しています。C ABI はこの確認を自身で行います（[C ABI](#c-abi-1) を参照）。
- `setup()`、`onActionReceived`、`onTextInputActionReceived`、`NotificationPermissionHelper` は動作を変えずに残っていますが、非推奨です。このページでは、それぞれに代わる API を使います。

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager.png" alt="Example_IosNotificationManager" width="400" />
</p>

---

### 1.x からの変更点

| 1.x | 2.0.0 |
|---|---|
| `IosNotificationManager.setup()` | メインスレッドで、起動が終わる前に `IosNotificationManager.installDelegate()` を呼びます。`setup()` は非推奨で、これを呼びます。ほかのスレッドでは何もインストールしません |
| マネージャーが `UNUserNotificationCenterDelegate` で、アプリの delegate を置き換えていた | 内部の delegate が、それより前に設定されていた delegate を保持し、ライブラリのものではない通知をその delegate に転送します（[ほかの通知と以前の delegate](#ほかの通知と以前の-delegate) を参照） |
| `onActionReceived` / `onTextInputActionReceived` | `responses` のリスナー（[通知イベント](#通知イベント) を参照）。古いレシーバーも、リスナーに加えて呼ばれます。どちらか一方を使ってください |
| `openSettingsFor` が設定アプリにあるアプリのページを開いていた | リクエストは `settingsRequests` に届きます。ライブラリは何も開きません |
| どの userInfo もそのまま渡されていた | キー `com.jonghyunkim.nativetoolkit` は予約済みで、すべての値はプロパティリストの値でなければなりません（[userInfo の確認](#userinfo-の確認) を参照） |
| `NotificationError` のケースがシステムの `Error` を持っていた | 安定したケースになりました。システムの失敗は `FailureDetail`（ドメインとコード）を持ちます。`attachmentLoadFailed(_:)` は `attachmentLoadFailed(identifier:detail:)` になり、`addRequestFailed(_:)` と `setBadgeCountFailed(_:)` は `FailureDetail` を持ちます。削除: `permissionNotDetermined`、`attachmentInvalidURL`、`unknown(_:)`。追加: `authorizationFailed(_:)`、`reservedUserInfoKey`、`invalidUserInfo`、`invalidTrigger`、`notForeground`、`openSettingsFailed`、`delegateNotInstalled`（[エラーケース](#エラーケース) を参照） |
| `registerCategory(_:)` はカテゴリが登録される前に戻っていた | 変更は呼び出しの順に適用され、同じ識別子のカテゴリは置き換えられます。省略可能な `completion` は変更の後に来ます |
| 1.x がスケジュールまたは表示した通知 | これまでどおり一覧に出てキャンセルでき、userInfo も変わりません。タップは `responses` に届きます。ただし、`installDelegate()` の前に設定されていた delegate が `didReceive` を実装している場合は、その delegate に届きます |

iOS ライブラリの 2.0.0 でのそのほかの変更（`async` のコンテキストで `await` が必要になる呼び出しなど）は、[iOS ライブラリを 2.0.0 へ移行する](index.ja.md#ios-ライブラリを-200-へ移行する) にあります。

---

### セットアップ

`ios-native-toolkit-2.0.0.xcframework` をアプリのターゲットに追加し（Embed & Sign）、`import IosLibrary` します。Xcode 26.3 以降でビルドしてください。

#### delegate のインストール

`installDelegate()` は、ライブラリの `UNUserNotificationCenter` の delegate をインストールします。ライブラリは、アプリがフォアグラウンドにある間に自身の通知を表示するためと、ユーザーの応答を受け取るために、この delegate を必要とします。

- **メインスレッド専用です。** ほかのスレッドでは `.notMainThread` を返し、何も変更しません。同期的で、待つことはなく、`.installed` を返します（delegate がすでにインストールされていた場合も同じです）。
- **起動が終わる前に呼びます。** `application(_:didFinishLaunchingWithOptions:)` が戻る前か、`scene(_:willConnectTo:options:)` の中で呼んでください。SwiftUI のアプリでは、`App.init` と、`UIApplicationDelegateAdaptor` の `application(_:didFinishLaunchingWithOptions:)` のどちらでも構いません。システムは、アプリを起動した応答（コールドスタート時のタップ）を、起動処理が戻った時点で設定されている delegate にだけ渡します。後でインストールしてもライブラリは動きますが、その応答は失われます。
- **インストールしないと、** アプリがフォアグラウンドにある間はライブラリの通知が表示されず、イベントも届きません。`responses.addListener`、`settingsRequests.addListener`、`launchResponse()` は `NotificationError.delegateNotInstalled` を投げます。
- **それより前に設定されていた delegate**（アプリ自身のもの、またはほかのコンポーネントのもの）は以前の delegate になり、ライブラリのものではない通知を受け取ります（[ほかの通知と以前の delegate](#ほかの通知と以前の-delegate) を参照）。アプリ自身の delegate は、`installDelegate()` を呼ぶ前に設定してください。`UNUserNotificationCenter` が delegate を保持するのと同じく、ライブラリは以前の delegate を弱参照で保持します。アプリでその delegate への強参照を保持してください。保持しないと解放され、その delegate が受け取るはずの通知はライブラリが処理します。
- **後から `UNUserNotificationCenter.current().delegate` を置き換えないでください。** ライブラリは警告をログに出すだけで、イベントとフォアグラウンドでの表示は止まります。`installDelegate()` をもう一度呼ぶと元に戻り、置き換えたオブジェクトが唯一の以前の delegate になります。これが起動の後に起きると、コールドスタート時のタップは失われます。置き換えたオブジェクトがライブラリへ非同期に転送する場合は、`installDelegate()` をもう一度呼ばないでください（約束の範囲の外です）。
- `IosNotificationManager.isDelegateInstalled` は、このプロセスで delegate がインストールされたかどうかを示します。

サンプルアプリは、アプリケーション delegate からインストールしています。

```swift
import IosLibrary
import SwiftUI
import UIKit

@main
struct MyApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate {
    private var responseRegistration: NotificationEventRegistration?
    private var settingsRegistration: NotificationEventRegistration?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        // メインスレッドで、起動処理が戻る前に呼びます。
        IosNotificationManager.installDelegate()   // .installed。メインスレッド以外では .notMainThread
        // アプリを起動した応答がリスナーに届くよう、リスナーもここで追加します。
        addListeners()
        return true
    }
}
```

#### 起動時のリスナー登録

`responses` は、本体のタップ、アクションボタン、テキスト入力の返信、カスタムの消去アクション（`.customDismissAction` を持つカテゴリ）について `NotificationResponseEvent` を届けます。`settingsRequests` は、システムがアプリ独自の通知設定を表示するよう求めたときに `NotificationSettingsRequest` を届けます（[フォアグラウンドからの権限と設定](#フォアグラウンドからの権限と設定) を参照）。

```swift
extension AppDelegate {
    func addListeners() {
        do {
            responseRegistration = try IosNotificationManager.shared.responses.addListener { event, _ in
                // event.notificationIdentifier、event.actionIdentifier、event.categoryIdentifier、
                // event.userText（返信、または nil）、event.userInfo、event.isLaunchResponse
                if event.userText != nil {
                    // テキスト入力の返信。
                } else if event.actionIdentifier == UNNotificationDefaultActionIdentifier {
                    // 本体のタップ。
                } else if event.actionIdentifier == UNNotificationDismissActionIdentifier {
                    // 消去された（.customDismissAction を持つカテゴリ）。
                } else {
                    // アクションボタン: サンプルのカテゴリでは "open" か "delete"。
                }
            }
            settingsRegistration = try IosNotificationManager.shared.settingsRequests.addListener { request, _ in
                // アプリ独自の通知設定画面を表示します。
                // 設定アプリからのリクエストでは、request.notificationIdentifier は nil です。
            }
        } catch {
            // NotificationError.delegateNotInstalled: installDelegate() が delegate をインストールしていません。
        }
    }
}
```

`UNNotificationDefaultActionIdentifier` と `UNNotificationDismissActionIdentifier` は `import UserNotifications` で使えます。

- リスナーの追加と削除はメインアクターで行います。リスナーはメインアクターで呼ばれます。呼ばれるのは、システムの delegate の呼び出しが戻った後、ライブラリがシステムの完了ハンドラーを呼ぶ前です。
- すべてのリスナーがすべてのイベントを受け取ります。ハブにリスナーがない間、ハブは最大 32 件のイベントを保持し（古いものから捨てます。保持はプロセスが続く間です）、次のリスナーへ `addListener` の中で、届いた順に渡します。そのため、起動時に追加したリスナーは、アプリを起動したタップを受け取ります。
- `event.userInfo` は、ライブラリのキーを除いた `[String: NotificationUserInfoValue]` のツリーです。イベントの説明には、返信の長さと userInfo のキーの数だけが表示されます。

---

### パーミッション

#### 通知権限をリクエストする

```swift
IosNotificationManager.shared.requestPermission { isSuccess, errorMessage in
    if isSuccess {
        // 許可された
    } else {
        // 拒否された。errorMessage は "Notification permission was denied." です。ダイアログは
        // 再び表示されません。ユーザーが設定アプリで通知を有効にします。
    }
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RequestPermission.png" alt="Example_IosNotificationManager_RequestPermission" width="400" />
</p>

この形式は、1.x と同じく、アプリがフォアグラウンドにあるかを確認せずに `[.alert, .sound, .badge]` を求めます。拒否と失敗を区別する結果が必要な場合や、フォアグラウンドを確認したい場合は、[フォアグラウンドからの権限と設定](#フォアグラウンドからの権限と設定) を参照してください。

#### 権限の確認

```swift
IosNotificationManager.shared.hasPermission { hasPermission in
    // authorized と provisional では true、それ以外（ephemeral を含む）では false
}
```

#### 認証ステータスの取得

```swift
IosNotificationManager.shared.authorizationStatus { status in
    // .notDetermined / .denied / .authorized / .provisional / .ephemeral / .unknown
}
```

#### 通知設定を開く

```swift
IosNotificationManager.shared.openNotificationSettings()
```

設定アプリにあるアプリの通知設定ページを開きます。開いたかどうかは報告しません。報告が必要な場合は `openNotificationSettings(presenter:completion:)` を使います。

---

### 通知の表示

`NotificationContent` を作成して `show(content:trigger:completion:)` を呼び出します。トリガーがなければ、通知はすぐに配信されます。リクエストの識別子は `content.id` で、同じ識別子の新しいリクエストは古いものを置き換えます。

#### 即時表示

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Immediate Notification",
    body: "Displayed now",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(content: content) { isSuccess, errorMessage in
    // errorMessage は nil か、NotificationError の固定の英語のテキスト
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_ShowImmediate.png" alt="Example_IosNotificationManager_ShowImmediate" width="400" />
</p>

`content` は `sending` パラメーターです。呼び出しの後に使わない値を渡してください。

#### 添付ファイル付き即時表示

アプリにバンドルした画像ファイルを添付します。通知を展開（長押し）すると表示されます。

```swift
guard let imageURL = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png") else { return }

let attachment = NotificationAttachment(identifier: "app-icon", fileURL: imageURL)
let content = NotificationContent(
    id: "sample-notification",
    title: "Immediate Notification with Attachment",
    body: "Displayed with app icon attachment",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"],
    attachments: [attachment]
)

IosNotificationManager.shared.show(content: content) { isSuccess, errorMessage in
    // 存在しないファイルは attachmentLoadFailed で失敗し、何も追加されません。
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_ShowImmediateWithAttachment.png" alt="Example_IosNotificationManager_ShowImmediateWithAttachment" width="400" />
</p>

画像、音声、動画を添付できます。ライブラリは、リクエストを追加する前に、ファイル URL のファイルが存在するかを確認します。

#### 時間間隔トリガー

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "5s Notification",
    body: "Will be shown after 5 seconds",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(5.0, repeats: false)
) { isSuccess, errorMessage in
    // ...
}
```

間隔は 0 より大きく、繰り返す場合は 60 秒以上でなければなりません。それ以外の間隔は `invalidTrigger` で失敗し、何も追加されません（そのまま渡すと、システムがプロセスを終了させるためです）。`NotificationTrigger.isValid` で事前に確かめられます。

#### カレンダートリガー

サンプルアプリは、今から 1 分後に発火させます。

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Calendar Notification",
    body: "Will be shown in one minute",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)
let nextDate = Calendar.current.date(byAdding: .minute, value: 1, to: Date()) ?? Date()
let components = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute, .second], from: nextDate)

IosNotificationManager.shared.show(
    content: content,
    trigger: .calendar(components, repeats: false)
) { isSuccess, errorMessage in
    // ...
}
```

#### 位置情報トリガー

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Location Notification",
    body: "You arrived at Tokyo Station",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(
    content: content,
    trigger: .location(
        identifier: "tokyo-station",
        latitude: 35.6812,
        longitude: 139.7671,
        radius: 100,
        notifyOnEntry: true,
        notifyOnExit: false
    )
) { isSuccess, errorMessage in
    // 登録された。端末が領域に入ると通知が発火します。
}
```

位置情報トリガーには、位置情報の権限と、`Info.plist` の位置情報の利用説明文が必要です。ライブラリは位置情報の権限をリクエストしません。

---

### 更新・キャンセル・削除

```swift
let updated = NotificationContent(
    id: "sample-notification",
    title: "Updated Notification",
    body: "This content was updated",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.update(
    identifier: "sample-notification",
    content: updated,
    trigger: nil
) { isSuccess, errorMessage in
    // ...
}

// 保留中（スケジュール済み）の通知をキャンセル
IosNotificationManager.shared.cancel(identifier: "sample-notification")

// 保留中の通知をすべてキャンセル
IosNotificationManager.shared.cancelAll()

// 配信済みの通知を通知センターから削除
IosNotificationManager.shared.removeDelivered(identifier: "sample-notification")

// 配信済みの通知を通知センターからすべて削除
IosNotificationManager.shared.removeAllDelivered()
```

- `update` は `identifier` の保留中のリクエストを削除し、新しい内容をその識別子で追加します（何も保留されていなかった場合も同じです）。`content.id` は使われません。検査で拒否された内容（userInfo、トリガー、存在しない添付ファイル）では、保留中のリクエストはそのまま残ります。検査の後でシステムが新しいリクエストを追加しなかった場合（`addRequestFailed`）、古いリクエストはすでに消えています。
- `cancel` と `cancelScheduled` は同じ操作です。保留中のリクエストを削除し、配信済みの通知はそのまま残します。`cancelAll` と `cancelAllScheduled` も同じです。
- `cancelAll`、`cancelAllScheduled`、`removeAllDelivered` は、アプリのほかの部分（ほかのコンポーネントやアプリ自身のコード）が追加したものも削除します。
- 削除は非同期に行われます。`removeDelivered`、`removeAllDelivered`、`cancelScheduled`、`cancelAllScheduled` は省略可能な `completion` を受け取ります。削除の後に通知を追加するには、その `completion` から追加してください。

---

### スケジュール通知

```swift
let content = NotificationContent(
    id: "scheduled-notification",
    title: "Scheduled Notification",
    body: "Scheduled in 10 seconds",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "scheduled-notification"]
)

IosNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(10.0, repeats: false),
    identifier: "scheduled-notification"
) { isSuccess, errorMessage in
    // ...
}
```

トリガーは必須で、[通知の表示](#通知の表示) で示した 3 種類のどれでも使えます。リクエストの識別子は `identifier` で、`content.id` は使われません。

#### スケジュールのキャンセル

```swift
// 特定のスケジュールをキャンセル
IosNotificationManager.shared.cancelScheduled(identifier: "scheduled-notification")

// すべてのスケジュールをキャンセル
IosNotificationManager.shared.cancelAllScheduled()
```

---

### クエリ

```swift
// 保留中（未配信）の通知リクエスト
IosNotificationManager.shared.getScheduled { requests in
    let ids = requests.map { $0.identifier }.joined(separator: ", ")
}

// 通知センターに表示されている通知
IosNotificationManager.shared.getDelivered { notifications in
    let ids = notifications.map { $0.identifier }.joined(separator: ", ")
}
```

`ScheduledNotification` と `ActiveNotification` は、識別子、タイトル、サブタイトル、本文、カテゴリの識別子を持ちます（`ActiveNotification` は配信日時の `date` も持ちます）。ライブラリのキーを除いた userInfo はツリーとして `userInfoValues` にあり、`userInfo` はそこから、1.x と同じように読める Foundation の辞書を作ります。

---

### バッジ

```swift
// バッジ数を設定
IosNotificationManager.shared.setBadgeCount(1) { isSuccess, errorMessage in
    // ...
}

// 0 でバッジを消去
IosNotificationManager.shared.setBadgeCount(0) { isSuccess, errorMessage in
    // ...
}
```

---

### カテゴリとアクション

カテゴリは、`categoryIdentifier` でそのカテゴリを指定した通知に、アクションボタンとテキスト入力を加えます。

#### カテゴリの登録

```swift
let category = NotificationCategory(
    identifier: "sample-category",
    actions: [
        NotificationAction(
            identifier: "open",
            title: "Open",
            options: [.foreground]
        ),
        NotificationAction(
            identifier: "delete",
            title: "Delete",
            options: [.destructive]
        )
    ],
    textInputActions: [
        TextInputNotificationAction(
            identifier: "reply",
            title: "Reply",
            buttonTitle: "Send",
            textInputPlaceholder: "IosLibraryExample reply"
        )
    ],
    options: [.customDismissAction]
)

IosNotificationManager.shared.registerCategory(category)
```

`categoryIdentifier: "sample-category"` を指定した通知を表示し、長押しするとアクションが表示されます。

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_Category.png" alt="Example_IosNotificationManager_Category" width="400" />
</p>

- アクションのタップと返信はイベントとして届きます（[起動時のリスナー登録](#起動時のリスナー登録) を参照）。`actionIdentifier` は `"open"`、`"delete"`、`"reply"` のいずれかで、返信は `userText` を持ちます。
- カテゴリの変更は、呼び出しの順に 1 つずつ適用されます。カテゴリを登録すると、同じ識別子のカテゴリが置き換えられます。
- `NotificationCategoryOptions.allowAnnouncement` は非推奨で、効果はありません（iOS 15 以降、システムが無視します）。

登録した直後にそのカテゴリを使う通知を送るには、カテゴリが登録された後に呼ばれる `completion` から送ってください。

```swift
IosNotificationManager.shared.registerCategory(category) {
    // 登録された。これ以降に送る通知にはアクションが表示されます。
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RegisterCategoryWithCompletion.png" alt="Example_IosNotificationManager_RegisterCategoryWithCompletion" width="400" />
</p>

#### カテゴリの削除

```swift
IosNotificationManager.shared.removeCategory(identifier: "sample-category")
```

`removeCategory` も省略可能な `completion` を受け取ります。

---

### 通知イベント

サンプルアプリの「Swift API (2.0.0)」セクションで、イベントハブを試せます。リスナー自体は起動時に追加します（[起動時のリスナー登録](#起動時のリスナー登録) を参照）。

#### リスナーの追加と削除

ハブには任意の数のリスナーを登録できます。後でリスナーを削除するために `NotificationEventRegistration` を保持してください。手放してもリスナーは削除されません。

```swift
// メインアクターで。
do {
    secondRegistration = try IosNotificationManager.shared.responses.addListener { event, registration in
        // 最初のリスナーと同じく、すべての応答で呼ばれます。
        // ここで registration.remove() を呼ぶと、このリスナーをその中から止められます。
    }
} catch {
    // NotificationError.delegateNotInstalled
}

// 後で:
secondRegistration?.remove()   // すぐに削除されます。2 回目の呼び出しは何もしません
secondRegistration = nil
```

保持されたイベントは、リスナーがない間に最初に追加されたリスナーへ、1 回だけ渡されます。ほかのリスナーが登録されている間に追加したリスナーは、追加の後に届いたイベントだけを受け取ります。

#### 起動時の応答

`launchResponse()` は、アプリを起動した応答を `isLaunchResponse` を設定して返します。ない場合は `nil` を返します。

```swift
// メインアクターで。
do {
    if let event = try IosNotificationManager.shared.launchResponse() {
        // event.notificationIdentifier、event.actionIdentifier、event.isLaunchResponse == true
    } else {
        // （まだ）ない
    }
} catch {
    // NotificationError.delegateNotInstalled
}
```

- 起動時の応答とは、アプリをフォアグラウンドに出す、プロセスで最初の応答（本体のタップ、または `.foreground` を持つアクション）のうち、アプリが初めてアクティブになる前に届き、ライブラリが処理したものです。以前の delegate に転送された応答が、起動時の応答になることはありません。
- アプリが初めてアクティブになるまでは、`nil` が後で応答に変わることがあります。その後は、結果は変わりません。アプリがすでにアクティブな状態で delegate が初めてインストールされた場合は `nil` です。
- 同じ応答は、`isLaunchResponse` が設定された状態で `responses` のリスナーにも届きます。処理は 1 か所だけで行ってください。確実なのはリスナーのほうです。
- バックグラウンドのアクションでアプリが起動した直後にユーザーがアプリをフォアグラウンドに出すと、そのアクションが起動時の応答として扱われることがあります。

#### ほかの通知と以前の delegate

ライブラリは自身の通知（userInfo にライブラリのキーがあるもの）を自身で処理し、以前の delegate に見せることはありません。キーのない通知（アプリ自身のもの、ほかのコンポーネントのもの、プッシュ通知、ライブラリの 1.x が追加したもの）は、以前の delegate がその delegate メソッドを実装していれば、その delegate に送られます。実装していなければ、ライブラリが自身の通知と同じように処理します。

| delegate メソッド | 以前の delegate が実装している | 以前の delegate がない、または実装していない |
|---|---|---|
| `willPresent` | 表示方法は以前の delegate が決めます | `foregroundPresentationOptions`（既定値は `[.banner, .list, .sound, .badge]`）で表示されます |
| `didReceive` | 以前の delegate に送られます。ライブラリのイベントはありません | `responses` に届きます |
| `openSettingsFor` | 以前の delegate に送られます（設定アプリからのリクエストも同じです） | `settingsRequests` に届きます |

そのため、独自の delegate を持たないアプリでは、更新前に 1.x がスケジュールした通知とアプリ自身の通知は、1.x と同じく、フォアグラウンドで表示され、そのタップは `responses` に届きます。独自の delegate が `didReceive` を実装しているアプリでは、それらのタップはその delegate に届きます。

`IosNotificationManager.shared.foregroundPresentationOptions` は、ライブラリが処理する通知を、アプリがフォアグラウンドにある間にどう表示するかを設定します。

---

### エラーと async 形式

#### userInfo の確認

`show`、`update`、`schedule` は最初に userInfo を確認します。予約済みのキーを使っているか、プロパティリストの値（文字列、数値、ブール値、日付、データ、配列、文字列をキーとする辞書）ではない値を含んでいる場合は、何も追加しません（`update` は何も削除しません）。サンプルアプリは `async` 形式でこれを示しています。

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Reserved Key",
    body: "Never shown",
    categoryIdentifier: "sample-category",
    userInfo: ["com.jonghyunkim.nativetoolkit": 1]
)

Task {
    do {
        try await IosNotificationManager.shared.show(content: content, trigger: nil)
    } catch let error as NotificationError {
        // ここでは .reservedUserInfoKey。URL(string: "https://example.com")! のような値は
        // .invalidUserInfo で失敗します。
    } catch {
        // ここには来ません。IosNotificationManager が投げるのは NotificationError だけです。型を指定しない
        // throws なのは、ユースケースがアプリ独自の NotificationRepository も受け取るためです。
    }
}
```

`async` 形式は、投げるエラーの型を指定せずに `async throws` と宣言されていますが、ライブラリが投げるのは `NotificationError` だけです。トリガーなしで `async` 形式を選ぶには `trigger: nil` と書きます。`show(content:)` だけでは、コールバック形式になります。

#### フォアグラウンドからの権限と設定

`requestPermission(options:presenter:completion:)` と `openNotificationSettings(presenter:completion:)` は `PresenterSelection` を受け取り、型付きの結果を報告します。

| `presenter` | `requestPermission` | `openNotificationSettings` |
|---|---|---|
| `.firstActiveScene` | 1.x の形式と同じく、すぐに求めます | 1.x の形式と同じく、すぐに開きます |
| `.foreground`、`.viewController(_:)` | 先に状態を読みます。状態が決まっていれば何も求めず、その状態で答えます（`authorized`、`provisional`、`ephemeral` は `true`）。`notDetermined` の場合、アプリがフォアグラウンドにない間は `notForeground` で失敗し（ダイアログは表示されません）、それ以外では求めます | アプリがフォアグラウンドにない間は `notForeground` で失敗し、それ以外では開きます |

```swift
// async 形式: 許可されると true、拒否されると false（拒否はエラーではありません）。
Task {
    do {
        let granted = try await IosNotificationManager.shared.requestPermission(
            options: [.alert, .sound, .badge, .providesAppNotificationSettings],
            presenter: .foreground
        )
    } catch let error as NotificationError {
        // .notForeground、またはリクエスト自体が失敗したときは .authorizationFailed(detail)
    } catch {
    }
}

// C ABI が使うのと同じコールバック形式。
IosNotificationManager.shared.openNotificationSettings(presenter: .foreground) { result in
    // システムがページを開くと .success(())。それ以外は .failure(.notForeground) か
    // .failure(.openSettingsFailed)。通常は、アプリがバックグラウンドに移った後に届きます。
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RequestPermissionWithAppSettings.png" alt="Example_IosNotificationManager_RequestPermissionWithAppSettings" width="400" />
</p>

- システムがアプリ独自の通知設定を表示するリクエスト（`settingsRequests`）を送るのは、`.providesAppNotificationSettings` を求めたアプリだけです。そのとき設定アプリは、通知のページにアプリの設定へのリンクを表示します。
- `.foreground` か `.viewController(_:)` では、権限がすでに決まっているアプリには再び求めないため、後から加えたオプション（`.providesAppNotificationSettings` など）は求められません。すべてのオプションを最初のリクエストに入れるか、`.firstActiveScene` で求めてください。
- `.viewController { [weak self] in self }` は、フォアグラウンドのシーンを探す代わりに、アプリのビューコントローラーを確認します。

#### エラーケース

`NotificationError` のケースです。`errorDescription` は固定の英語の文で、コールバック形式の `errorMessage` としても渡されます。

| ケース | 条件 |
|---|---|
| `permissionDenied` | `requestPermission` の 1.x のコールバック形式が、拒否をこのテキストで報告します。投げるのは非推奨の `NotificationPermissionHelper` だけです |
| `attachmentLoadFailed(identifier:detail:)` | 添付ファイルを作れなかった、またはそのファイルが存在しない（`NSCocoaErrorDomain`、`NSFileReadNoSuchFileError`） |
| `addRequestFailed(_:)` | システムがリクエストを追加しなかった（`show`、`update`、`schedule`） |
| `setBadgeCountFailed(_:)` | システムがバッジ数を設定しなかった |
| `authorizationFailed(_:)` | 権限のリクエスト自体が失敗した（拒否ではない） |
| `reservedUserInfoKey` | userInfo がキー `com.jonghyunkim.nativetoolkit` を使っている |
| `invalidUserInfo` | userInfo にプロパティリストの値ではない値がある |
| `invalidTrigger` | 時間間隔が 0 以下、または繰り返しで 60 未満 |
| `notForeground` | アプリがフォアグラウンドにない間の `.foreground` か `.viewController(_:)` |
| `openSettingsFailed` | システムが設定ページを開かなかった |
| `delegateNotInstalled` | `installDelegate()` の前のリスナーか `launchResponse()` |

`FailureDetail` は、システムが報告した `NSError` のドメインとコードを持ちます。ライブラリはライブラリエボリューションを有効にしてビルドされており、ケースが追加されることがあります。`NotificationError` を `switch` で分岐するときは `@unknown default` を書いてください。

---

### C ABI

- C から、そして C のライブラリを呼べる言語（C#、Rust、Dart、Go など）から同じ通知を使うための API です。関数は `ios-native-toolkit-capi-2.0.0.xcframework` の `IosLibraryCApi.framework` にあり、Swift の API を呼び出します。`ios-native-toolkit-capi-2.0.0.xcframework` と `ios-native-toolkit-2.0.0.xcframework` の両方をアプリのターゲットに追加してください（Embed & Sign）。ヘッダーは `<NativeToolkitC/Common.h>` と `<NativeToolkitC/Notification.h>` です（フレームワークからは `<IosLibraryCApi/NativeToolkitC/Notification.h>`。`dist/1.15.0/ios/include/NativeToolkitC/` にもあります）。Objective-C は `@import IosLibraryCApi;` でフレームワークのモジュールをインポートできます。要件と XCFramework を追加する手順はマニュアルトップの [対応プラットフォーム: iOS](index.ja.md#対応プラットフォーム-ios実機-arm64--simulator-arm64-x86_64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.ja.md#c-abi-1) にあります。
- **delegate。** イベントとフォアグラウンドでの表示には `ntk_notification_install` が必要です。[delegate のインストール](#delegate-のインストール) の `installDelegate()` と同じく、ホストのネイティブコード（アプリケーション delegate、または `scene:willConnectToSession:options:` のシーン delegate）が、起動が終わる前にメインスレッドで呼びます。メインスレッドで呼ぶ必要があるのはこの関数だけです。ほかのスレッドでは、すぐに `NTK_NOTIFICATION_ERROR_WRONG_THREAD` を返し、何もしません。`UIApplicationMain` の前に呼ぶことは契約の範囲外です。C ABI と Swift の API は同じ delegate をインストールするため、どちらを呼んでも、両方を呼んでも構いません。インストールされるまでは、2 つの `_add_*_listener` 関数と `ntk_notification_get_launch_response_async` は `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` を返します。ほかの関数は動きます。以前の delegate の規則は [ほかの通知と以前の delegate](#ほかの通知と以前の-delegate) と同じです。
- **スレッド。** ほかのすべての関数はどのスレッドからでも呼べ、メインスレッドを待つものはありません。完了、イベント、受け付けられた呼び出しの `release` はメインスレッドで呼ばれ、呼び出しをメインスレッドから行った場合、その呼び出しの中で呼ばれることはありません。別のスレッドから呼んだ場合は、完了が関数の戻る前に来ることがあるため、完了は `user_data` で対応付けてください。
- **`release`。** コールバックを取る関数が `NTK_NOTIFICATION_ERROR_NONE` を返したら、受け付けられたことを意味します。その場合、コールバックはプロセスが続く間にちょうど 1 回来て、その後に `release`（`NULL` でなければ）が来ます。それ以外の値は拒否を意味します。コールバックは呼ばれず、`release` は関数が戻る前に呼び出し元のスレッドですでに呼ばれています。`NULL` のコールバックは拒否されます。
- **内容のビルダー**（`ntk_notification_content`）は Swift の API の既定値（既定のサウンド、バッジなし）から始まり、セッターが受け取ったものをコピーします。スレッドセーフではありません。セッターに `NULL` の文字列を渡すと既定値に戻ります。操作は内容をコピーするため、呼び出しが戻った後に内容を解放したり変更したりして構いません。`_free(NULL)` は何もしません。
- **構造体。** 0 で埋めて `struct_size` に構造体の `sizeof` を設定したものが既定値で、`reserved` フィールドは 0 でなければなりません。`ntk_notification_trigger` では、0 は繰り返さない `TIME_INTERVAL` トリガーで、領域に入ったときに通知し（`not_notify_on_entry` が 0）、出たときには通知しません（`notify_on_exit` が 0）。ただし `interval_seconds` の 0 は拒否されるため、使う種類のフィールドを設定してください。`ntk_notification_action` では、0 は SF Symbol なし、オプションなしです。`ntk_notification_category` では、オプションなし、アクションなし、テキスト入力アクションなしです。識別子とタイトル、テキスト入力アクションのボタンタイトルとプレースホルダーは必須です。`NULL` は拒否されますが、タイトルは空文字列でも構いません。範囲外の値、未知のビット、必要な場所での空の識別子、誤った `struct_size` は `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` を返します。ブール値は `int32_t` です。
- **文字列** は NUL 終端の UTF-8 で、厳密に確認されます。不正な UTF-8 は `INVALID_PARAMETER` です。返されるテキストは UTF-8 で、不正なサロゲートと U+0000 は U+FFFD に置き換えられ、ハンドルが解放されるまで有効です。`out_size` は `NULL` でも構いません。
- **権限の確認。** Swift の API と異なり、`ntk_notification_show_async`、`_update_async`、`_schedule_async` は先に権限を読みます。状態が authorized、provisional、ephemeral のいずれでもなければ、`NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` で完了し、何も追加しません。確認の直後に変わった状態は捉えません。
- **フォアグラウンド。** `ntk_notification_request_permission_async`（状態が未決定の間）と `ntk_notification_open_settings_async` は、アプリがフォアグラウンドにある必要があります。バックグラウンドから呼ぶと受け付けられ、`NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` で完了します。これらは [フォアグラウンドからの権限と設定](#フォアグラウンドからの権限と設定) の `.foreground` 形式と同じように動きます。
- **`system_code`** と `ntk_last_system_code()` は、iOS では常に 0 です。
- **コールバックは例外を投げてはいけません**（C++ や C# の例外、Rust の panic がコールバックから抜けてはいけません）。また、メインスレッドを長くブロックしてはいけません。列挙型は値が増えることがあるため、`default` の分岐を書いてください。

#### delegate のインストールとイベントの受け取り

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* メインスレッドで呼ばれます。イベントは受け取った側のものです。今でも後でもよいので解放します。 */
    ntk_notification_event_kind kind = ntk_notification_interaction_kind(event);
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* category_id = ntk_notification_interaction_category_id(event, NULL);   /* カテゴリがなければ "" */
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* TEXT_INPUT 以外では NULL */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* JSON オブジェクト */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    switch (kind) {
    case NTK_NOTIFICATION_EVENT_KIND_BODY_TAP:
        break;   /* action_id はシステムの既定のアクション識別子 */
    case NTK_NOTIFICATION_EVENT_KIND_ACTION:
        break;   /* カテゴリのボタン: "open" か "delete" */
    case NTK_NOTIFICATION_EVENT_KIND_DISMISS:
        break;   /* 消去された（CUSTOM_DISMISS_ACTION を持つカテゴリ） */
    case NTK_NOTIFICATION_EVENT_KIND_TEXT_INPUT:
        break;   /* 返信: user_text（空の返信では ""） */
    default:
        break;
    }
    (void)user_data; (void)notification_id; (void)action_id; (void)category_id;
    (void)user_text; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* システムが、アプリ独自の通知設定を表示するよう求めた。 */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* 設定アプリからのリクエスト。 */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* 今のところない場合は NULL。アプリが初めてアクティブになるまでは、後で現れることがあります。 */
    if (error == NTK_NOTIFICATION_ERROR_NONE && response != NULL) {
        /* 同じ応答は、is_launch が設定された状態でインタラクションのリスナーにも届きます。 */
    }
    (void)user_data; (void)system_code;
    ntk_notification_interaction_free(response);   /* NULL では何もしません */
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 受け付けられた登録ごとに、最後のコールバックの後にちょうど 1 回呼ばれます。 */
    (void)user_data;
}

/* ホストの起動コードで、メインスレッドで呼びます: application:willFinishLaunchingWithOptions:、
   または戻る前の application:didFinishLaunchingWithOptions:。 */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* メインスレッドではない。何もインストールされていません。 */
}

/* リスナーも起動中に追加します。リスナーがない間に届いた最大 32 件のイベント（アプリを
   起動したタップを含む）は、次に追加されたリスナーに渡されます。 */
ntk_notification_listener* interactions = NULL;
error = ntk_notification_add_interaction_listener(&on_interaction, NULL, &release_user_data, &interactions);
ntk_notification_listener* settings_requests = NULL;
error = ntk_notification_add_settings_request_listener(&on_settings_request, NULL, &release_user_data,
                                                       &settings_requests);
if (error == NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) {
    /* ntk_notification_install が delegate をインストールしていない。 */
}

/* まだリスナーを登録できない場所では、代わりに起動時の応答を求めます。 */
error = ntk_notification_get_launch_response_async(&on_launch_response, NULL, &release_user_data);

/* 不要になった場合。メインスレッドからなら、以後イベントはコールバックに届きません。別の
   スレッドからなら、release_user_data まではイベントが来ることがあります。ハンドルはこれで無効です。 */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(settings_requests);
```

`action_id` は生の識別子です。カテゴリのアクションの識別子か、`BODY_TAP` と `DISMISS` ではシステムの `com.apple.UNNotificationDefaultActionIdentifier` と `com.apple.UNNotificationDismissActionIdentifier` です。userInfo の JSON は、日付を ISO 8601 の文字列、データを Base64、有限でない値を `null` として持ちます。ライブラリのキーは取り除かれます。

#### 権限と設定

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted は 1 か 0。拒否は NONE で 0 です。 */
    } else if (error == NTK_NOTIFICATION_ERROR_NOT_FOREGROUND) {
        /* まだ未決定で、アプリがフォアグラウンドになかった。何も表示されていません。 */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* リクエスト自体が失敗した。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_EPHEMERAL:
    case NTK_NOTIFICATION_STATUS_UNKNOWN:
    default:
        break;
    }
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_settings_opened(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* システムがページを開かなかった。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 は ALERT、SOUND、BADGE を求めます。すべてのオプションを最初のリクエストに入れてください。
   状態が決まると、システムには再び求めず、リクエストは現在の状態を報告します
   （authorized、provisional、ephemeral は 1）。 */
uint32_t options = NTK_NOTIFICATION_AUTH_ALERT | NTK_NOTIFICATION_AUTH_SOUND | NTK_NOTIFICATION_AUTH_BADGE
                 | NTK_NOTIFICATION_AUTH_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 拒否された（未知のビット）。on_permission は呼ばれず、release_user_data はすでに呼ばれています。 */
}

/* authorized と provisional では 1、それ以外（ephemeral を含む）では 0。 */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* 設定アプリにあるアプリのページ。フォアグラウンドが必要です。 */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* iOS では常に 0 */
```

設定リクエストのリスナーがリクエストを受け取るのは、アプリが `NTK_NOTIFICATION_AUTH_PROVIDES_APP_SETTINGS` を求めた場合だけです。状態がすでに決まっているアプリ（1.x から更新したアプリなど）は、この関数でこのオプションを加えることはできません。その場合は、アプリのネイティブコードが `UNUserNotificationCenter` の `requestAuthorization` を自分で呼びます。

#### 内容のビルダー・表示・スケジュール

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* 権限がない。何も追加されていません（update は何も削除していません）。 */
    } else if (error == NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED) {
        /* 添付ファイルを作れなかった、またはそのファイルが存在しない。 */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* システムがリクエストを追加しなかった。update の後では、以前のリクエストは消えています。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 内容: id（空ではないもの）とタイトルは必須です。 */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, NULL);               /* NULL: 既定値（なし） */
ntk_notification_content_set_category(content, "sample-category");
/* null もキー "com.jonghyunkim.nativetoolkit" も含まない JSON オブジェクト。 */
ntk_notification_content_set_user_info_json(content, "{\"source\":\"IosLibraryExample\",\"id\":\"sample-notification\"}");
ntk_notification_content_set_badge(content, -1);                    /* 0 以上。-1: 設定しない */
ntk_notification_content_set_sound(content, NTK_NOTIFICATION_SOUND_DEFAULT, NULL);  /* NAMED は名前を取ります */
ntk_notification_content_set_interruption_level(content, NTK_NOTIFICATION_INTERRUPTION_ACTIVE);
ntk_notification_content_set_thread(content, NULL);
ntk_notification_content_set_target_content(content, NULL);
ntk_notification_content_set_relevance_score(content, 0.5);         /* 0.0〜1.0 */
ntk_notification_content_set_filter_criteria(content, NULL);

/* 今すぐ: トリガーなし。リクエストの識別子は内容の id です。 */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* 5 秒後。0 より大きく、繰り返す場合は 60 以上。 */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.interval_seconds = 5.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);

/* 毎日 9:00。ビットが設定されたフィールドだけが読まれます。 */
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_HOUR | NTK_NOTIFICATION_CALENDAR_MINUTE;
trigger.hour = 9;
trigger.minute = 0;
trigger.repeats = 1;
/* schedule: 識別子は最初の引数で（内容の id は使われません）、トリガーは必須です。 */
error = ntk_notification_schedule_async("scheduled-notification", content, &trigger, &on_done, NULL,
                                        &release_user_data);

/* 領域に入ったとき。位置情報の権限と、Info.plist のその説明文が必要です。 */
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_LOCATION;
trigger.location_identifier = "tokyo-station";
trigger.latitude = 35.6812;
trigger.longitude = 139.7671;
trigger.radius = 100.0;
trigger.not_notify_on_entry = 0;   /* 0: 入ったときに通知 */
trigger.notify_on_exit = 0;
/* 別の識別子にします。同じ識別子のリクエストは、保留中のもの（上のカレンダーのもの）を置き換えます。 */
error = ntk_notification_schedule_async("scheduled-location", content, &trigger, &on_done, NULL,
                                        &release_user_data);
ntk_notification_content_free(content);

/* 保留中のリクエスト "sample-notification" を置き換えます（なければ追加します）。NULL のトリガーは今すぐ。 */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}

/* 添付ファイル: file:// の URL。通知が追加されるとシステムがファイルを移動するため、
   添付ファイルを持つビルダーは 1 回の操作にしか使えません。2 回目は
   ATTACHMENT_LOAD_FAILED で失敗します。 */
ntk_notification_content* with_image = NULL;
if (ntk_notification_content_create("sample-notification", "Immediate Notification with Attachment", &with_image)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_add_attachment(with_image, "app-icon", "file:///path/to/app-icon-attachment.png");
    error = ntk_notification_show_async(with_image, NULL, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(with_image);
}
```

Swift の API の検査は、入口での確認になります。予約済みのキー、JSON の `null`、範囲外の時間間隔、フィールドのないカレンダートリガー、不正な位置、`file://` ではない添付ファイルの URL は `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` を返します。存在しないファイルは `NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED` で完了します。

#### 削除と一覧

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* error が NONE でなければ list は NULL。リストは受け取った側のものです。解放します。 */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);        /* "" のことがある */
        const char* subtitle = ntk_notification_list_subtitle_at(list, i, NULL);  /* NULL: なし */
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: なし */
        const char* category = ntk_notification_list_category_at(list, i, NULL);  /* "" のことがある */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* スケジュール済みでは 0 */
        (void)identifier; (void)title; (void)subtitle; (void)body; (void)category; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* 削除には失敗の値がありません。削除の後にリクエストを追加するには、ここから追加します。 */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 保留中のリクエストと配信済みの通知。userInfo とトリガーは含みません。 */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* "" は何も削除せず、NONE で完了します。 */
error = ntk_notification_cancel_scheduled_async("scheduled-notification", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_async("sample-notification", &on_removed, NULL, &release_user_data);

/* これらは、ホストアプリ自身がスケジュールまたは配信したものも削除します。 */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_async(&on_removed, NULL, &release_user_data);
```

#### バッジとカテゴリ

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* システムがバッジ数を設定しなかった。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 でバッジを消去。負の数は INVALID_PARAMETER。 */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* サンプルのカテゴリ: Open（フォアグラウンド）、Delete（破壊的）、Reply（テキスト入力）と
   カスタムの消去アクション。配列のすべての要素は同じ struct_size を持ちます。 */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].identifier = "open";
actions[0].title = "Open";
actions[0].options = NTK_NOTIFICATION_ACTION_FOREGROUND;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].identifier = "delete";
actions[1].title = "Delete";
actions[1].sf_symbol_name = NULL;                 /* SF Symbol の名前、または NULL */
actions[1].options = NTK_NOTIFICATION_ACTION_DESTRUCTIVE;

ntk_notification_text_input_action reply;
memset(&reply, 0, sizeof reply);
reply.struct_size = (uint32_t)sizeof reply;
reply.identifier = "reply";
reply.title = "Reply";
reply.button_title = "Send";
reply.placeholder = "IosLibraryExample reply";

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.identifier = "sample-category";
category.options = NTK_NOTIFICATION_CATEGORY_CUSTOM_DISMISS_ACTION;
category.actions = actions;
category.action_count = 2;
category.text_input_actions = &reply;
category.text_input_action_count = 1;

/* 呼び出しの順に適用され、同じ識別子のカテゴリを置き換えます。コールバックは登録の後に
   来ます。そのカテゴリを使う通知は、そこから送ります。 */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* "" は何も削除せず、NONE で完了します。 */
error = ntk_notification_remove_category_async("sample-category", &on_done, NULL, &release_user_data);
```

`NTK_NOTIFICATION_CATEGORY_ALLOW_ANNOUNCEMENT` は受け付けられますが、Swift の API の `allowAnnouncement` と同じく効果はありません。

#### エラー値と Swift の API

`ntk_notification_error` です。値 0〜5 は、iOS の C ABI のすべての機能で同じ意味です。表にない番号は、iOS では宣言されていません。

| 値 | 名前 | 条件 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 成功。コールバックを取る関数では、受け付けられた |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 不正な引数: `NULL`、不正な UTF-8、空の識別子、範囲外の値、未知のビット、誤った `struct_size` か 0 以外の `reserved`、JSON の `null` か予約済みのキー、`file://` ではない添付ファイルの URL、不正なトリガー |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | `ntk_notification_install`（または `installDelegate()`）の前のリスナーか起動時の応答 |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | このバージョンが知らない部分に、構造体が 0 以外の値を持っている |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | その他の失敗（詳細はログにあります） |
| 5 | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` | すべての OS で宣言されている。iOS では返されない |
| 8 | `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` | アプリがフォアグラウンドにない間の、権限のリクエスト（未決定の間）か設定ページ |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 権限がない状態での `show`、`update`、`schedule` |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | システムが設定ページを開かなかった |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | メインスレッド以外での `ntk_notification_install`（その戻り値でのみ） |
| 17 | `NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED` | 添付ファイルを作れなかった、またはそのファイルが存在しない |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | システムがリクエストを追加しなかった |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | システムがバッジ数を設定しなかった |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | 権限のリクエスト自体が失敗した（拒否ではない） |

| Swift の API | C ABI |
|---|---|
| `IosNotificationManager.shared` | -（関数はマネージャーを必要としません） |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install` / - |
| `NotificationContent` | `ntk_notification_content_create` とそのセッター |
| `NotificationTrigger` | `ntk_notification_trigger` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async` |
| `cancel`、`cancelScheduled` / `cancelAll`、`cancelAllScheduled` | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered` | `ntk_notification_remove_async` / `_remove_all_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async`（userInfo なし） |
| `hasPermission` / `authorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .foreground)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings(presenter: .foreground)` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `responses` / `settingsRequests` | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `NotificationEventRegistration.remove()` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

C ABI にないもの: `foregroundPresentationOptions`、認可オプションの `.provisional`（と、`NTK_NOTIFICATION_AUTH_*` のビットにないそのほかの `UNAuthorizationOptions`）、年・月・日・時・分・秒以外の `DateComponents` のフィールド（`weekday` や `timeZone` など）を使うカレンダートリガー、権限のリクエストと設定ページの 1.x のコールバック形式、`.firstActiveScene` と `.viewController(_:)`、一覧で得た通知の userInfo、非推奨のレシーバーです。

---

## Windows

**パッケージ済み**（MSIX）アプリと**パッケージ無し**（通常の Win32）アプリの両方に対応したトースト通知です。Windows 11 以降が必要です。Windows ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは C++ API を使用しています。

| API | 名前 | ヘッダー | NuGet パッケージ |
|---|---|---|---|
| C++ API | `NativeToolkit::Notification` | `<NativeToolkit/Notification.h>` | `NativeToolkit` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `NativeToolkit.CApi` |

### NativeToolkit::Notification

- `Notification::Manager` はプロセスの通知サービスです。Windows はプロセスごとに 1 つの活性化ハンドラーしか登録しないため、`Manager` は同時に 1 つだけです。2 つ目の `Create` は `ErrorCode::NotSupported` で失敗します。
- すべての操作は同期で、呼び出したスレッドをブロックします。
- 戻り値は `Notification::Result<T>` です。`has_value()` で成否を判定し、失敗時の `error()` は `Notification::ErrorCode` と OS の生の値 `systemCode` を持ちます。
- `Manager::Create` は呼び出したスレッドを MTA（マルチスレッドアパートメント）にします。MTA になったスレッドでは、STA を必要とする `Clipboard::Session` を作れません。同じスレッドで両方を使う場合は、先にそのスレッドを STA で初期化してください。
- パッケージ無しのアプリでは、`SetBadge`、`RemoveById`、`GetAll` が `ErrorCode::NotSupported` になります。これらはプラットフォームがパッケージ済みアプリにのみ提供している機能です。

---

### セットアップ

#### Package.appxmanifest（パッケージ済みアプリ）

トーストの活性化を有効にするため、`<Application>` 要素の中に次の拡張を追加します。

```xml
<Extensions>
  <com:Extension Category="windows.comServer">
    <com:ComServer>
      <com:ExeServer Executable="YourApp.exe"
                     DisplayName="Native Toolkit Notification Activator"
                     Arguments="----AppNotificationActivated:">
        <com:Class Id="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"
                   DisplayName="Toast Activator"/>
      </com:ExeServer>
    </com:ComServer>
  </com:Extension>
  <desktop:Extension Category="windows.toastNotificationActivation">
    <desktop:ToastNotificationActivation
        ToastActivatorCLSID="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"/>
  </desktop:Extension>
</Extensions>
```

CLSID は、ご自身のマニフェストに登録したものに置き換えてください。サンプルアプリは `5F6A1B27-7C0B-4E1B-9070-6F1966502BAF` を使用しています。

#### Manager の作成 パッケージ済みアプリ

```cpp
#include <NativeToolkit/Notification.h>

#include <optional>

namespace Notification = NativeToolkit::Notification;

// このプロセスで唯一の Manager です。ムーブ専用なので、
// 作成した画面より長く生きる場所に置きます。
std::optional<Notification::Manager> g_manager;

void OnNotificationInvoked(Notification::ActivationArgs const& args)
{
    // OS が選んだスレッドで呼ばれます。UI を触る前に UI スレッドへ移してください。
    // 「活性化ハンドラー」を参照してください。
}

Notification::ManagerOptions options;
// 利用者が通知を操作したときに呼ばれます。空のままにすると活性化は捨てられます。
options.onInvoked = &OnNotificationInvoked;
// パッケージ済み（MSIX）アプリでは、表示名もアイコンも不要です。
options.isPackaged = true;

auto created = Notification::Manager::Create(options);
if (created.has_value())
{
    g_manager.emplace(std::move(created).value());
}
else
{
    // NotSupported: このプロセスにはすでに Manager があります。
    const Notification::ErrorCode code = created.error().code;
}
```

#### Manager の作成 パッケージ無しアプリ

パッケージ識別子を持たないアプリでは、先に Windows App SDK のランタイムを読み込み、通知を使う間そのトークンを保持し続けます。

```cpp
#include <NativeToolkit/Notification.h>

namespace Notification = NativeToolkit::Notification;

// 手順 1: Windows App SDK のランタイムを読み込みます。0x00010007 は 1.7 です。
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
if (!runtime.has_value())
{
    // HResultFailure: systemCode にブートストラッパーの HRESULT が入ります。
    return;
}
// 破棄するとランタイムが下りるため、値を保持し続けます。
Notification::Runtime held = std::move(runtime).value();

// 手順 2: 表示名とアイコン（どちらも必須）を指定して Manager を作ります。
Notification::ManagerOptions options;
options.onInvoked = &OnNotificationInvoked;
options.isPackaged = false;
options.displayName = L"MyApp";
options.iconUri = L"C:\\path\\to\\app-icon.png";

auto created = Notification::Manager::Create(options);
```

ここでの `displayName` は表示名にとどまらず、アプリの AppUserModelID（AUMID）になります。`Create` はこの名前でスタートメニューのショートカットを作り、活性化の CLSID をこの名前から導き、`HKCU\Software\Classes\AppUserModelId\<displayName>` を書き込みます。この中には、起動中のプロセスに活性化を届ける `CustomActivator` も含まれます。書き込みは上書きなので、アプリごとに別の名前にしてください。同じ `displayName` を使う 2 つのアプリは、互いの活性化を奪い合います。C ABI の `display_name` も同じです。

#### 終了

```cpp
// 登録を解除し、活性化を止めます。2 回呼んでも何も起きません。
g_manager->Close();
g_manager.reset();
```

---

### 初期化 / 設定

#### 通知設定の取得

```cpp
const auto setting = g_manager->GetSetting();
if (setting.has_value())
{
    switch (setting.value())
    {
    case Notification::NotificationSetting::Enabled:                break; // 0
    case Notification::NotificationSetting::DisabledForApplication: break; // 1
    case Notification::NotificationSetting::DisabledForUser:        break; // 2
    case Notification::NotificationSetting::DisabledByGroupPolicy:  break; // 3
    case Notification::NotificationSetting::DisabledByManifest:     break; // 4
    }
}
```

#### 通知設定を開く

Windows の通知設定の画面を開きます。`GetSetting` が `Enabled` 以外を返したときに、利用者に通知を有効化してもらうために使用します。

```cpp
const auto result = g_manager->OpenSettings();
```

---

### 通知の表示

トーストに載せられる内容はすべて `NotificationContent` にあります。サンプルはタイトル・本文・タグを入れ、そこから 1 つずつ足していきます。

```cpp
Notification::NotificationContent MakeContent(std::wstring title, std::wstring body, std::wstring tag)
{
    Notification::NotificationContent content;
    content.title = std::move(title);
    content.body = std::move(body);
    content.tag = std::move(tag);
    return content;
}
```

#### 基本

```cpp
const auto content = MakeContent(L"Hello", L"Basic toast", L"sample");
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowBasic.png" alt="Example_WindowsNotificationManager_ShowBasic" width="800" />
</p>

#### ボタン付き

ボタンは自身の引数を持ち、押されたときに活性化ハンドラーへ届きます。ボタンは最大 5 個です。

```cpp
Notification::Button MakeButton(std::wstring label, std::wstring action)
{
    Notification::Button button;
    button.label = std::move(label);
    // キーは任意です。ActivationArgs::values で戻ってきます。
    button.args = Notification::ArgumentPairs{ { L"action", std::move(action) } };
    return button;
}

auto content = MakeContent(L"Actionable", L"Toast with buttons", L"sample");
content.buttons = { MakeButton(L"Open", L"open"), MakeButton(L"Dismiss", L"dismiss") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithButtons.png" alt="Example_WindowsNotificationManager_ShowWithButtons" width="800" />
</p>

#### 画像付き

```cpp
auto content = MakeContent(L"With Image", L"Toast with hero image", L"sample");
// パッケージ済みアプリでは ms-appx:/// が使えます。file:/// や http(s):// も使えます。
content.heroImage = L"ms-appx:///Assets/StoreLogo.png";
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithImage.png" alt="Example_WindowsNotificationManager_ShowWithImage" width="800" />
</p>

#### 入力付き

利用者が入力・選択した値は、フィールドの id をキーとして活性化ハンドラーに届きます。

```cpp
auto content = MakeContent(L"Reply", L"Type a reply and pick an option", L"sample");

Notification::TextInput reply;
reply.id = L"reply";
reply.placeholder = L"Type a message";
content.textInputs = { reply };

Notification::ComboInput status;
status.id = L"opt";
status.title = L"Status";
// items との突き合わせは行いません。存在しない id を指定すると未選択になります。
status.defaultSelection = L"busy";
status.items = { { L"free", L"Free" }, { L"busy", L"Busy" } };
content.comboInputs = { status };

content.buttons = { MakeButton(L"Send", L"send") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithInput.png" alt="Example_WindowsNotificationManager_ShowWithInput" width="800" />
</p>

#### 進捗バー付き

進捗バーを表示します。あとから同じタグで `UpdateProgress` を呼ぶと更新できます。

```cpp
auto content = MakeContent(L"Downloading", L"In progress", L"progress-sample");

Notification::ProgressSpec progress;
progress.title = L"Toolkit.zip";
// 0.0 〜 1.0 です。ここでは範囲の検査はしません。
progress.value = 0.3;
progress.valueStr = L"30%";
progress.status = L"Downloading";
content.progress = progress;

const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithProgress.png" alt="Example_WindowsNotificationManager_ShowWithProgress" width="800" />
</p>

#### 有効期限付き

指定した時間が過ぎると、通知は通知センターから消えます。配信からの相対時間で、`Schedule` では無視されます。

```cpp
auto content = MakeContent(L"Expires", L"This toast expires in 10 seconds", L"sample");
content.expiration = std::chrono::seconds(10);
const auto result = g_manager->Show(content);
```

#### サウンド付き

```cpp
auto content = MakeContent(L"Reminder", L"Toast with reminder sound", L"sample");

Notification::AudioSpec audio;
// Event: 名前付きのシステム音。Mute: 無音。Uri: audio.uri の音。
audio.kind = Notification::AudioKind::Event;
audio.eventName = L"reminder";
content.audio = audio;

const auto result = g_manager->Show(content);
```

---

### スケジュール通知

`Schedule` は絶対時刻を `std::chrono::system_clock::time_point` で受け取ります。予約では `expiration` と `progress` は無視されます。

```cpp
#include <chrono>

const auto when = std::chrono::system_clock::now() + std::chrono::seconds(60);
const auto content = MakeContent(L"Scheduled", L"Fires in ~1 minute", L"scheduled");
const auto result = g_manager->Schedule(content, when);
```

> **注意:** 5 分以上過去の時刻を指定した通知は、配信時刻にアプリが起動していなかった場合、OS に破棄されることがあります。

#### スケジュールのキャンセル

```cpp
// 予約した通知のタグとグループを指定します。
const auto result = g_manager->CancelScheduled(L"scheduled", L"");
```

---

### 進捗の更新

進捗バーを表示している通知を更新します。`ErrorCode::ProgressNotFound` は、該当する通知が通知センターに無いか、シーケンス番号が古いことを意味します。

```cpp
Notification::ProgressUpdate update;
// Show に渡したタグ・グループと一致させます。
update.tag = L"progress-sample";
update.group = L"";
update.value = 0.6;
update.valueString = L"60%";
update.status = L"Downloading";
// 呼び出し側が増やします。逆戻りした更新は OS が捨てます。
update.sequenceNumber = seq++;

const auto result = g_manager->UpdateProgress(update);
if (!result.has_value() && result.error().code == Notification::ErrorCode::ProgressNotFound)
{
    // 更新対象がありません。先に進捗付きの通知を表示してください。
}
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_UpdateProgress.png" alt="Example_WindowsNotificationManager_UpdateProgress" width="800" />
</p>

---

### バッジ

タスクバーのアイコンにバッジを付けます。パッケージ済みアプリ専用で、パッケージ無しのアプリでは `ErrorCode::NotSupported` になります。

```cpp
g_manager->SetBadge(5);   // 数字のバッジ
g_manager->SetBadge(-1);  // グリフ: alert
g_manager->SetBadge(0);   // バッジを消す
```

**グリフの値:** `-1`=alert、`-2`=activity、`-3`=newMessage、`-4`=available、`-5`=busy、`-6`=away。-6 より小さい値は `ErrorCode::InvalidParameter` です。

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_Badge.png" alt="Example_WindowsNotificationManager_Badge" width="800" />
</p>

---

### 削除 / クエリ

#### 全通知の取得

通知センターにあるものを一覧します。パッケージ済みアプリ専用です。

```cpp
const auto result = g_manager->GetAll();
if (result.has_value())
{
    for (const Notification::NotificationRef& notification : result.value())
    {
        const uint32_t id = notification.id;
        const std::wstring& tag = notification.tag;
        const std::wstring& group = notification.group;
    }
}
```

#### ID 指定削除

`GetAll` が返した id を指定して 1 件だけ削除します。パッケージ済みアプリ専用です。

```cpp
const auto result = g_manager->RemoveById(notificationId);
```

#### タグ指定削除

```cpp
const auto result = g_manager->RemoveByTag(L"sample", L"");
```

#### 全削除

```cpp
const auto result = g_manager->RemoveAll();
```

---

### 活性化ハンドラー

ハンドラーは OS が活性化を配信したスレッドで動き、呼び出し側のスレッドへは移されません。`ActivationArgs::values` には、押されたボタンの引数と、すべてのテキスト欄・選択欄の内容が id をキーとしてまとめて入ります。`rawArguments` は手を加えていない引数の文字列です。

パッケージ無しのアプリがトーストのクリックで起動した場合（コールドスタート）も、その活性化はほかの活性化と同じ経路で 1 回だけ届きます。`Manager::Create` が戻る前に届くことがあり、呼び出したスレッドが STA のときは、`Create` の中でそのスレッドに届くことを確かめています。ハンドラーは、自分が属する Manager がすでに存在していると想定してはいけません。プロセスのコマンドラインには COM に起動されたこと（`-ToastActivated -Embedding`）しか載らず、トーストの内容は含まれません。

サンプルアプリでは、ハンドラーを作成時に 1 回だけ登録し、そのときに画面に出ているページへ転送しています。

```cpp
namespace
{
    std::function<void(winrt::hstring)> g_notificationHandler;

    void OnNotificationInvoked(Notification::ActivationArgs const& args)
    {
        if (g_notificationHandler)
        {
            g_notificationHandler(winrt::hstring{ args.rawArguments });
        }
    }
}

// OnNavigatedTo で登録し、UI スレッドへ移します。
auto weakText = winrt::make_weak(ResultTextBlock());
auto dq = DispatcherQueue();
g_notificationHandler = [weakText, dq](winrt::hstring args)
{
    dq.TryEnqueue([weakText, args]()
    {
        if (auto text = weakText.get())
            text.Text(L"\U0001F514 Notification invoked:\n" + args);
    });
};

// OnNavigatedFrom で解除します。
g_notificationHandler = nullptr;
```

---

### エラーコード

`Notification::ErrorCode`（`NativeToolkit::NotificationError`）です。同じ数値が C ABI の `NTK_NOTIFICATION_ERROR_*` になります。

| コード | 名前 | 説明 |
|---|---|---|
| 0 | `None` | 成功 |
| 1 | `NotInitialized` | `Create` の前、または `Close` の後に使用しました |
| 2 | `Disabled` | このアプリまたは利用者に対して通知が無効です |
| 3 | `InvalidPayload` | 予約済みで返りません。1.x の C ABI で JSON が解析できなかった場合の値です |
| 4 | `ProgressNotFound` | 更新対象の通知が無いか、シーケンス番号が古いです |
| 5 | `HResultFailure` | 登録、ショートカット、またはランタイムの読み込みに失敗しました |
| 6 | `BadgeFailed` | バッジの更新に失敗しました |
| 7 | `InvalidParameter` | 引数が不正です（-6 より小さいバッジ値など） |
| 8 | `NotSupported` | このアプリの種類では使用できません（パッケージ無しでの `SetBadge` / `RemoveById` / `GetAll`）、または 2 つ目の Manager です |

### C ABI

- C から、そして C の DLL を呼べる言語から同じ通知を使うための API です。
- 内容は構造体ではなくハンドルで組み立てます。セッターを 1 つずつ呼び、`ntk_notification_content_free` で解放します。
- 登録は `user_data` と `release` を伴います。`release` は登録ごとに必ず 1 回呼ばれます（登録した関数が失敗したときも呼ばれます）。バインディングが確保したものは、ここで解放します。
- ハンドルは `ntk_notification_manager_free`、`ntk_notification_runtime_free`、`ntk_notification_list_free` で解放します。
- すべての関数はどのスレッドからでも呼べます。活性化は OS が選んだスレッドで届き、そこで受け取るものはその呼び出しの間だけ有効です。

#### ランタイム・マネージャー・活性化

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_invoked(void* user_data, const ntk_notification_activation* activation)
{
    /* OS が選んだスレッドで呼ばれます。ここで読んだものは呼び出しの外では使えません。 */
    size_t size = 0;
    const char* raw = ntk_notification_activation_raw_arguments(activation, &size);
    (void)raw; (void)user_data;

    /* 押されたボタンの引数と利用者の入力が、id をキーとしてまとまっています。 */
    size_t count = ntk_notification_activation_value_count(activation);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_activation_key_at(activation, i, NULL);
        const char* value = ntk_notification_activation_value_at(activation, i, NULL);
        (void)key; (void)value;
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 登録した関数が失敗したときも含め、ちょうど 1 回呼ばれます。 */
    (void)user_data;
}

/* パッケージ識別子を持たないアプリは、先に Windows App SDK のランタイムを
   読み込み、通知を使う間ハンドルを保持します。0x00010007 は 1.7 です。
   パッケージ済みアプリでは不要です。 */
ntk_notification_runtime* runtime = NULL;
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

ntk_notification_manager_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_invoked = &on_invoked;
options.user_data = NULL;
options.release = &release_user_data;
options.is_unpackaged = 1;                 /* パッケージ済み（MSIX）アプリでは 0 */
options.display_name = "MyApp";            /* パッケージ無しのときは必須 */
options.icon_uri = "C:\\path\\to\\app-icon.png";

ntk_notification_manager* manager = NULL;
error = ntk_notification_manager_create(&options, &manager);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_runtime_free(runtime);
    return;
}

/* あとからハンドラーを差し替える場合。前の登録の release は、その登録で
   走っている活性化がすべて戻ってから呼ばれます。 */
error = ntk_notification_manager_set_invoked_handler(manager, &on_invoked, NULL, &release_user_data);

/* 終了時は close → マネージャーの解放 → ランタイムの解放の順です。 */
ntk_notification_manager_close(manager);
ntk_notification_manager_free(manager);
ntk_notification_runtime_free(runtime);
```

#### 内容の組み立て・表示・予約

OS が必須とするもの以外、セッターはすべて任意です。`add_button` と `add_combo` は追加したものの添字を返し、引数や項目のセッターはその添字を指定します。

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(&content) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* 文言と識別子です。すべて UTF-8 です。 */
ntk_notification_content_set_title(content, "Hello");
ntk_notification_content_set_body(content, "Basic toast");
ntk_notification_content_set_tag(content, "sample");
ntk_notification_content_set_group(content, "");
ntk_notification_content_set_attribution(content, "native-toolkit");
ntk_notification_content_set_scenario(content, NTK_NOTIFICATION_SCENARIO_DEFAULT);
ntk_notification_content_set_duration(content, NTK_NOTIFICATION_DURATION_SHORT);

/* 画像です。 */
ntk_notification_content_set_hero_image(content, "ms-appx:///Assets/StoreLogo.png");
ntk_notification_content_set_inline_image(content, NULL);   /* NULL で取り消し */
ntk_notification_content_set_app_logo(content, "ms-appx:///Assets/StoreLogo.png",
                                      NTK_NOTIFICATION_LOGO_CROP_CIRCLE);

/* 音です。名前付きのシステム音で、繰り返しはしません。 */
ntk_notification_content_set_audio(content, NTK_NOTIFICATION_AUDIO_KIND_EVENT,
                                   "reminder", NULL, 0);

/* ボタンです。with_arguments を 0 以外にすると、引数の一覧が用意されます。 */
size_t button = 0;
ntk_notification_content_add_button(content, "Open", NULL, 1, &button);
ntk_notification_content_add_button_argument(content, button, "action", "open");

/* テキスト欄と選択欄です。 */
ntk_notification_content_add_text_input(content, "reply", "Type a message", NULL);

size_t combo = 0;
ntk_notification_content_add_combo(content, "opt", "Status", "busy", &combo);
ntk_notification_content_add_combo_item(content, combo, "free", "Free");
ntk_notification_content_add_combo_item(content, combo, "busy", "Busy");

/* 進捗バーと時刻です。どちらも予約では無視されます。 */
ntk_notification_content_set_progress(content, "Toolkit.zip", 0.3, "30%", "Downloading");
ntk_notification_content_set_expiration(content, 10);            /* 配信からの秒数 */
ntk_notification_content_set_expires_on_reboot(content, 0);      /* パッケージ済みアプリのみ */
ntk_notification_content_set_timestamp(content, 1758585600000);  /* Unix ミリ秒 */

/* いま表示する場合。 */
ntk_notification_error error = ntk_notification_show(manager, content);

/* 絶対時刻を指定して予約する場合。時刻は Unix ミリ秒です。 */
error = ntk_notification_schedule(manager, content, 1758585660000);

ntk_notification_content_free(content);

/* 予約した通知は、タグとグループで取り消します。 */
error = ntk_notification_cancel_scheduled(manager, "scheduled", "");
```

#### 進捗・バッジ・OS の設定

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 進捗バーを表示している通知を更新します。 */
ntk_notification_progress_update update;
memset(&update, 0, sizeof(update));
update.struct_size = (uint32_t)sizeof(update);
update.tag = "progress-sample";      /* ntk_notification_show に渡したもの */
update.group = "";
update.value = 0.6;
update.value_string = "60%";
update.status = "Downloading";
update.sequence_number = 2;          /* 呼び出し側が増やします */

ntk_notification_error error = ntk_notification_update_progress(manager, &update);
if (error == NTK_NOTIFICATION_ERROR_PROGRESS_NOT_FOUND) {
    /* 更新対象が無いか、シーケンス番号が古いです。 */
}

/* タスクバーのアイコンのバッジです。パッケージ済みアプリ専用で、それ以外は
   NOT_SUPPORTED です。5 は数字、-1 は alert のグリフ、0 は消去です。 */
error = ntk_notification_set_badge(manager, 5);

/* OS の設定の状態と、それを変える画面です。 */
ntk_notification_setting setting = NTK_NOTIFICATION_SETTING_ENABLED;
error = ntk_notification_get_setting(manager, &setting);
if (setting != NTK_NOTIFICATION_SETTING_ENABLED) {
    error = ntk_notification_open_settings(manager);
}
```

#### 一覧と削除

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 通知センターにあるものです。パッケージ済みアプリ専用です。 */
ntk_notification_list* list = NULL;
ntk_notification_error error = ntk_notification_get_all(manager, &list);
if (error == NTK_NOTIFICATION_ERROR_NONE) {
    size_t count = ntk_notification_list_count(list);
    size_t i;
    for (i = 0; i < count; ++i) {
        uint32_t id = ntk_notification_list_id_at(list, i);
        const char* tag = ntk_notification_list_tag_at(list, i, NULL);
        const char* group = ntk_notification_list_group_at(list, i, NULL);
        (void)id; (void)tag; (void)group;
    }
    /* 上のポインターは、この呼び出しまで有効です。 */
    ntk_notification_list_free(list);
}

/* 削除は、get_all が返した id（パッケージ済みアプリ専用）、タグとグループ、
   またはこのアプリが出したものすべて、の 3 通りです。 */
error = ntk_notification_remove_by_id(manager, 1u);
error = ntk_notification_remove_by_tag(manager, "sample", "");
error = ntk_notification_remove_all(manager);
```

| C++ API | C ABI |
|---|---|
| `Runtime::Initialize` / デストラクター | `ntk_notification_runtime_initialize` / `ntk_notification_runtime_free` |
| `Manager::Create` | `ntk_notification_manager_create` |
| `Manager::SetInvokedHandler` | `ntk_notification_manager_set_invoked_handler` |
| `Manager::Close` | `ntk_notification_manager_close` / `ntk_notification_manager_free` |
| `NotificationContent` | `ntk_notification_content_create` と 22 個のセッター |
| `ActivationArgs` | `ntk_notification_activation_raw_arguments` / `_value_count` / `_key_at` / `_value_at` |
| `Manager::Show` | `ntk_notification_show` |
| `Manager::Schedule` | `ntk_notification_schedule`（時刻は Unix ミリ秒） |
| `Manager::CancelScheduled` | `ntk_notification_cancel_scheduled` |
| `Manager::UpdateProgress` | `ntk_notification_update_progress` |
| `Manager::SetBadge` | `ntk_notification_set_badge` |
| `Manager::GetAll` | `ntk_notification_get_all` と `ntk_notification_list_*` |
| `Manager::RemoveById` / `RemoveByTag` / `RemoveAll` | `ntk_notification_remove_by_id` / `_by_tag` / `_all` |
| `Manager::GetSetting` | `ntk_notification_get_setting` |
| `Manager::OpenSettings` | `ntk_notification_open_settings` |

---

## macOS

macOS 15.0 以降のローカル通知です。macOS ライブラリ 2.0.0 は、1 つの実装の上に 2 つの公開 API を用意しています。サンプルアプリは Swift の API を使います。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift の API | `MacNotificationManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`（`mac-native-toolkit-2.0.0.xcframework` と一緒に使います） |

- macOS 15.0 以降です。Swift の API は Xcode 26.3 以降でビルドしてください。
- C ABI は、この節の最後の [C ABI](#c-abi-3) で説明します。
- 1.x から移行する場合は、[1.x からの変更点](#1x-からの変更点-2) と [macOS ライブラリを 2.0.0 へ移行する](index.ja.md#macos-ライブラリを-200-へ移行する) を読んでください。

### MacNotificationManager

- `MacNotificationManager.shared` はプロセスに 1 つのマネージャーです。`Sendable` で、どのメソッドもどのスレッドから呼んでも構いません。ただし、`installDelegate()`、`events`、`launchResponse()` は `@MainActor` です。
- イベント（通知のクリック、アクションボタン、返信）と、アプリがアクティブな間の通知の表示は、システムの通知 delegate を通じて届きます。そのため、起動時に `installDelegate()` が必要です（[セットアップ](#セットアップ-3) を参照）。表示、スケジュール、一覧、削除、バッジ、カテゴリ、権限は、delegate がなくても動きます。
- すべての `completion` はメインキューで、ちょうど 1 回呼ばれ、呼び出しの中で呼ばれることはありません。completion の型は `@MainActor @Sendable` なので、SwiftUI のビューに書いたクロージャからビューの状態をそのまま使えます。
- completion を取る操作は 1.x の形式を保っており、`Result<_, NotificationDomainError>` を報告します。`openNotificationSettings` 以外のそれぞれには同じ名前の `async` 形式もあり、`NotificationDomainError` を投げます（型付きの throws）: `requestPermission(options:presenter:)`、`getAuthorizationStatus()`、`hasPermission()`、`show`、`update`、`schedule`、`getScheduled()`、`getDelivered()`、`registerCategory`、`removeCategory(identifier:)`、`setBadgeCount` です。
- ライブラリは、自身が追加するすべての通知の userInfo にキー `com.jonghyunkim.nativetoolkit` を加え、自身の通知をほかの通知と区別します。このキーを使うアプリの userInfo は拒否され（`invalidUserInfo`）、ライブラリが返すすべての userInfo からこのキーは取り除かれます。
- 通知の権限がないと、システムは `show`、`update`、`schedule` に成功を報告しますが、何も表示しません。先に `getAuthorizationStatus` か `hasPermission` を確認してください。サンプルアプリは、これらの呼び出しの前に毎回状態を確認し、権限がなければ権限を求めます。C ABI はこの確認を自身で行います（[C ABI](#c-abi-3) を参照）。
- アプリバンドルのないプロセス（コマンドラインツール）では、ライブラリは通知センターに触れません。`installDelegate()` は `.unavailable` を返し、completion を取る操作は `unavailableInProcess` で失敗し、completion のない削除は何もしません。
- `setup()`、`onActionReceived`、`onTextInputActionReceived`、`setActionReceivedHandler(_:)`、`setTextInputActionReceivedHandler(_:)`、`NotificationPermissionHelper`、ユースケースの型、`NotificationRepositoryImpl(center:)` は動作を変えずに残っていますが、非推奨です。このページでは、それぞれに代わる API を使います。

---

### 1.x からの変更点

| 1.x | 2.0.0 |
|---|---|
| `MacNotificationManager.shared.setup()` がマネージャーを `UNUserNotificationCenterDelegate` にし、アプリの delegate を置き換えていた | メインアクターで、`main` の中か `applicationWillFinishLaunching(_:)` までに `installDelegate()` を呼びます。内部の delegate が、それより前に設定されていた delegate を保持し、ライブラリのものではない通知をその delegate に転送します（[ほかの通知と以前の delegate](#ほかの通知と以前の-delegate-1) を参照）。`setup()` は非推奨で、これを呼びます（ほかのスレッドからは、後のメインキューのブロックで呼びます） |
| `setActionReceivedHandler(_:)` / `setTextInputActionReceivedHandler(_:)`（`onActionReceived` / `onTextInputActionReceived`） | `events` のハンドラー（[通知イベント](#通知イベント-1) を参照）。古いレシーバーも、ハンドラーに加えて呼ばれます。どちらか一方を使ってください |
| - | アプリ独自の通知設定を表示するようシステムが求めると、`NotificationEvent.openSettings` として届きます。ライブラリは何も開きません |
| どの userInfo もそのまま渡されていた | キー `com.jonghyunkim.nativetoolkit` は予約済みです（`invalidUserInfo`、1105） |
| `registerCategory(_:)` は、通知センターのカテゴリを、ライブラリが登録したものだけにしていた | ライブラリは通知センターのカテゴリを読み、指定されたものだけを変えて書き戻します。ホストアプリのカテゴリは残ります。変更は呼び出しの順に適用され、completion は変更を読み戻した後に来ます |
| `cancelScheduled`、`cancelAllScheduled`、`removeDelivered`、`removeAllDelivered` には completion がなかった | その形式は残ります。`completion` を取る 2 つ目の形式は、システムの削除の呼び出しが戻ったことを報告します |
| `NotificationDomainError` のケースがシステムの `Error` を持っていた | システムの失敗は `FailureDetail`（ドメインとコード）を持ちます。削除: `notificationNotFound`（1104）、`removeFailed`（1202）、`queryFailed`（1203）、`unknown`（1999）。追加: `delegateNotInstalled`（1006）、`unavailableInProcess`（1007）、`notForeground`（1008）、`invalidUserInfo`（1105）（[エラーケース](#エラーケース-1) を参照） |
| `requestPermission` は拒否を `permissionDenied` として報告していた | 変わりません。`requestPermission(options:presenter:completion:)` とその `async` 形式は、拒否を `false` として報告します（[権限リクエストの形式](#権限リクエストの形式) を参照） |
| 1.x がスケジュールまたは表示した通知 | これまでどおり一覧に出てキャンセルできます。それらの応答は `events` に届きます。ただし、`installDelegate()` の前に設定されていた delegate が `didReceive` を実装している場合は、その delegate に届きます |

macOS ライブラリの 2.0.0 でのそのほかの変更（`async` のコンテキストで `await` が必要になる呼び出しなど）は、[macOS ライブラリを 2.0.0 へ移行する](index.ja.md#macos-ライブラリを-200-へ移行する) にあります。

---

### セットアップ

`mac-native-toolkit-2.0.0.xcframework` をアプリのターゲットに追加し（Embed & Sign）、`import MacLibrary` します。Xcode 26.3 以降でビルドしてください。

#### delegate のインストール

`installDelegate()` は、ライブラリの `UNUserNotificationCenter` の delegate をインストールします。ライブラリは、アプリがアクティブな間に自身の通知を表示するためと、ユーザーの応答を受け取るために、この delegate を必要とします。

- **メインアクターで呼びます。** 同期的で、待つことはなく、`NSApp` を必要とせず、何度呼んでも構いません。初回は `.installed` を、何も変わらなかった場合は `.alreadyInstalled` を、ほかのオブジェクトがライブラリの delegate を置き換えていた場合は `.reinstalled` を、アプリバンドルのないプロセスでは `.unavailable` を返します。
- **起動が終わる前に呼びます。** `main` の中、SwiftUI の `App.init`、またはアプリケーション delegate の `applicationWillFinishLaunching(_:)` までに呼んでください（`@NSApplicationDelegateAdaptor` で指定したアプリケーション delegate でも構いません）。そうすると、アプリを起動した応答が起動時の応答として分類されます（[起動時の応答](#起動時の応答-1) を参照）。それより後、`applicationDidFinishLaunching(_:)` 以降にインストールしても応答は届きますが、どれも起動時の応答にはなりません。
- **インストールしないと、** イベントは届きません。`events.add(_:)` と `launchResponse()` は `NotificationDomainError.delegateNotInstalled` を投げます。
- **アプリがアクティブな間、** ライブラリは自身が扱う通知を `[.list, .banner, .sound, .badge]` で表示します。
- **それより前に設定されていた delegate**（アプリ自身のもの、またはほかのコンポーネントのもの）は以前の delegate になり、ライブラリのものではない通知を受け取ります（[ほかの通知と以前の delegate](#ほかの通知と以前の-delegate-1) を参照）。アプリ自身の delegate は、`installDelegate()` を呼ぶ前に設定してください。`UNUserNotificationCenter` が delegate を保持するのと同じく、ライブラリは以前の delegate を弱参照で保持します。アプリでその delegate への強参照を保持してください。
- **後から `UNUserNotificationCenter.current().delegate` を置き換えないでください。** ライブラリはそれに気づいて警告をログに出しますが、イベントと表示は止まります。`installDelegate()` をもう一度呼ぶと `.reinstalled` を返し、ライブラリを置き換えたオブジェクトの前に置きます。置き換えたオブジェクトは唯一の以前の delegate になります。
- `MacNotificationManager.isDelegateInstalled` は、このプロセスで delegate がインストールされたかどうかを、どのスレッドからでも示します。

サンプルアプリは、自身の delegate を設定した後、`App.init` でインストールしています。

```swift
import MacLibrary
import SwiftUI
import UserNotifications
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "MacLibraryExampleApp")

@main
struct MacLibraryExampleApp: App {
    init() {
        // 先にアプリ自身の delegate を設定します。ライブラリはそれを保持し、ライブラリが作成していない
        // 通知をそこへ転送します。
        UNUserNotificationCenter.current().delegate = SampleHostNotificationDelegate.shared
        // メインアクターで、アプリの起動が終わる前に呼びます。
        let installed = MacNotificationManager.shared.installDelegate()
        logger.debug("[init] installDelegate: \(String(describing: installed), privacy: .public)")
        // アプリを起動した応答が届くよう、イベントのハンドラーもここで追加します。
        addEventHandler()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
```

AppKit のアプリは、アプリケーション delegate から呼びます。

```swift
import AppKit
import MacLibrary

final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationWillFinishLaunching(_ notification: Notification) {
        _ = MacNotificationManager.shared.installDelegate()
    }
}
```

#### 起動時のリスナー登録

`events` は、本体のクリック、アクションボタン、テキスト入力の返信について `NotificationEvent.response` を、アプリ独自の通知設定を表示するようシステムが求めたときに `NotificationEvent.openSettings` を届けます。

```swift
extension MacLibraryExampleApp {
    func addEventHandler() {
        do {
            _ = try MacNotificationManager.shared.events.add { event in
                switch event {
                case .response(let response):
                    // response.notificationIdentifier、response.actionIdentifier、
                    // response.userText（返信、または nil）、response.userInfo、response.isLaunchResponse
                    if response.userText != nil {
                        // テキスト入力の返信: サンプルのカテゴリでは "reply"。
                    } else if response.actionIdentifier == UNNotificationDefaultActionIdentifier {
                        // 本体のクリック。
                    } else {
                        // アクションボタン: サンプルのカテゴリでは "open"。
                    }
                case .openSettings(let notificationIdentifier):
                    // アプリ独自の通知設定画面を表示します。リクエストが通知から来たものでない場合、
                    // notificationIdentifier は nil です。
                    logger.debug("[event] openSettings: \(notificationIdentifier ?? "-", privacy: .private)")
                @unknown default:
                    break
                }
            }
        } catch {
            // NotificationDomainError.delegateNotInstalled: installDelegate() が delegate をインストールしていません。
            logger.error("[init] events.add failed: \(String(describing: error), privacy: .public)")
        }
    }
}
```

`UNNotificationDefaultActionIdentifier` は `import UserNotifications` で使えます。

- ハンドラーの追加と削除はメインアクターで行います。ハンドラーはメインアクターで呼ばれます。呼ばれるのは、システムの delegate の呼び出しが戻った後、ライブラリがシステムの完了ハンドラーを呼ぶ前です。
- すべてのハンドラーがすべてのイベントを受け取ります。ハンドラーがない間、ライブラリは最大 32 件のイベントを保持し（古いものから捨てます。保持はプロセスが続く間だけで、ディスクには保存しません）、次のハンドラーへ `add(_:)` の中で、届いた順に渡します。そのため、起動時に追加したハンドラーは、アプリを起動したクリックを受け取ります。
- `response.userInfo` は、ライブラリのキーを除いた `[String: String]` です。文字列ではない値（ライブラリが作成していない通知にだけあり得ます）は含まれません。ライブラリは、返信と userInfo の値をログに出しません。

#### ほかの通知と以前の delegate

ライブラリは自身の通知（userInfo に自身のキーを持つもの）を自分で処理し、以前の delegate に見せることはありません。キーのない通知（アプリ自身のもの、ほかのコンポーネントのもの、ライブラリの 1.x が追加したもの）は、以前の delegate がその delegate メソッドを実装していればその delegate に渡ります。実装していなければ、ライブラリが自身の通知と同じように処理します。プッシュ通知がライブラリのものになることはありません。

| delegate メソッド | 以前の delegate が実装している | 以前の delegate がない、または実装していない |
|---|---|---|
| `willPresent` | 以前の delegate が表示方法を決める | `[.list, .banner, .sound, .badge]` で表示される |
| `didReceive` | 以前の delegate に渡る。ライブラリのイベントはない | `events` に `.response` として届く |
| `openSettingsFor` | 以前の delegate に渡る | `events` に `.openSettings` として届く |

サンプルアプリ自身の delegate は、自身の通知を `[.banner, .list]` で表示し、その応答を記録します。**ShowHostNotification** ボタンは、ライブラリを使わずに通知を送り、その delegate がそれを受け取ります。

```swift
let content = UNMutableNotificationContent()
content.title = "Host Notification"
content.subtitle = "MacLibraryExample"
content.body = "Posted without the library"
content.userInfo = ["source": "host"]
let request = UNNotificationRequest(identifier: "mac-sample-host", content: content, trigger: nil)
UNUserNotificationCenter.current().add(request) { error in
    // サンプルアプリの delegate が表示し、その応答を受け取ります。ライブラリのイベントは来ません。
}
```

---

### パーミッション

#### 通知権限をリクエストする

1.x の形式は、拒否を失敗として報告します。`permissionDenied`（1002）か、システムが拒否をエラー（`UNError.notificationsNotAllowed`）で報告した場合は `permissionRequestFailed`（1003）です。サンプルアプリと同じく、どちらも拒否として扱ってください。

```swift
MacNotificationManager.shared.requestPermission { result in
    switch result {
    case .success:
        logger.debug("[requestPermission] granted")
    case .failure(let error):
        if error.errorCode == 1002 || error.errorCode == 1003 {
            // 拒否された。ダイアログは再び表示されません。ユーザーがシステム設定で通知を有効にします。
        } else {
            logger.error("[requestPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_RequestPermission.png" alt="Example_MacNotificationManager_RequestPermission" width="400" />
</p>

- `options` の既定値は `[.alert, .sound, .badge]` です。
- システムは通知センターで確認します。アプリがバックグラウンドにある間も同じです。
- 拒否をエラーではなく `false` として受け取るには、`requestPermission(options:presenter:completion:)` かその `async` 形式を使います（[権限リクエストの形式](#権限リクエストの形式) を参照）。

#### 権限の確認

サンプルアプリは状態を読み、`authorized` と `provisional` を許可として扱います。

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        let has = status == .authorized || status == .provisional
        logger.debug("[hasPermission] \(has, privacy: .public)")
    case .failure(let error):
        logger.error("[hasPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

`hasPermission(completion:)` は、同じ答えを `Result<Bool, NotificationDomainError>` で返します。

#### 認証ステータスの取得

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        switch status {
        case .notDetermined, .denied, .authorized, .provisional, .unsupported:
            logger.debug("[authorizationStatus] \(String(describing: status), privacy: .public)")
        @unknown default:
            logger.debug("[authorizationStatus] unknown")
        }
    case .failure(let error):
        logger.error("[authorizationStatus] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

#### 通知設定を開く

システム設定の通知のページを開きます。

```swift
MacNotificationManager.shared.openNotificationSettings { result in
    if case .failure(let error) = result {
        // システムがページを開かなかった場合は .openSettingsFailed。
        logger.error("[openNotificationSettings] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

#### 通知権限のリセット（macOS 26.3）

一度拒否した権限を開発中にリセットする手順です。

1. **システム設定** → **通知** を開きます。
2. アプリ一覧で対象のアプリを**右クリック**します。
3. **「通知をリセット...」** を選択します。
4. 確認ダイアログで **「通知をリセット」** を押します。
5. 次のリクエストで、権限のダイアログが再び表示されます。

---

### 通知の表示

`NotificationContent` を作成して `show` を呼び出します。リクエストの識別子は `content.id` です。

| フィールド | 規則 |
|---|---|
| `id` | `A-Z`、`a-z`、`0-9`、`-`、`_` からなる 1〜128 文字 |
| `title` | 1〜128 文字 |
| `body` | 1024 文字まで（省略可） |
| `subtitle`、`categoryIdentifier` | 省略可 |
| `userInfo` | キー `com.jonghyunkim.nativetoolkit` を含まない `[String: String]`（省略可） |
| `badge` | 通知がアプリのアイコンに付けるバッジ。`nil` では変わらない |

サンプルアプリは、すべての内容を同じヘルパーで作ります。

```swift
NotificationContent(
    id: id,
    title: title,
    body: body,
    subtitle: "MacLibraryExample",
    categoryIdentifier: categoryId,
    userInfo: ["source": "MacLibraryExample", "id": id],
    badge: nil
)
```

`notificationId` は `"mac-sample-notification"`、`scheduledId` は `"mac-sample-scheduled"`、`categoryId` は `"mac-sample-category"` です。

#### 即時表示

`trigger` の既定値は `.immediate` です。

```swift
let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
MacNotificationManager.shared.show(content: content) { result in
    // システムがリクエストを追加すると .success(())。
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_ShowImmediate.png" alt="Example_MacNotificationManager_ShowImmediate" width="400" />
</p>

#### 時間間隔トリガー

```swift
let content = makeContent(id: notificationId, title: "10s Notification", body: "Will be shown after 10 seconds")
MacNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
    // 1 秒未満の時間間隔、または繰り返す場合の 60 秒未満では .failure(.invalidTrigger)。
}
```

`NotificationTrigger.isValid` は、0 より大きくない時間間隔（NaN を含みます）と、繰り返す場合の 60 秒未満の時間間隔で `false` です。`show`、`update`、`schedule` はそのようなトリガーを `invalidTrigger` として報告し、何も追加しません。`show` と `schedule` は 1 秒未満の時間間隔も拒否しますが、`update` は拒否しません。

#### カレンダートリガー

```swift
let content = makeContent(id: notificationId, title: "Calendar Notification", body: "Will be shown in one minute")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.show(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

サンプルアプリの `calendarComponents(afterMinutes:)` は、今から 1 分後の年、月、日、時、分を返し、`second` を 0 にします。要素のないカレンダートリガーは受け付けられますが、発火しません。

---

### 更新・キャンセル・削除

`update` は同じ識別子のリクエストを追加し、保留中のものと配信済みのものを置き換えます。リクエストの識別子は `content.id` です。`identifier` には同じ値を渡してください。

```swift
let content = makeContent(id: notificationId, title: "Updated Notification", body: "This content was updated")
MacNotificationManager.shared.update(
    identifier: notificationId,
    content: content,
    trigger: .immediate
) { result in
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_UpdateById.png" alt="Example_MacNotificationManager_UpdateById" width="400" />
</p>

削除は completion なしで、すぐに戻ります。

```swift
// 保留中のリクエスト 1 件と、保留中のすべてのリクエスト。
MacNotificationManager.shared.cancelScheduled(identifier: notificationId)
MacNotificationManager.shared.cancelAllScheduled()

// 配信済みの通知 1 件と、配信済みのすべての通知。
MacNotificationManager.shared.removeDelivered(identifier: notificationId)
MacNotificationManager.shared.removeAllDelivered()
```

- `cancelAllScheduled` と `removeAllDelivered` は、ホストアプリ自身がスケジュールまたは配信したものも削除します。
- どの削除にも `completion` を取る形式があり、システムの削除の呼び出しが戻った後に呼ばれます。これが示すのは呼び出しの順序で、システムが削除を適用したことではありません。削除の後にリクエストを追加するには、completion から追加してください。アプリバンドルがない場合は `unavailableInProcess` を報告します。

```swift
MacNotificationManager.shared.cancelScheduled(identifier: notificationId) { result in
    // 削除の呼び出しの後に .success(())。次のリクエストはここから追加します。
}
```

---

### スケジュール通知

`schedule` は `.timeInterval` か `.calendar` のトリガーを取ります。`.immediate` は `invalidTrigger` で失敗します。

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Notification", body: "Scheduled in 10 seconds")
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
}
```

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Calendar", body: "Scheduled by calendar")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

保留中のリクエストと同じ識別子のリクエストは、それを置き換えます。

#### スケジュールのキャンセル

```swift
MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
MacNotificationManager.shared.cancelAllScheduled()
```

---

### クエリ

```swift
MacNotificationManager.shared.getScheduled { result in
    switch result {
    case .success(let items):
        // ScheduledNotification: identifier、title、body、trigger
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getScheduled] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getScheduled] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}

MacNotificationManager.shared.getDelivered { result in
    switch result {
    case .success(let items):
        // ActiveNotification: identifier、title、body、date
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getDelivered] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getDelivered] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

---

### バッジ

```swift
MacNotificationManager.shared.setBadgeCount(1) { result in
    // システムが設定しなかった場合は .failure(.setBadgeFailed)。
}

// 0 でバッジを消去します。
MacNotificationManager.shared.setBadgeCount(0) { result in
}
```

サンプルアプリは、`show` の前と同じく、どちらの呼び出しの前にも権限を確認しています。

---

### カテゴリとアクション

#### カテゴリの登録

カテゴリは通知にアクションボタンを与えます。`isForeground: true` はアプリを前面に出します。`isTextInput: true` は `textInputPlaceholder` を添えて返信を求めます。

```swift
let category = NotificationCategory(
    id: categoryId,
    actions: [
        NotificationAction(id: "open", title: "Open", isForeground: true),
        NotificationAction(id: "reply", title: "Reply", isTextInput: true, textInputPlaceholder: "MacLibraryExample reply")
    ]
)
MacNotificationManager.shared.registerCategory(category) { result in
    switch result {
    case .success:
        // 登録されました。通知を送り、バナーにポインタを重ねてオプション（▼）をクリックすると Open / Reply が表示されます。
        break
    case .failure(let error):
        // .invalidCategory: id が 1〜64 文字でない、またはカテゴリを読み戻したときに変更が見えなかった
        // （error.isCategoryNotReadBack。変更はそれでも反映されている可能性があります）。
        logger.error("[registerCategory] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

通知には、その `categoryIdentifier` が指すカテゴリのアクションが表示されます。サンプルアプリの内容は、すべて `"mac-sample-category"` を使います。

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_RegisterCategory.png" alt="Example_MacNotificationManager_RegisterCategory" width="400" />
</p>

- 同じ識別子のカテゴリは置き換えられます。ほかのカテゴリは、ホストアプリのものも含めて残ります。
- 変更は呼び出しの順に適用されます。completion はカテゴリを読み戻した後に来ます。そのカテゴリを使う通知は、そこから送ってください。

#### カテゴリの削除

```swift
MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
    // 空の識別子では .failure(.invalidCategory)。
}
```

---

### 通知イベント

#### ハンドラーの追加と削除

`MacNotificationManager.shared.events` は `NotificationEventHub` です（[起動時のリスナー登録](#起動時のリスナー登録-1) を参照）。`add(_:)` は `NotificationEventRegistration` を返します。ハンドラーが不要になったら、それを `remove(_:)` に渡してください。

```swift
@MainActor
final class NotificationEventObserver {
    private var registration: NotificationEventRegistration?

    func start() throws(NotificationDomainError) {
        registration = try MacNotificationManager.shared.events.add { event in
            // メインアクターで呼ばれます。
        }
    }

    func stop() {
        if let registration {
            // すぐに効きます。ハンドラーはこれ以降イベントを受け取りません。配信中のものも受け取りません。
            MacNotificationManager.shared.events.remove(registration)
        }
        registration = nil
    }
}
```

- 同じ登録に対する 2 回目の `remove(_:)` は何もしません。
- 保持されていたイベントを渡されている間に自身を削除したハンドラーは、残りを、残っているうちで最も古いハンドラーに渡します。ハンドラーが残っていなければ、残りは再び保持されます。
- 非推奨のレシーバー（`onActionReceived`、`onTextInputActionReceived`）はハンドラーではありません。保持されたイベントを受け取ることも、ライブラリがイベントを保持するのを止めることもありません。両方を使うと、イベントは 2 回届きます。

#### 起動時の応答

`launchResponse()` は、アプリを起動した応答を返します。なければ `nil` です。

```swift
do throws(NotificationDomainError) {
    if let response = try MacNotificationManager.shared.launchResponse() {
        // 同じ応答は、isLaunchResponse が true の状態で events にも届きます。
        logger.debug("[launchResponse] actionId: \(response.actionIdentifier, privacy: .public)")
    }
} catch {
    // installDelegate() の前は .delegateNotInstalled。
}
```

- 起動時の応答は、プロセスの最初の応答です。ただし、その応答がアプリが初めてアクティブになる前に届き、（以前の delegate ではなく）ライブラリが処理した場合に限ります。
- 分類されるのは、`installDelegate()` を `main` の中か `applicationWillFinishLaunching(_:)` までに呼んだ場合だけです。それ以外では `launchResponse()` は常に `nil` です。起動の直後でも、応答が届く前は `nil` のことがあります。`events` のハンドラーと `isLaunchResponse` に頼ってください。

---

### エラーと async 形式

#### async 形式

`async` 形式が投げるのは `NotificationDomainError` だけです（型付きの throws）。そのため、`catch` でケースを `switch` できます。

```swift
Task {
    do throws(NotificationDomainError) {
        let content = makeContent(id: notificationId, title: "Immediate Notification", body: "Displayed now")
        try await MacNotificationManager.shared.show(content: content, trigger: .immediate)
        let scheduled = try await MacNotificationManager.shared.getScheduled()
        logger.debug("[getScheduled] count=\(scheduled.count)")
    } catch {
        switch error {
        case .invalidContent, .invalidTrigger, .invalidUserInfo:
            // 内容かトリガーの誤り。何も追加されていません。
            break
        case .addFailed(let detail):
            // システムがリクエストを追加しなかった（detail.domain、detail.code）。
            logger.error("[show] addFailed: \(detail.domain, privacy: .public) \(detail.code)")
        case .unavailableInProcess:
            // アプリバンドルのないプロセス。
            break
        default:
            logger.error("[show] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

`openNotificationSettings` には `async` 形式がありません。completion のない削除にもありません。

#### 権限リクエストの形式

| 形式 | 拒否 | フォアグラウンド |
|---|---|---|
| `requestPermission(options:completion:)`（1.x） | `.failure(.permissionDenied)`。システムが拒否をエラーとして報告した場合は `.failure(.permissionRequestFailed)` | 確認しない |
| `requestPermission(options:presenter:completion:)` とその `async` 形式 | `.success(false)` / `false` | `presenter: .foreground` の場合だけ確認する。アプリがアクティブでない間は `notForeground` で失敗する |

```swift
Task {
    do throws(NotificationDomainError) {
        let granted = try await MacNotificationManager.shared.requestPermission(options: [.alert, .sound, .badge], presenter: .applicationModal)
        logger.debug("[requestPermission] granted: \(granted, privacy: .public)")
    } catch {
        // リクエスト自体が失敗した場合（拒否ではない）は .permissionRequestFailed(underlying:)。
    }
}
```

- 後から加えたオプションも求められるよう、ユーザーがすでに決めている場合も、リクエストは常にシステムに渡されます。結果はシステムの答えです。
- システムが `.openSettings` イベントを送るのは、`.providesAppNotificationSettings` を求めたアプリにだけです。

#### エラーケース

`NotificationDomainError` です（`errorCode` は下の番号、`errorMessage` は固定の英語の文です）。

| コード | ケース | 条件 |
|---|---|---|
| 1001 | `unsupportedOS(minimum:)` | OS が macOS 15.0 より古い |
| 1002 | `permissionDenied` | 1.x の `requestPermission` が、エラーなしで来た拒否を報告する |
| 1003 | `permissionRequestFailed(underlying:)` | 権限のリクエストがシステムのエラーで失敗した。システムは拒否もこの形で報告する（`UNError.notificationsNotAllowed`）。1.x の `requestPermission` はそれを 1003 として渡す |
| 1006 | `delegateNotInstalled` | `installDelegate()` の前の `events.add(_:)` か `launchResponse()` |
| 1007 | `unavailableInProcess` | アプリバンドルのないプロセス。通知センターには触れていない |
| 1008 | `notForeground` | アプリがアクティブでない間の `presenter: .foreground` |
| 1101 | `invalidContent(reason:)` | [通知の表示](#通知の表示-2) の規則に合わない `id`、`title`、`body` |
| 1102 | `invalidTrigger(reason:)` | 0 より大きくない時間間隔、繰り返す場合の 60 未満。`show` と `schedule` では 1 秒未満。`schedule` での `.immediate` |
| 1103 | `invalidCategory(reason:)` | 1〜64 文字でないカテゴリの id、`removeCategory` での空の識別子、またはカテゴリを読み戻したときに見えなかった変更（`isCategoryNotReadBack`） |
| 1105 | `invalidUserInfo` | userInfo がキー `com.jonghyunkim.nativetoolkit` を使っている |
| 1201 | `addFailed(underlying:)` | システムがリクエストを追加しなかった（`show`、`update`、`schedule`） |
| 1204 | `setBadgeFailed(underlying:)` | システムがバッジ数を設定しなかった |
| 1205 | `openSettingsFailed(underlying:)` | システムが設定ページを開かなかった |

`FailureDetail` は、システムが報告した `NSError` のドメインとコードを持ちます。ケースは後のバージョンで加わることがあります。ライブラリは library evolution を有効にしてビルドしているため、その列挙型に対する `switch` は、すべてのケースを挙げていても `@unknown default` の分岐が必要です。

---

### C ABI

- C から、そして C のライブラリを呼べる言語（C#、Rust、Dart、Go など）から同じ通知を使うための API です。関数は `mac-native-toolkit-capi-2.0.0.xcframework` の `MacLibraryCApi.framework` にあり、Swift の API を呼び出します。同じバージョンの `mac-native-toolkit-capi-2.0.0.xcframework` と `mac-native-toolkit-2.0.0.xcframework` の両方をアプリのターゲットに追加してください（Embed & Sign）。ヘッダーは `<NativeToolkitC/Common.h>` と `<NativeToolkitC/Notification.h>` です（フレームワークからは `<MacLibraryCApi/NativeToolkitC/Notification.h>`。`dist/1.15.0/mac/include/NativeToolkitC/` にもあります）。要件と XCFramework を追加する手順はマニュアルトップの [対応プラットフォーム: macOS](index.ja.md#対応プラットフォーム-macos-arm64-x86_64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.ja.md#c-abi-2) にあります。
- **delegate。** イベントとアプリがアクティブな間の表示には `ntk_notification_install` が必要です。[delegate のインストール](#delegate-のインストール-1) の `installDelegate()` と同じく、ホストのネイティブコードが、起動が終わる前にメインスレッドで、`main` の中か `applicationWillFinishLaunching:` までに呼びます。`NSApp` は必要ありません。メインスレッドで呼ぶ必要があるのはこの関数だけで、この関数は最初にスレッドを確認します。ほかのスレッドでは、アプリバンドルのないプロセスでも、すぐに `NTK_NOTIFICATION_ERROR_WRONG_THREAD` を返し、何もしません。アプリバンドルのないプロセスのメインスレッドでは `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` を返します。C ABI と Swift の API は同じ delegate をインストールするため、どちらを呼んでも、両方を呼んでも構いません。インストールされるまでは、2 つの `_add_*_listener` 関数と `ntk_notification_get_launch_response_async` は `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` を返します。ほかの関数は動きます。以前の delegate の規則は [ほかの通知と以前の delegate](#ほかの通知と以前の-delegate-1) と同じです。
- **スレッド。** ほかのすべての関数はどのスレッドからでも呼べ、メインスレッドを待つものはありません。完了、イベント、受け付けられた呼び出しの `release` はメインスレッドで呼ばれ、呼び出しをメインスレッドから行った場合、その呼び出しの中で呼ばれることはありません。別のスレッドから呼んだ場合は、完了が関数の戻る前に来ることがあるため、完了は `user_data` で対応付けてください。
- **`release`。** 完了のコールバックを取る関数が `NTK_NOTIFICATION_ERROR_NONE` を返したら、受け付けられたことを意味します。その場合、コールバックはプロセスが続く間にちょうど 1 回来て、その後に `release`（`NULL` でなければ）が来ます。リスナー（`ntk_notification_add_interaction_listener`、`ntk_notification_add_settings_request_listener`）は、削除されるまで 0 個以上のイベントを受け取り、その `release` は削除の後に来ます。それ以外の値は拒否を意味します。コールバックは呼ばれず、`release` は関数が戻る前に呼び出し元のスレッドですでに呼ばれています。`NULL` のコールバックは拒否されます。リスナーを別のスレッドから削除した後も、その `release` まではイベントが来ることがあります。`user_data` はそこで解放してください。
- **アプリバンドルがない場合。** 通知センターに届き得るすべての関数（読み取りの関数、`_free` 関数、内容のセッター、`ntk_notification_listener_remove` 以外のすべて）は、アプリバンドルのないプロセスでは、ほかのどの確認よりも先に `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` を返します。`ntk_notification_install` は、その前にスレッドを確認します。
- **内容のビルダー**（`ntk_notification_content`）は、セッターが受け取ったものをコピーします。スレッドセーフではありません。操作は内容をコピーするため、呼び出しが戻った後に内容を解放したり変更したりして構いません。`_free(NULL)` は何もしません。
- **macOS の制限。** `ntk_notification_content_create` は、空の id やタイトルを `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` で拒否します。`A-Z`、`a-z`、`0-9`、`-`、`_` からなる 1〜128 文字でない id、128 文字を超えるタイトル、1024 文字を超える本文は、ビルダーには受け付けられますが、`show` と `schedule` を `INVALID_PARAMETER` で完了させます（権限がない場合は `PERMISSION_DENIED` が先に来ます）。`ntk_notification_update_async` は内容の id を使いません。引数の `identifier` が通知の識別子です（`NULL` か `""` は呼び出しから `INVALID_PARAMETER` が返ります）。上の規則に合わない `identifier`、または制限を超えるタイトルや本文は、`INVALID_PARAMETER` で完了させます。カテゴリの id は 1〜64 文字です。iOS には、空の id を除いて、これらの制限はありません。
- **構造体。** 0 で埋めて `struct_size` に構造体の `sizeof` を設定したものが既定値で、`reserved` フィールドは 0 でなければなりません。0 で埋めた `ntk_notification_trigger` は 0 秒の `TIME_INTERVAL` トリガーで、これは拒否されます。`kind` と、使う種類のフィールドを設定してください。`NULL` のトリガーは `IMMEDIATE` です。範囲外の値、未知のビット、必要な場所での空の識別子、誤った `struct_size` は `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` を返します。このバージョンが知っている構造体より後ろにある 0 以外のバイトは `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` を返します。`ntk_notification_trigger` と `ntk_notification_action` のフラグは `uint8_t` です。
- **文字列** は NUL 終端の UTF-8 で、厳密に確認されます。不正な UTF-8 は `INVALID_PARAMETER` です。返されるテキストは、ハンドルが解放されるまで有効です。`out_size` は `NULL` でも構いません。
- **U+0000 を含む識別子。** 識別子に U+0000 を含む通知は、ライブラリの外のコードだけが作れるもので、テストしておらず、対応していません。そのような通知について C ABI が渡す識別子では、その通知を削除したり置き換えたりできないことがあります。
- **権限の確認。** Swift の API と異なり、`ntk_notification_show_async`、`_update_async`、`_schedule_async` は先に権限を読みます。状態が authorized でも provisional でもなければ、`NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` で完了し、何も追加しません（`update` は何も置き換えません）。確認の直後に変わった状態は捉えません。
- **権限のリクエスト** にフォアグラウンドは必要ありません。システムは通知センターで確認します。拒否は `NTK_NOTIFICATION_ERROR_NONE` と値 0 で完了します。
- **`system_code`** と `ntk_last_system_code()` は、macOS では常に 0 です。
- **コールバックは例外を投げてはいけません**（C++ や C# の例外、Rust の panic がコールバックから抜けてはいけません）。また、メインスレッドを長くブロックしてはいけません。列挙型は値が増えることがあるため、`default` の分岐を書いてください。

#### delegate のインストールとイベントの受け取り

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* メインスレッドで呼ばれます。イベントは受け取った側のものです。今でも後でもよいので解放します。 */
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* テキスト入力アクション以外では NULL */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* 文字列の JSON オブジェクト */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    if (user_text != NULL) {
        /* 返信（空の返信では ""）: サンプルのカテゴリでは "reply"。 */
    } else if (action_id != NULL && strcmp(action_id, "com.apple.UNNotificationDefaultActionIdentifier") == 0) {
        /* 本体のクリック。 */
    } else {
        /* アクションボタン: サンプルのカテゴリでは "open"。 */
    }
    (void)user_data; (void)notification_id; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* システムが、アプリ独自の通知設定を表示するよう求めた。 */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* リクエストは通知から来たものではない。 */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* アプリを起動した応答がない場合、またはまだ届いていない場合は NULL。 */
    if (error == NTK_NOTIFICATION_ERROR_NONE && response != NULL) {
        /* 同じ応答は、is_launch が設定された状態でインタラクションのリスナーにも届きます。 */
    }
    (void)user_data; (void)system_code;
    ntk_notification_interaction_free(response);   /* NULL では何もしません */
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 受け付けられた登録ごとに、最後のコールバックの後にちょうど 1 回呼ばれます。 */
    (void)user_data;
}

/* ホストの起動コードで、メインスレッドで呼びます: NSApplicationMain の前の main の中、または
   applicationWillFinishLaunching: の中。 */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* メインスレッドではない。何もインストールされていません。 */
}
if (error == NTK_NOTIFICATION_ERROR_NOT_SUPPORTED) {
    return;   /* アプリバンドルがない（コマンドラインツール）。通知は使えません。 */
}

/* リスナーも起動中に追加します。最初の C のリスナーが追加されるまで、ライブラリは両方の種類の
   イベントを合わせて最後の 32 件まで保持し（Swift の events のハンドラーがすでに受け取っている
   場合は保持しません）、その中にはアプリを起動したクリックも含まれます。それらは最初の追加の
   時点で渡されます。それ以降は、その種類のリスナーが 1 つもない間に来たその種類のイベントを、
   種類ごとに最後の 32 件まで保持し、その種類の次のリスナーに渡します。 */
ntk_notification_listener* interactions = NULL;
error = ntk_notification_add_interaction_listener(&on_interaction, NULL, &release_user_data, &interactions);
ntk_notification_listener* settings_requests = NULL;
error = ntk_notification_add_settings_request_listener(&on_settings_request, NULL, &release_user_data,
                                                       &settings_requests);
if (error == NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) {
    /* ntk_notification_install が delegate をインストールしていない。 */
}

/* まだリスナーを登録できない場所では、代わりに起動時の応答を求めます。 */
error = ntk_notification_get_launch_response_async(&on_launch_response, NULL, &release_user_data);

/* 不要になった場合。メインスレッドからなら、以後イベントはコールバックに届きません。別の
   スレッドからなら、release_user_data まではイベントが来ることがあります。ハンドルはこれで無効です。 */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(settings_requests);
```

`action_id` は生の識別子です。カテゴリのアクションの識別子か、本体のクリックではシステムの `com.apple.UNNotificationDefaultActionIdentifier` です。userInfo の JSON は文字列の値だけを持ち、ライブラリのキーは含みません。

#### 権限と設定

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted は 1 か 0。拒否は NONE で 0 です。 */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* リクエスト自体が失敗した。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    /* 失敗した完了の status は NOT_DETERMINED です。 */
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_UNSUPPORTED:
    default:
        break;
    }
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_settings_opened(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* システムがページを開かなかった。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 は ALERT、SOUND、BADGE を求めます。リクエストは常にシステムに渡されるため、後から加えた
   オプションも求められます。 */
ntk_notification_permission_options options = NTK_NOTIFICATION_PERMISSION_ALERT | NTK_NOTIFICATION_PERMISSION_SOUND
                                            | NTK_NOTIFICATION_PERMISSION_BADGE
                                            | NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 拒否された（未知のビット）。on_permission は呼ばれず、release_user_data はすでに呼ばれています。 */
}

/* authorized と provisional では 1、それ以外では 0。 */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* システム設定の通知のページ。 */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* macOS では常に 0 */
```

設定リクエストのリスナーがリクエストを受け取るのは、アプリが `NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS` を求めた場合だけです。

#### 内容のビルダー・表示・スケジュール

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* 権限がない。何も追加されていません（update は何も置き換えていません）。 */
    } else if (error == NTK_NOTIFICATION_ERROR_INVALID_PARAMETER) {
        /* id、タイトル、本文のいずれかが macOS の制限を超えている。何も追加されていません。 */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* システムがリクエストを追加しなかった。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 内容: id とタイトルは必須で、空にはできません。 */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, "MacLibraryExample");    /* NULL で取り除きます */
ntk_notification_content_set_category(content, "mac-sample-category");  /* NULL か "" で取り除きます */
/* 文字列の値。同じキーはその項目を置き換えます。"com.jonghyunkim.nativetoolkit" は拒否されます。 */
ntk_notification_content_add_user_info(content, "source", "MacLibraryExample");
ntk_notification_content_add_user_info(content, "id", "mac-sample-notification");
ntk_notification_content_set_badge(content, -1);                        /* 0 以上。-1: 設定しない */

/* 今すぐ: NULL のトリガーは IMMEDIATE です。リクエストの識別子は内容の id です。 */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* 10 秒後。1 以上で、繰り返す場合は 60 以上。 */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.seconds = 10.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);
ntk_notification_content_free(content);

/* 毎週月曜日の 9:00。ビットが設定されたフィールドだけが読まれます。weekday の 1 は日曜日です。 */
ntk_notification_content* scheduled = NULL;
if (ntk_notification_content_create("mac-sample-scheduled", "Scheduled Calendar", &scheduled)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(scheduled, "Scheduled by calendar");
    memset(&trigger, 0, sizeof trigger);
    trigger.struct_size = (uint32_t)sizeof trigger;
    trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
    trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_WEEKDAY | NTK_NOTIFICATION_CALENDAR_HOUR
                            | NTK_NOTIFICATION_CALENDAR_MINUTE;
    trigger.weekday = 2;
    trigger.hour = 9;
    trigger.minute = 0;
    trigger.repeats = 1;
    /* schedule は TIME_INTERVAL か CALENDAR を取ります。IMMEDIATE と NULL は INVALID_PARAMETER です。 */
    error = ntk_notification_schedule_async(scheduled, &trigger, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(scheduled);
}

/* "mac-sample-notification" を置き換えます（なければ追加します）。NULL のトリガーは今すぐ。識別子は
   最初の引数で、内容の id は使われません。 */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("mac-sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}
```

範囲外のトリガー（有限でない、または 0 より大きくない秒数、繰り返さない場合の 1 未満、繰り返す場合の 60 未満、フィールドのないカレンダートリガー、範囲外のフィールド。範囲は month 1〜12、day 1〜31、hour 0〜23、minute と second 0〜59、weekday 1〜7）は、何かが追加される前に、呼び出しから `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` を返します。

#### 削除と一覧

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* error が NONE でなければ list は NULL。リストは受け取った側のものです。解放します。 */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: なし */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* スケジュール済みでは 0 */
        (void)identifier; (void)title; (void)body; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* システムの削除の呼び出しが戻った後。削除の後にリクエストを追加するには、ここから追加します。 */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 保留中のリクエストと配信済みの通知。userInfo とトリガーは含みません。 */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* "" は何も削除せず、NONE で完了します。NULL は INVALID_PARAMETER です。 */
error = ntk_notification_cancel_scheduled_async("mac-sample-scheduled", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_delivered_async("mac-sample-notification", &on_removed, NULL, &release_user_data);

/* これらは、ホストアプリ自身がスケジュールまたは配信したものも削除します。 */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_delivered_async(&on_removed, NULL, &release_user_data);
```

`ntk_notification_list_date_millis_at` は 1970 年からのミリ秒（1970 年より前は負の値）で、スケジュール済みの通知と範囲外のインデックスでは 0 です。

#### バッジとカテゴリ

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* システムがバッジ数を設定しなかった。 */
    } else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
        /* カテゴリを読み戻したときに変更が見えなかった。変更はそれでも反映されている可能性があります。 */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0 でバッジを消去。負の数は INVALID_PARAMETER。 */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* サンプルのカテゴリ: Open（アプリを前面に出します）と Reply（テキスト入力）。配列のすべての
   要素は同じ struct_size を持ちます。 */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].id = "open";
actions[0].title = "Open";
actions[0].is_foreground = 1;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].id = "reply";
actions[1].title = "Reply";
actions[1].is_text_input = 1;
actions[1].text_input_placeholder = "MacLibraryExample reply";   /* is_text_input のときだけ */

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.id = "mac-sample-category";   /* 1〜64 文字 */
category.actions = actions;
category.action_count = 2;

/* 呼び出しの順に適用され、同じ id のカテゴリを置き換えます。ほかのカテゴリは残ります。
   コールバックはカテゴリを読み戻した後に来ます。そのカテゴリを使う通知は、そこから送ります。 */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* "" は何も削除せず、NONE で完了します。64 文字を超えると INVALID_PARAMETER です。 */
error = ntk_notification_remove_category_async("mac-sample-category", &on_done, NULL, &release_user_data);
```

#### エラー値と Swift の API

`ntk_notification_error` です。値 0〜5 は、macOS の C ABI のすべての機能で同じ意味です。0〜20 のすべての値はすべての OS で宣言されていますが、macOS の通知の関数は 5〜9、11、12、14、17 を返しません。

| 値 | 名前 | 条件 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 成功。コールバックを取る関数では、受け付けられた |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 不正な引数: `NULL`、不正な UTF-8、空の識別子、範囲外の値、未知のビット、誤った `struct_size` か 0 以外の `reserved`、予約済みの userInfo のキー、不正なトリガー。完了では、内容とカテゴリについての macOS の制限 |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | `ntk_notification_install`（または `installDelegate()`）の前のリスナーか起動時の応答 |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | アプリバンドルのないプロセス、macOS 15.0 より古い OS、またはこのバージョンが知らない部分に 0 以外の値を持つ構造体 |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | その他の失敗（詳細はログにあります） |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 権限がない状態での `show`、`update`、`schedule` |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | カテゴリを読み戻したときにカテゴリの変更が見えなかった（それでも反映されている可能性がある） |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | システムが設定ページを開かなかった |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | メインスレッド以外での `ntk_notification_install`（その戻り値でのみ） |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | システムがリクエストを追加しなかった |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | システムがバッジ数を設定しなかった |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | 権限のリクエスト自体が失敗した（拒否ではない） |

| Swift の API | C ABI |
|---|---|
| `MacNotificationManager.shared` | -（関数はマネージャーを必要としません） |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install`（`.installed`、`.alreadyInstalled`、`.reinstalled` では `NONE`） / - |
| `NotificationContent` | `ntk_notification_content_create` とそのセッター |
| `NotificationTrigger` | `ntk_notification_trigger`（`NULL` は `IMMEDIATE`） |
| `NotificationAction` / `NotificationCategory` | `ntk_notification_action` / `ntk_notification_category` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async`（権限の確認あり） |
| `cancelScheduled` / `cancelAllScheduled`（completion あり） | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered`（completion あり） | `ntk_notification_remove_delivered_async` / `_remove_all_delivered_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async`（トリガーなし） |
| `hasPermission` / `getAuthorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .applicationModal)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `events`（`.response` / `.openSettings`） | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `events.remove(_:)` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

C ABI にないもの: 成功かどうか以上の `installDelegate()` の結果、`isDelegateInstalled`、権限のリクエストの 1.x の形式（拒否を失敗として報告するもの）、`presenter: .foreground` と `.window(_:)`、一覧で得たスケジュール済みの通知のトリガー、completion のない削除、システムの失敗の `FailureDetail`、非推奨のレシーバーです。
