---
title: "iOS ライブラリを 2.0.0 へ移行する"
sidebar:
  order: 2
translation:
  intro: "a8f613af"
---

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

<!-- id: deprecated-in-2-1-0 src: a4b9373b -->
## 2.1.0 で非推奨になったもの

2.1.0 は、2.0 とソース互換です。次の 1.x のコールバック形式が非推奨になりました。引き続き動作し、使っている箇所でコンパイラーが警告を出します。今後のメジャーバージョンで削除されます。

| 非推奨 | 代わりに使うもの |
|---|---|
| `IosDialogManager`: `showAlert`、`showConfirmDialog`、`showDestructiveDialog`、`showTextInputDialog`、`showLoginDialog` | `show(_:presenter:requestBox:completion:)` の `async` 形式、またはコールバック形式。`DialogRequest` は同じ順に `.alert`、`.confirm`、`.destructive`、`.textInput`、`.login` です |
| `IosClipboardManager`: `(isSuccess, ...)` を報告する `completion` を受け取るすべてのメソッド | `async` 形式、または `onResult` を受け取るコールバック形式。`ClipboardError` を持つ `Result` を報告します。`loadItem` のコールバック形式は `RequestBox` を受け取り、`ClipboardLoadToken` の代わりに `cancelLoad(_:)` を使います |
| `IosNotificationManager`: `completion` を受け取る `show`、`update`、`schedule`、`setBadgeCount` | `async` 形式 |
| `IosNotificationManager.requestPermission(options:completion:)` | `requestPermission(options:presenter:completion:)`、または `async` 形式 |
| `IosShareManager.share(content:completion:)` | `share(content:presenter:completion:)`、または `async` 形式 |

次の 2 つは、報告の内容が変わります。

- **ダイアログ。** 非推奨のメソッドでは、ダイアログが表示されたときに `completion` が呼ばれ、ボタンのクロージャは後から呼ばれていました。`show` は、リクエストが終わったときに 1 回だけ報告します。押されたボタンは `DialogAnswer` で、表示できなかった場合や押されないまま閉じた場合は `DialogError` で届きます。
- **通知の権限。** 非推奨の形式は、拒否も失敗も `isSuccess == false` で報告します。代わりの形式は、拒否を `false`、失敗を `NotificationError` で報告します。

`IosDialogManager` の `showActionSheet` と `showDialog` は非推奨ではありません。iPad のポップオーバーが指す位置を選んだり、独自の `UIAlertAction` を渡したりできるのは、この 2 つだけです。

<!-- id: fixed-in-2-1-0 src: 0ffca0d2 -->
## 2.1.0 で直したもの

- 別のダイアログか共有シートが現れる途中に、`show...` メソッドか `.firstActiveScene` で要求したダイアログは、その後で表示されるのに、失敗（`completion(false, "Failed to present the dialog")` または `DialogError.presentationFailed`）と報告され、答えが失われていました。今は、表示されたときに報告され、答えも届きます。
