---
title: "Android ライブラリを 3.0.0 へ移行する"
sidebar:
  order: 3
translation:
  intro: "b38b72bd"
---

3.0.0 では、アプリ向けではなかったクラスを隠し、1.x の API の残りを非推奨にしました。マネージャー（`AndroidDialogManager`、`AndroidNotificationManager`、`AndroidShareManager`、`AndroidClipboardManager`）と、その引数と結果の型だけを使うアプリは、この点について変更する必要はありません。ただし、通知は権限がないことを伝えるようになりました（[動作が変わったもの](#changed-behavior)を参照してください）。C ABI の関数は変わりません。`ntk_version()` はメジャーバージョン 3 を返します。

<!-- id: no-longer-public src: 6bf00cb5 -->
## 公開されなくなったもの

次のものはライブラリの内部の部品で、Kotlin のコードから見えていました。3.0.0 では `internal` です。

| 公開されていたもの | 代わりに使うもの |
|---|---|
| リポジトリとポート: `ClipboardRepository`、`ShareRepository`、`NotificationCommandRepository`、それらの `...RepositoryImpl` クラス、`application.port` パッケージのほかの型 | マネージャー |
| リポジトリを受け取るユースケースのコンストラクター（例: `ShowNotificationUseCase(repository)`、`NotificationUseCases(repository)`） | マネージャーの同じ名前のメソッド（例: `AndroidNotificationManager.show`）。独自のリポジトリは渡せなくなりました |
| `ShowDialogUseCase`、`CancelDialogUseCase` | `AndroidDialogManager.show` / `cancel` |
| `ShareForSelectionUseCase`、`CancelShareSelectionUseCase`、`ShareTextWithActionsUseCase` | `AndroidShareManager.shareForSelection` / `cancelShareSelection` / `shareTextWithActions` |
| `RequestNotificationPermissionUseCase`、`CancelNotificationPermissionRequestUseCase`、`CanScheduleExactAlarmsUseCase`、`OpenNotificationSettingsUseCase` | `AndroidNotificationManager.requestPermission` / `cancelPermissionRequest` / `canScheduleExactAlarms` / `openSettings` |
| `BuildNotificationUseCase`、`StartForegroundNotificationUseCase`、`UpdateForegroundNotificationUseCase`、`StopForegroundNotificationUseCase` | 進捗の通知には `AndroidNotificationManager.startProgress` / `updateProgress` / `completeProgress` / `stopProgress`。独自のフォアグラウンドサービスの通知は、AndroidX の `NotificationCompat` で作成してください |
| `ProgressForegroundService`、`ProgressForegroundServiceIntents` | `AndroidNotificationManager` の進捗のメソッド。マニフェストでのサービスの名前は変わりません |

`MainPoster`、`ForegroundActivityTracker`、`RequestIds`、`LogRedaction` は、ライブラリのモジュールが共有するものです。これらを使う Kotlin のコードはコンパイルできなくなりました。

<!-- id: deprecated-in-3-0-0 src: 8097b6ba -->
## 非推奨になったもの

次のものは引き続き動作し、使っている箇所でコンパイラーが警告を出します。今後のメジャーバージョンで削除されます。

| 非推奨 | 代わりに使うもの |
|---|---|
| `ClipboardUseCases(context)` | `AndroidClipboardManager.getInstance(context)`。操作の名前は同じです |
| `ShareUseCases(context)` | `AndroidShareManager.getInstance(context)`。操作の名前は同じです |
| `NotificationUseCases(context)` | `AndroidNotificationManager.getInstance(context)`。操作の名前は同じです |
| `ClipboardChangeMonitor` | `AndroidClipboardManager.startObserving` / `stopObserving` と `changes` |
| `AndroidDialogFragment` とそのリスナー | `DialogRequest` を渡す `AndroidDialogManager.getInstance(context).show(request)`。Activity や `FragmentManager` は渡しません。リクエストがどのように終わったかが、1 つの結果で届きます |
| `ProgressForegroundNotifications` | `AndroidNotificationManager.startProgress` / `updateProgress` / `completeProgress` / `stopProgress` |
| `NotificationPermissionHelper` の `hasPermission`、`areNotificationsEnabled`、`canScheduleExactAlarms`、`requestPermission` | `AndroidNotificationManager` の同じ名前のメソッド。`requestPermission` の結果は `PermissionRequestResult` で、Activity は要りません |
| `NotificationPermissionHelper` の `openNotificationSettings`、`openAppDetailsSettings`、`openExactAlarmSettings` | `NotificationSettingsTarget.NOTIFICATIONS`、`APP_DETAILS`、`EXACT_ALARM` を渡す `AndroidNotificationManager.openSettings` |

`NotificationPermissionHelper` の `shouldShowPermissionRationale` と `canRequestPermission` は非推奨ではありません。

<!-- id: changed-behavior src: d4da267d -->
## 動作が変わったもの

通知の権限がないか、アプリの通知がオフのとき、`AndroidNotificationManager` はそのことを伝えるようになりました。以前は次の呼び出しが成功し、何も表示されませんでした。

| | 3.0.0 より前 | 3.0.0 |
|---|---|---|
| `show`、`update` | 成功します | `NotificationDomainError.PermissionDenied` で失敗します |
| すでに過ぎた時刻を指定した `schedule` | 成功します | `NotificationDomainError.PermissionDenied` で失敗します。同じ ID とタグの以前のスケジュールは残ります |
| スケジュール通知が発火したときの `manager.shown` | 伝えられます | 伝えられません |

`getOrThrow()` を呼ぶ箇所で失敗を処理するか、先に `hasPermission()` と `areNotificationsEnabled()` を確認してください。未来の時刻を指定した `schedule` は、権限がなくてもこれまでどおり成功し、権限は通知が発火するときに確認されます。C ABI は、`show`、`update`、過ぎた時刻について、以前から `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` を返しています。表示のイベントは同じように変わります。

すでに過ぎた時刻を指定した `schedule` は、同じ ID とタグの以前のスケジュールも取り消すようになりました。以前は、前の通知が後から表示されることがありました。

ライブラリは、デバッグ用の行を既定では logcat に出力しなくなりました。有効にする方法は[デバッグログ](index.md#debug-log)を参照してください。警告とエラーは以前と同じように出力されます。

AAR には、レイアウト `fragment_native_dialog` と文字列 `hello_blank_fragment` が含まれなくなりました。どちらもライブラリでは使っていませんでした。
