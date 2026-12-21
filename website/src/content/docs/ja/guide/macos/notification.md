---
title: "通知機能 (macOS)"
sidebar:
  label: "通知機能"
  order: 12
translation:
  intro: "bb0bbf40"
---

macOS 15.0 以降のローカル通知です。macOS ライブラリ 2.0.0 は、1 つの実装の上に 2 つの公開 API を用意しています。サンプルアプリは Swift の API を使います。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift の API | `MacNotificationManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`（`mac-native-toolkit-{{lib.macos}}.xcframework` と一緒に使います） |

- macOS 15.0 以降です。Swift の API は Xcode 26.3 以降でビルドしてください。
- C ABI は、この節の最後の [C ABI](#c-abi) で説明します。
- 1.x から移行する場合は、[1.x からの変更点](#changes-from-1x) と [macOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md) を読んでください。

<!-- id: macnotificationmanager src: 2a06a60e -->
## MacNotificationManager

- `MacNotificationManager.shared` はプロセスに 1 つのマネージャーです。`Sendable` で、どのメソッドもどのスレッドから呼んでも構いません。ただし、`installDelegate()`、`events`、`launchResponse()` は `@MainActor` です。
- イベント（通知のクリック、アクションボタン、返信）と、アプリがアクティブな間の通知の表示は、システムの通知 delegate を通じて届きます。そのため、起動時に `installDelegate()` が必要です（[セットアップ](#setup) を参照）。表示、スケジュール、一覧、削除、バッジ、カテゴリ、権限は、delegate がなくても動きます。
- すべての `completion` はメインキューで、ちょうど 1 回呼ばれ、呼び出しの中で呼ばれることはありません。completion の型は `@MainActor @Sendable` なので、SwiftUI のビューに書いたクロージャからビューの状態をそのまま使えます。
- completion を取る操作は 1.x の形式を保っており、`Result<_, NotificationDomainError>` を報告します。`openNotificationSettings` 以外のそれぞれには同じ名前の `async` 形式もあり、`NotificationDomainError` を投げます（型付きの throws）: `requestPermission(options:presenter:)`、`getAuthorizationStatus()`、`hasPermission()`、`show`、`update`、`schedule`、`getScheduled()`、`getDelivered()`、`registerCategory`、`removeCategory(identifier:)`、`setBadgeCount` です。
- ライブラリは、自身が追加するすべての通知の userInfo にキー `com.jonghyunkim.nativetoolkit` を加え、自身の通知をほかの通知と区別します。このキーを使うアプリの userInfo は拒否され（`invalidUserInfo`）、ライブラリが返すすべての userInfo からこのキーは取り除かれます。
- 通知の権限がないと、システムは `show`、`update`、`schedule` に成功を報告しますが、何も表示しません。先に `getAuthorizationStatus` か `hasPermission` を確認してください。サンプルアプリは、これらの呼び出しの前に毎回状態を確認し、権限がなければ権限を求めます。C ABI はこの確認を自身で行います（[C ABI](#c-abi) を参照）。
- アプリバンドルのないプロセス（コマンドラインツール）では、ライブラリは通知センターに触れません。`installDelegate()` は `.unavailable` を返し、completion を取る操作は `unavailableInProcess` で失敗し、completion のない削除は何もしません。
- `setup()`、`onActionReceived`、`onTextInputActionReceived`、`setActionReceivedHandler(_:)`、`setTextInputActionReceivedHandler(_:)`、`NotificationPermissionHelper`、ユースケースの型、`NotificationRepositoryImpl(center:)` は動作を変えずに残っていますが、非推奨です。このページでは、それぞれに代わる API を使います。

<!-- id: changes-from-1x src: 89a8daf6 -->
## 1.x からの変更点

| 1.x | 2.0.0 |
|---|---|
| `MacNotificationManager.shared.setup()` がマネージャーを `UNUserNotificationCenterDelegate` にし、アプリの delegate を置き換えていた | メインアクターで、`main` の中か `applicationWillFinishLaunching(_:)` までに `installDelegate()` を呼びます。内部の delegate が、それより前に設定されていた delegate を保持し、ライブラリのものではない通知をその delegate に転送します（[ほかの通知と以前の delegate](#other-notifications-and-the-previous-delegate) を参照）。`setup()` は非推奨で、これを呼びます（ほかのスレッドからは、後のメインキューのブロックで呼びます） |
| `setActionReceivedHandler(_:)` / `setTextInputActionReceivedHandler(_:)`（`onActionReceived` / `onTextInputActionReceived`） | `events` のハンドラー（[通知イベント](#notification-events) を参照）。古いレシーバーも、ハンドラーに加えて呼ばれます。どちらか一方を使ってください |
| - | アプリ独自の通知設定を表示するようシステムが求めると、`NotificationEvent.openSettings` として届きます。ライブラリは何も開きません |
| どの userInfo もそのまま渡されていた | キー `com.jonghyunkim.nativetoolkit` は予約済みです（`invalidUserInfo`、1105） |
| `registerCategory(_:)` は、通知センターのカテゴリを、ライブラリが登録したものだけにしていた | ライブラリは通知センターのカテゴリを読み、指定されたものだけを変えて書き戻します。ホストアプリのカテゴリは残ります。変更は呼び出しの順に適用され、completion は変更を読み戻した後に来ます |
| `cancelScheduled`、`cancelAllScheduled`、`removeDelivered`、`removeAllDelivered` には completion がなかった | その形式は残ります。`completion` を取る 2 つ目の形式は、システムの削除の呼び出しが戻ったことを報告します |
| `NotificationDomainError` のケースがシステムの `Error` を持っていた | システムの失敗は `FailureDetail`（ドメインとコード）を持ちます。削除: `notificationNotFound`（1104）、`removeFailed`（1202）、`queryFailed`（1203）、`unknown`（1999）。追加: `delegateNotInstalled`（1006）、`unavailableInProcess`（1007）、`notForeground`（1008）、`invalidUserInfo`（1105）（[エラーケース](#error-cases) を参照） |
| `requestPermission` は拒否を `permissionDenied` として報告していた | 変わりません。`requestPermission(options:presenter:completion:)` とその `async` 形式は、拒否を `false` として報告します（[権限リクエストの形式](#permission-request-forms) を参照） |
| 1.x がスケジュールまたは表示した通知 | これまでどおり一覧に出てキャンセルできます。それらの応答は `events` に届きます。ただし、`installDelegate()` の前に設定されていた delegate が `didReceive` を実装している場合は、その delegate に届きます |

macOS ライブラリの 2.0.0 でのそのほかの変更（`async` のコンテキストで `await` が必要になる呼び出しなど）は、[macOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md) にあります。

<!-- id: setup src: 2d991af1 -->
## セットアップ

`mac-native-toolkit-{{lib.macos}}.xcframework` をアプリのターゲットに追加し（Embed & Sign）、`import MacLibrary` します。Xcode 26.3 以降でビルドしてください。

<!-- id: installing-the-delegate src: 9bcca568 -->
### delegate のインストール

`installDelegate()` は、ライブラリの `UNUserNotificationCenter` の delegate をインストールします。ライブラリは、アプリがアクティブな間に自身の通知を表示するためと、ユーザーの応答を受け取るために、この delegate を必要とします。

- **メインアクターで呼びます。** 同期的で、待つことはなく、`NSApp` を必要とせず、何度呼んでも構いません。初回は `.installed` を、何も変わらなかった場合は `.alreadyInstalled` を、ほかのオブジェクトがライブラリの delegate を置き換えていた場合は `.reinstalled` を、アプリバンドルのないプロセスでは `.unavailable` を返します。
- **起動が終わる前に呼びます。** `main` の中、SwiftUI の `App.init`、またはアプリケーション delegate の `applicationWillFinishLaunching(_:)` までに呼んでください（`@NSApplicationDelegateAdaptor` で指定したアプリケーション delegate でも構いません）。そうすると、アプリを起動した応答が起動時の応答として分類されます（[起動時の応答](#launch-response) を参照）。それより後、`applicationDidFinishLaunching(_:)` 以降にインストールしても応答は届きますが、どれも起動時の応答にはなりません。
- **インストールしないと、** イベントは届きません。`events.add(_:)` と `launchResponse()` は `NotificationDomainError.delegateNotInstalled` を投げます。
- **アプリがアクティブな間、** ライブラリは自身が扱う通知を `[.list, .banner, .sound, .badge]` で表示します。
- **それより前に設定されていた delegate**（アプリ自身のもの、またはほかのコンポーネントのもの）は以前の delegate になり、ライブラリのものではない通知を受け取ります（[ほかの通知と以前の delegate](#other-notifications-and-the-previous-delegate) を参照）。アプリ自身の delegate は、`installDelegate()` を呼ぶ前に設定してください。`UNUserNotificationCenter` が delegate を保持するのと同じく、ライブラリは以前の delegate を弱参照で保持します。アプリでその delegate への強参照を保持してください。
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

<!-- id: listening-at-launch src: 19f1266b -->
### 起動時のリスナー登録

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

<!-- id: other-notifications-and-the-previous-delegate src: 88b7a6c3 -->
### ほかの通知と以前の delegate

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

<!-- id: permission src: d3136963 -->
## パーミッション

<!-- id: request-notification-permission src: 2574f020 -->
### 通知権限をリクエストする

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
    <img src="/images/macos/notification/Example_MacNotificationManager_RequestPermission.webp" alt="Example_MacNotificationManager_RequestPermission" width="400" />
</p>

- `options` の既定値は `[.alert, .sound, .badge]` です。
- システムは通知センターで確認します。アプリがバックグラウンドにある間も同じです。この確認は通知として出ます。集中モードや通知の設定でバナーが表示されないと、ユーザーは気づかないことがあります。ユーザーが答える前にアプリが終了すると、権限は拒否になります。
- 拒否をエラーではなく `false` として受け取るには、`requestPermission(options:presenter:completion:)` かその `async` 形式を使います（[権限リクエストの形式](#permission-request-forms) を参照）。

<!-- id: check-permission src: 8eed3028 -->
### 権限の確認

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

<!-- id: get-authorization-status src: 4c9c8853 -->
### 認証ステータスの取得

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

<!-- id: open-notification-settings src: 24ea475c -->
### 通知設定を開く

システム設定の通知のページを開きます。

```swift
MacNotificationManager.shared.openNotificationSettings { result in
    if case .failure(let error) = result {
        // システムがページを開かなかった場合は .openSettingsFailed。
        logger.error("[openNotificationSettings] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

<!-- id: reset-notification-permission-macos-263 src: bcf740bd -->
### 通知権限のリセット（macOS 26.3）

一度拒否した権限を開発中にリセットする手順です。

1. **システム設定** → **通知** を開きます。
2. アプリ一覧で対象のアプリを**右クリック**します。
3. **「通知をリセット...」** を選択します。
4. 確認ダイアログで **「通知をリセット」** を押します。
5. 次のリクエストで、権限のダイアログが再び表示されます。

<!-- id: show-notification src: 978d08d8 -->
## 通知の表示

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

<!-- id: immediate src: 0384b12a -->
### 即時表示

`trigger` の既定値は `.immediate` です。

```swift
let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
MacNotificationManager.shared.show(content: content) { result in
    // システムがリクエストを追加すると .success(())。
}
```

<p align="center">
    <img src="/images/macos/notification/Example_MacNotificationManager_ShowImmediate.webp" alt="Example_MacNotificationManager_ShowImmediate" width="400" />
</p>

<!-- id: time-interval-trigger src: e5cf31f0 -->
### 時間間隔トリガー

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

<!-- id: calendar-trigger src: 4fd26aa4 -->
### カレンダートリガー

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

<!-- id: update-cancel-and-remove src: a8d9d680 -->
## 更新・キャンセル・削除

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
    <img src="/images/macos/notification/Example_MacNotificationManager_UpdateById.webp" alt="Example_MacNotificationManager_UpdateById" width="400" />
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

<!-- id: scheduled-notifications src: f910f830 -->
## スケジュール通知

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

<!-- id: cancel-scheduled src: f574be45 -->
### スケジュールのキャンセル

```swift
MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
MacNotificationManager.shared.cancelAllScheduled()
```

<!-- id: query src: be6f8567 -->
## クエリ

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

<!-- id: badge src: ade2a920 -->
## バッジ

```swift
MacNotificationManager.shared.setBadgeCount(1) { result in
    // システムが設定しなかった場合は .failure(.setBadgeFailed)。
}

// 0 でバッジを消去します。
MacNotificationManager.shared.setBadgeCount(0) { result in
}
```

サンプルアプリは、`show` の前と同じく、どちらの呼び出しの前にも権限を確認しています。

<!-- id: category-and-actions src: cef659ba -->
## カテゴリとアクション

<!-- id: register-category src: dca46114 -->
### カテゴリの登録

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
    <img src="/images/macos/notification/Example_MacNotificationManager_RegisterCategory.webp" alt="Example_MacNotificationManager_RegisterCategory" width="400" />
</p>

- 同じ識別子のカテゴリは置き換えられます。ほかのカテゴリは、ホストアプリのものも含めて残ります。
- 変更は呼び出しの順に適用されます。completion はカテゴリを読み戻した後に来ます。そのカテゴリを使う通知は、そこから送ってください。

<!-- id: remove-category src: fde0dcfc -->
### カテゴリの削除

```swift
MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
    // 空の識別子では .failure(.invalidCategory)。
}
```

<!-- id: notification-events src: 0e0239ca -->
## 通知イベント

<!-- id: adding-and-removing-handlers src: e9fba42d -->
### ハンドラーの追加と削除

`MacNotificationManager.shared.events` は `NotificationEventHub` です（[起動時のリスナー登録](#listening-at-launch) を参照）。`add(_:)` は `NotificationEventRegistration` を返します。ハンドラーが不要になったら、それを `remove(_:)` に渡してください。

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

<!-- id: launch-response src: 40732375 -->
### 起動時の応答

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

<!-- id: errors-and-async-forms src: edd35adf -->
## エラーと async 形式

<!-- id: async-forms src: 705c49ad -->
### async 形式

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

<!-- id: permission-request-forms src: 87b43684 -->
### 権限リクエストの形式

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

<!-- id: error-cases src: e1a9b6e3 -->
### エラーケース

`NotificationDomainError` です（`errorCode` は下の番号、`errorMessage` は固定の英語の文です）。

| コード | ケース | 条件 |
|---|---|---|
| 1001 | `unsupportedOS(minimum:)` | OS が macOS 15.0 より古い |
| 1002 | `permissionDenied` | 1.x の `requestPermission` が、エラーなしで来た拒否を報告する |
| 1003 | `permissionRequestFailed(underlying:)` | 権限のリクエストがシステムのエラーで失敗した。システムは拒否もこの形で報告する（`UNError.notificationsNotAllowed`）。1.x の `requestPermission` はそれを 1003 として渡す |
| 1006 | `delegateNotInstalled` | `installDelegate()` の前の `events.add(_:)` か `launchResponse()` |
| 1007 | `unavailableInProcess` | アプリバンドルのないプロセス。通知センターには触れていない |
| 1008 | `notForeground` | アプリがアクティブでない間の `presenter: .foreground` |
| 1101 | `invalidContent(reason:)` | [通知の表示](#show-notification) の規則に合わない `id`、`title`、`body` |
| 1102 | `invalidTrigger(reason:)` | 0 より大きくない時間間隔、繰り返す場合の 60 未満。`show` と `schedule` では 1 秒未満。`schedule` での `.immediate` |
| 1103 | `invalidCategory(reason:)` | 1〜64 文字でないカテゴリの id、`removeCategory` での空の識別子、またはカテゴリを読み戻したときに見えなかった変更（`isCategoryNotReadBack`） |
| 1105 | `invalidUserInfo` | userInfo がキー `com.jonghyunkim.nativetoolkit` を使っている |
| 1201 | `addFailed(underlying:)` | システムがリクエストを追加しなかった（`show`、`update`、`schedule`） |
| 1204 | `setBadgeFailed(underlying:)` | システムがバッジ数を設定しなかった |
| 1205 | `openSettingsFailed(underlying:)` | システムが設定ページを開かなかった |

`FailureDetail` は、システムが報告した `NSError` のドメインとコードを持ちます。ケースは後のバージョンで加わることがあります。ライブラリは library evolution を有効にしてビルドしているため、その列挙型に対する `switch` は、すべてのケースを挙げていても `@unknown default` の分岐が必要です。

<!-- id: not-verified src: bdea989d -->
## 確かめていないこと

次のことは、2.0.0 では確かめていません。アプリで試さずに当てにしないでください。

- `setBadgeCount` の後に Dock のアイコンに出るバッジ。呼び出しと結果は確かめました。アイコンは人が見る確認が要り、まだ行っていません。
- macOS 26 で、バナーに入力した返信。テストがバナーを操作できませんでした。macOS 15 では確かめています。

<!-- id: c-abi src: 17a9695b -->
## C ABI

- C から、そして C のライブラリを呼べる言語（C#、Rust、Dart、Go など）から同じ通知を使うための API です。関数は `mac-native-toolkit-capi-{{lib.macos}}.xcframework` の `MacLibraryCApi.framework` にあり、Swift の API を呼び出します。同じバージョンの `mac-native-toolkit-capi-{{lib.macos}}.xcframework` と `mac-native-toolkit-{{lib.macos}}.xcframework` の両方をアプリのターゲットに追加してください（Embed & Sign）。ヘッダーは `<NativeToolkitC/Common.h>` と `<NativeToolkitC/Notification.h>` です（フレームワークからは `<MacLibraryCApi/NativeToolkitC/Notification.h>`。`dist/{{release}}/mac/include/NativeToolkitC/` にもあります）。要件と XCFramework を追加する手順はマニュアルトップの [対応プラットフォーム: macOS](index.md#supported-platform-macos-arm64-x86-64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.md#c-abi) にあります。
- **delegate。** イベントとアプリがアクティブな間の表示には `ntk_notification_install` が必要です。[delegate のインストール](#installing-the-delegate) の `installDelegate()` と同じく、ホストのネイティブコードが、起動が終わる前にメインスレッドで、`main` の中か `applicationWillFinishLaunching:` までに呼びます。`NSApp` は必要ありません。メインスレッドで呼ぶ必要があるのはこの関数だけで、この関数は最初にスレッドを確認します。ほかのスレッドでは、アプリバンドルのないプロセスでも、すぐに `NTK_NOTIFICATION_ERROR_WRONG_THREAD` を返し、何もしません。アプリバンドルのないプロセスのメインスレッドでは `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` を返します。C ABI と Swift の API は同じ delegate をインストールするため、どちらを呼んでも、両方を呼んでも構いません。インストールされるまでは、2 つの `_add_*_listener` 関数と `ntk_notification_get_launch_response_async` は `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` を返します。ほかの関数は動きます。以前の delegate の規則は [ほかの通知と以前の delegate](#other-notifications-and-the-previous-delegate) と同じです。
- **スレッド。** ほかのすべての関数はどのスレッドからでも呼べ、メインスレッドを待つものはありません。完了、イベント、受け付けられた呼び出しの `release` はメインスレッドで呼ばれ、呼び出しをメインスレッドから行った場合、その呼び出しの中で呼ばれることはありません。別のスレッドから呼んだ場合は、完了が関数の戻る前に来ることがあるため、完了は `user_data` で対応付けてください。
- **`release`。** 完了のコールバックを取る関数が `NTK_NOTIFICATION_ERROR_NONE` を返したら、受け付けられたことを意味します。その場合、コールバックはプロセスが続く間にちょうど 1 回来て、その後に `release`（`NULL` でなければ）が来ます。リスナー（`ntk_notification_add_interaction_listener`、`ntk_notification_add_settings_request_listener`）は、削除されるまで 0 個以上のイベントを受け取り、その `release` は削除の後に来ます。それ以外の値は拒否を意味します。コールバックは呼ばれず、`release` は関数が戻る前に呼び出し元のスレッドですでに呼ばれています。`NULL` のコールバックは拒否されます。リスナーを別のスレッドから削除した後も、その `release` まではイベントが来ることがあります。`user_data` はそこで解放してください。
- **アプリバンドルがない場合。** 通知センターに届き得るすべての関数（読み取りの関数、`_free` 関数、内容のセッター、`ntk_notification_listener_remove` 以外のすべて）は、アプリバンドルのないプロセスでは、ほかのどの確認よりも先に `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` を返します。`ntk_notification_install` は、その前にスレッドを確認します。
- **内容のビルダー**（`ntk_notification_content`）は、セッターが受け取ったものをコピーします。スレッドセーフではありません。操作は内容をコピーするため、呼び出しが戻った後に内容を解放したり変更したりして構いません。`_free(NULL)` は何もしません。
- **macOS の制限。** `ntk_notification_content_create` は、空の id やタイトルを `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` で拒否します。`A-Z`、`a-z`、`0-9`、`-`、`_` からなる 1〜128 文字でない id、128 文字を超えるタイトル、1024 文字を超える本文は、ビルダーには受け付けられますが、`show` と `schedule` を `INVALID_PARAMETER` で完了させます（権限がない場合は `PERMISSION_DENIED` が先に来ます）。`ntk_notification_update_async` は内容の id を使いません。引数の `identifier` が通知の識別子です（`NULL` か `""` は呼び出しから `INVALID_PARAMETER` が返ります）。上の規則に合わない `identifier`、または制限を超えるタイトルや本文は、`INVALID_PARAMETER` で完了させます。カテゴリの id は 1〜64 文字です。
- **構造体。** 0 で埋めて `struct_size` に構造体の `sizeof` を設定したものが既定値で、`reserved` フィールドは 0 でなければなりません。0 で埋めた `ntk_notification_trigger` は 0 秒の `TIME_INTERVAL` トリガーで、これは拒否されます。`kind` と、使う種類のフィールドを設定してください。`NULL` のトリガーは `IMMEDIATE` です。範囲外の値、未知のビット、必要な場所での空の識別子、誤った `struct_size` は `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` を返します。このバージョンが知っている構造体より後ろにある 0 以外のバイトは `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` を返します。`ntk_notification_trigger` と `ntk_notification_action` のフラグは `uint8_t` です。
- **文字列** は NUL 終端の UTF-8 で、厳密に確認されます。不正な UTF-8 は `INVALID_PARAMETER` です。返されるテキストは、ハンドルが解放されるまで有効です。`out_size` は `NULL` でも構いません。
- **U+0000 を含む識別子。** 識別子に U+0000 を含む通知は、ライブラリの外のコードだけが作れるもので、テストしておらず、対応していません。そのような通知について C ABI が渡す識別子では、その通知を削除したり置き換えたりできないことがあります。
- **権限の確認。** Swift の API と異なり、`ntk_notification_show_async`、`_update_async`、`_schedule_async` は先に権限を読みます。状態が authorized でも provisional でもなければ、`NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` で完了し、何も追加しません（`update` は何も置き換えません）。確認の直後に変わった状態は捉えません。
- **権限のリクエスト** にフォアグラウンドは必要ありません。システムは通知センターで確認します。この確認は通知として出ます。集中モード中やバナーがオフのときはユーザーが気づかないことがあり、ユーザーが答える前にアプリが終了すると、権限は拒否になります。拒否は `NTK_NOTIFICATION_ERROR_NONE` と値 0 で完了します。
- **`system_code`** と `ntk_last_system_code()` は、macOS では常に 0 です。
- **コールバックは例外を投げてはいけません**（C++ や C# の例外、Rust の panic がコールバックから抜けてはいけません）。また、メインスレッドを長くブロックしてはいけません。列挙型は値が増えることがあるため、`default` の分岐を書いてください。

<!-- id: installing-the-delegate-and-receiving-events src: 15ea5add -->
### delegate のインストールとイベントの受け取り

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

<!-- id: the-permission-and-settings src: 041196f5 -->
### 権限と設定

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

<!-- id: the-content-builder-showing-and-scheduling src: 160d6ff0 -->
### 内容のビルダー・表示・スケジュール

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

<!-- id: removing-and-listing src: 44b3389b -->
### 削除と一覧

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

<!-- id: the-badge-and-categories src: e904b4f7 -->
### バッジとカテゴリ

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

<!-- id: error-values-and-the-swift-api src: 032b8259 -->
### エラー値と Swift の API

`ntk_notification_error` です。値 0〜5 は、macOS の C ABI のすべての機能で同じ意味です。ヘッダーには 0〜20 のすべての値が宣言されていますが、macOS の通知の関数は 5〜9、11、12、14、17 を返しません。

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
