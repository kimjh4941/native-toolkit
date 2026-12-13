---
title: "Share 機能 (macOS)"
sidebar:
  label: "Share 機能"
  order: 13
translation:
  intro: "0be4a831"
---

macOS には共有の方法が 2 つあります。ユーザーがサービスを選ぶ **ピッカー**（`NSSharingServicePicker`）と、ピッカーを表示せずに 1 つのサービスを実行する **名前を指定したサービス**（`NSSharingService`。例: 宛先と件名を入れた状態で Mail を開く）です。テキスト・URL・画像・ファイルを、単独で、または 1 回の共有に混在させて共有できます。macOS ライブラリ 2.0.0 は、1 つの実装を 2 つの公開 API から提供します。サンプルアプリ（`MacLibraryExample`）は Swift の API を使用しています。

| API | 名前 | モジュール / ヘッダー | 成果物 |
|---|---|---|---|
| Swift API | `MacShareManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`。`mac-native-toolkit-{{lib.macos}}.xcframework` と一緒に組み込みます |

- 成果物: `dist/{{release}}/mac/` に、両方の xcframework と C のヘッダー（`include/NativeToolkitC/*.h`）があります。
- 最小 macOS: 15.0 です。ライブラリを呼ぶ Swift のコードは Xcode 26.3 以降でビルドします。
- 対応範囲: 送信のみです。共有の受信（Share Extension）は含まれません。
- 1.x から移行する場合: [macOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md) を参照してください。共有については次のとおりです。
  - コールバック形式の完了は `@MainActor @Sendable` で、メインスレッドで実行されます。
  - `ShareError` のケースが変わりました。`presentationFailed` は `Error` の代わりに `FailureDetail` を持ち、`unknown(Error)` はなくなり、`invalidItem`、`notForeground`、`noPresenter` が追加されました（[エラー処理](#error-handling) を参照）。
  - ピッカーは、ライブラリのダイアログやパネルと 1 つのキューで順番を待ちます（[ダイアログの後の共有](#share-after-a-dialog) を参照）。また、共有はサービスの結果を時間の制限なしに待ちます（[スレッドと表示](#threads-and-presenting) を参照）。
  - `ShareRepository` を自分で実装しているアプリでは、それが `Sendable` である必要があります。
  - 2.0.0 で追加されたもの: `share(content:presenter:anchor:completion:)` とその `async` 形式、`shareViaService(content:serviceName:presenter:completion:)` とその `async` 形式、型 `PresenterSelection` と `ShareAnchor` です。`shareViaService(content:serviceName:)`（`async`）と `share(content:serviceName:completion:)` は非推奨です。

以下の節は、サンプルアプリの Share 画面の順序に沿っています。最後の [C ABI](#c-abi) では、同じ操作を C から行う方法を説明します。

<!-- id: macsharemanager src: 538d1cff -->
## MacShareManager

`MacShareManager.shared` は共有の入口です。マネージャーは `Sendable` なので、どのスレッドからでも呼び出せます。

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ShareSampleView")

let shareManager = MacShareManager.shared
```

| メンバー | 説明 |
|---|---|
| `share(content:presenter:anchor:completion:)` | ピッカーを表示し、`Result<ShareResult, ShareError>` を `completion` に通知します。`presenter` の既定値は `.keyOrMainWindow`、`anchor` の既定値は `.presenter` です |
| `share(content:presenter:anchor:) async throws(ShareError) -> ShareResult` | 同じ処理の `async` 呼び出しです。この形式を選ぶには `presenter:` か `anchor:` を渡します（下記を参照） |
| `shareViaService(content:serviceName:presenter:completion:)` | 名前を指定したサービスを、ピッカーと同じ規則で実行します。同じキューで待ち、`presenter` を確認し、共有は一度に 1 つです。`presenter` に既定値はありません |
| `shareViaService(content:serviceName:presenter:) async throws(ShareError) -> ShareResult` | 同じ処理の `async` 呼び出しです |
| `canPerform(content:serviceName:) async throws -> Bool` | 名前を指定したサービスが存在し、そのコンテンツを共有できるかどうかを返します。何も表示しません |
| `share(content:) async throws -> ShareResult` | 1.x の `async` 形式です。キーウィンドウまたはメインウィンドウのコンテンツビューにピッカーを表示します。ウィンドウがない場合は `ShareError.noAnchorView` です |
| `share(content:completion:)` | 1.x のコールバック形式で、`(isSuccess, completed, serviceName, errorMessage)` を受け取ります。ピッカーは `share(content:)` と同じです |
| `shareViaService(content:serviceName:) async throws`（非推奨） | 1.x の名前を指定したサービスです。すぐに実行され、キューで待たず、ウィンドウも確認しません。別の共有が表示中または実行中の間は `ShareError.alreadyInProgress` で失敗します（キューでまだ待っている共有は数えません） |
| `share(content:serviceName:completion:)`（非推奨） | 同じ処理の 1.x のコールバック形式です |

`content` だけを渡す `share(content:)` は 1.x の `async` 形式を呼び出し、これは `any Error` をスローします（実際には常に `ShareError` です）。サンプルのピッカーのボタンはこれを使っています。`presenter:` か `anchor:` を渡す呼び出しは 2.0.0 の形式を呼び出し、これは `ShareError` だけをスローします。新しいコードでは、型付きの `ShareError` を得るために `share(content:presenter:anchor:)`（またはその完了ハンドラー形式）を呼び出してください。`share(content:)` は 1.x 向けに書かれたコードのために残しています。

モデルの型は `MacLibrary` モジュールにあります。

| 型 | 内容 |
|---|---|
| `ShareContent` | `items`（`[ShareItem]`。空にはできません）、`recipients` と `subject`（名前を指定したサービスが使い、ピッカーは使いません）、`excludedServiceTitles`（ピッカーだけが使います）。`items` 以外には既定値があります |
| `ShareItem` | `.text(String)`、`.url(String)`、`.imageFile(path:)`、`.file(path:)` |
| `ShareResult` | `completed`（ユーザーがピッカーを閉じたか、サービスをキャンセルした場合は `false`）と `serviceName`（選ばれたサービスの表示名 `NSSharingService.title`、または `nil`） |
| `ShareError` | [エラー処理](#error-handling) を参照してください |
| `PresenterSelection` | ピッカーを表示するウィンドウの選び方です。[ウィンドウを選ぶ](#choosing-the-window) を参照してください |
| `ShareAnchor` | ピッカーが表示される位置です。`.presenter`（選ばれたウィンドウのコンテンツビュー。既定値）または `.view(_:rect:)` です。[ビューをアンカーにして共有](#share-anchored-to-a-view) を参照してください |

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager.webp" alt="Example_MacShareManager" width="800" />
</p>

<!-- id: setup src: 0ecddf15 -->
## セットアップ

<!-- id: add-the-library src: 0d607782 -->
### ライブラリの追加

1. `mac-native-toolkit-{{lib.macos}}.xcframework` を Xcode プロジェクトに追加し、ターゲットの Frameworks, Libraries, and Embedded Content で "Embed & Sign" に設定します（[対応プラットフォーム: macOS](index.md#supported-platform-macos-arm64-x86-64) を参照）。
2. 共有を行うファイルでモジュールをインポートします。

```swift
import MacLibrary
```

共有に初期化は必要ありません。

<!-- id: threads-and-presenting src: cfa83571 -->
### スレッドと表示

- どのメソッドもどのスレッドからでも呼び出せます。各コールバック形式の完了は、どの経路でも（検証の失敗を含む）メインスレッドでちょうど 1 回実行され、呼び出しの中で実行されることはありません。`async` 形式は共有が終わったときに戻ります。
- ユーザーがピッカーを閉じたり、選んだサービスをキャンセルしたりすることはエラーではありません。結果は `completed == false` になります。
- 共有は取り消せません。共有を待っている `Task` をキャンセルしても、共有は終わりません。
- ピッカーは、ボタンのクリックなどユーザーの操作に応じて表示してください。ライブラリはクリックの後にメインキューからピッカーを開始します。サンプルのボタンはこの方法で表示しています。
- 進行中の共有は一度に 1 つです。別の共有が待っている間、表示されている間、またはそのサービスがまだ結果を通知していない間に要求した共有は、`ShareError.alreadyInProgress` で 1 回完了します。[同時に 2 つの共有](#two-shares-at-once) を参照してください。
- ピッカーは、ライブラリのダイアログやパネルと 1 つのキューで順番を待ちます。[ダイアログの後の共有](#share-after-a-dialog) を参照してください。
- アプリ自身のモーダルウィンドウ（アプリ独自の `NSAlert` やパネル）が開いている間は、ピッカーは表示されません。2.0.0 の形式は `ShareError.noPresenter` で、1.x の形式は `ShareError.noAnchorView` で失敗します。アプリのモーダルウィンドウが閉じてから共有してください。
- 共有は、ユーザーがピッカーを閉じたとき、または選ばれたサービスが結果を通知したときに終わります。ライブラリはその結果を時間の制限なしに待ちます。契約の範囲外の場合と、既知の弱点は次のとおりです。
  - 結果を通知しないサービスは、その共有を進行中のままにし、以降の共有はすべて `alreadyInProgress` で失敗します。ダイアログやパネルは止まりません。ピッカーは閉じたときにキューの順番を返すためです。macOS 26 では、そのようなサービスは見つかっていません（Mail とコピーを確認しました）。共有が終わらない場合は、サービスのウィンドウを閉じるようユーザーに伝えてください。
  - サービスが結果の後にもう一度通知し、そのとき後の共有のサービスが実行中だった場合、2 度目の通知は後の共有の結果と区別できません。
- ファイルや画像はパスで渡します。サンドボックス化されたアプリでは、アプリがそのパスを読める必要があります（たとえば、アプリのコンテナ内のファイルや、プロセスが動いている間にユーザーがオープンパネルで選んだファイル）。

以下の例は、サンプルと同じく `async` 形式を使います。SwiftUI の `Button` の action は同期処理のため、各呼び出しを `Task` の中で実行しています。

<!-- id: picker-basic src: e45e7679 -->
## ピッカー - 基本

<!-- id: share-text src: eef5aff7 -->
### テキストを共有

```swift
Task {
    do {
        let result = try await MacShareManager.shared.share(
            content: ShareContent(items: [.text("Shared from MacLibraryExample")])
        )
        // completed == false: ユーザーがピッカーを閉じたか、サービスをキャンセルしました
        logger.debug("completed: \(result.completed, privacy: .public), service: \(result.serviceName ?? "nil", privacy: .public)")
    } catch let error as ShareError {
        // 「エラー処理」を参照してください
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    } catch {
        // share(content:) がスローするのは ShareError だけです
    }
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareText.webp" alt="Example_MacShareManager_ShareText" width="800" />
</p>

<!-- id: share-url src: 73e3e2f8 -->
### URL を共有

URL は文字列として渡し、ライブラリが前後の空白を取り除いてから検証します。`http` と `https` にはホストが必要で、`file` はファイルの URL である必要があります。それ以外の文字列は、空文字列も含めて `ShareError.invalidURL` で失敗します。

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.url("https://www.apple.com")])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareURL.webp" alt="Example_MacShareManager_ShareURL" width="800" />
</p>

<!-- id: share-image src: 4ec1f287 -->
### 画像を共有

`.imageFile(path:)` には、ローカルの画像ファイルのフルパスを渡します。ライブラリはそれを `NSImage` として読み込み、読み込めない場合は `ShareError.imageLoadFailed` で失敗します。アセットカタログの画像にはパスがないため、サンプルは `test-image` アセットを一時的な PNG ファイルに書き出しています。

```swift
guard let image = NSImage(named: "test-image"),
      let tiffData = image.tiffRepresentation,
      let bitmap = NSBitmapImageRep(data: tiffData),
      let pngData = bitmap.representation(using: .png, properties: [:])
else { return }

let imageURL = FileManager.default.temporaryDirectory
    .appendingPathComponent("share-sample-image-\(UUID().uuidString).png")

Task {
    try pngData.write(to: imageURL)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.imageFile(path: imageURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareImage.webp" alt="Example_MacShareManager_ShareImage" width="800" />
</p>

<!-- id: share-file src: aa5d89c4 -->
### ファイルを共有

`.file(path:)` には、ローカルファイルのフルパスを渡します。ライブラリはファイルが存在することを確認し（存在しない場合は `ShareError.fileNotFound`）、ファイルの URL として共有します。

```swift
let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")

Task {
    try "Shared from MacLibraryExample.".write(to: fileURL, atomically: true, encoding: .utf8)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.file(path: fileURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareFile.webp" alt="Example_MacShareManager_ShareFile" width="800" />
</p>

<!-- id: picker-multiple src: d834a1a0 -->
## ピッカー - 複数アイテム

<!-- id: share-multiple-images src: f89f95c0 -->
### 複数画像を共有

`items` は複数のエントリを受け付けるため、複数の画像を一度に共有できます。サンプルは 1 つの画像アセットを 2 つの一時ファイルに書き出しています。

```swift
let imagePaths: [String] = /* ローカルの画像ファイルのフルパス */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareMultipleImages.webp" alt="Example_MacShareManager_ShareMultipleImages" width="800" />
</p>

<!-- id: share-multiple-files src: 97dd1088 -->
### 複数ファイルを共有

```swift
let fileURLs: [URL] = /* ローカルファイルの URL */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareMultipleFiles.webp" alt="Example_MacShareManager_ShareMultipleFiles" width="800" />
</p>

<!-- id: share-text-and-url src: 1ef4986c -->
### テキストと URL を共有

種類の異なるアイテム（テキスト、URL、画像、ファイル）を 1 回の共有に混在させられます。

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [
            .text("Check this out"),
            .url("https://www.apple.com")
        ])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareTextAndURL.webp" alt="Example_MacShareManager_ShareTextAndURL" width="800" />
</p>

<!-- id: picker-filter src: 154592e0 -->
## ピッカー - フィルタ

<!-- id: share-excluding-services src: 48186ffc -->
### 特定サービスを除外して共有

`excludedServiceTitles` は、サービスを表示名（`NSSharingService.title`）で指定してピッカーから隠します。これはベストエフォートです。ピッカーが公開するサービスの安定した識別子はなく、表示名はローカライズされることがあるため、環境によっては表示名が一致しないことがあります。確実な制御が必要な場合は、代わりに名前を指定したサービスを実行してください（[個別サービスの直接実行](#direct-service) を参照）。

ライブラリの外で作られたサービスで、表示名に U+0000 を含むものには対応していません。除外がそれに一致するかどうかは検証していません（そのようなサービスは知られていません）。

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(
            items: [.url("https://www.apple.com")],
            excludedServiceTitles: ["Add to Reading List"]
        )
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareExcludingServices.webp" alt="Example_MacShareManager_ShareExcludingServices" width="800" />
</p>

<!-- id: direct-service src: bdab7b14 -->
## 個別サービスの直接実行

<!-- id: share-via-mail src: a4a9b9a9 -->
### Mail を直接実行して共有

`shareViaService(content:serviceName:presenter:)` は、ピッカーを表示せずに 1 つのサービスを実行します。`serviceName` は `NSSharingService.Name` の生の値で、たとえば `"com.apple.share.Mail.compose"` です。`recipients` と `subject` はサービスに渡されます。ピッカーはこれらを使わず、名前を指定したサービスは `excludedServiceTitles` を使いません。

この要求はピッカーと同じ規則に従います。ライブラリのキューで順番を待ち、サービスを開始する前に `presenter` が確認され（`.applicationModal` は `noPresenter` で、`.foreground` はアプリがバックグラウンドにあるとき `notForeground` で失敗します）、別の共有がまだ完了していない間は `alreadyInProgress` で完了します。不明な名前や、そのコンテンツを共有できないサービスは `ShareError.serviceUnavailable` で失敗します。サービスは開始したときにキューの順番を返すため、サービスの実行中にダイアログを開けます。

```swift
Task {
    do {
        let result = try await MacShareManager.shared.shareViaService(
            content: ShareContent(
                items: [.text("Body text")],
                recipients: ["test@example.com"],
                subject: "Sample Subject"
            ),
            serviceName: "com.apple.share.Mail.compose",
            presenter: .keyOrMainWindow
        )
        logger.debug("completed: \(result.completed, privacy: .public)")
    } catch {
        // 2.0.0 の形式がスローするのは ShareError だけです。コードをログに出します。一部のケースの値には URL、パス、名前が含まれるためです。
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/share/Example_MacShareManager_ShareViaMail.webp" alt="Example_MacShareManager_ShareViaMail" width="800" />
</p>

非推奨の `shareViaService(content:serviceName:)` と `share(content:serviceName:completion:)` は、1.x と同じくサービスをすぐに実行します。キューで待たず、ウィンドウも確認しません。別の共有が表示中または実行中の間は `alreadyInProgress` で失敗します。キューでまだ待っている共有では止まりません。上の形式に移行し、`.keyOrMainWindow`（ピッカーが使うウィンドウ）か `.foreground` を渡してください。

<!-- id: check-if-a-service-can-perform src: c0d5823f -->
### サービスが実行可能か確認

`canPerform(content:serviceName:)` は、名前を指定したサービスが存在し、そのコンテンツを共有できるかどうかを返します。たとえば、ユーザーがクリックする前にボタンを有効にするために使います。何も表示せず、キューにも入りません。コンテンツを変換できない場合はアイテムのエラー（`invalidURL`、`imageLoadFailed`、`fileNotFound`）をスローし、不明な名前には `false` を返します。

```swift
Task {
    let canPerform = try await MacShareManager.shared.canPerform(
        content: ShareContent(items: [.text("Body text")]),
        serviceName: "com.apple.share.Mail.compose"
    )
    logger.debug("canPerform: \(canPerform, privacy: .public)")
}
```

<!-- id: error-handling src: ddf54ecf -->
## エラー処理

2.0.0 の形式は `ShareError` をスローし、`Result` を受け取るコールバック形式はそれを `.failure` として通知します。ユーザーがピッカーを閉じることはエラーではありません（`completed == false`）。どのケースにも安定した `errorCode` があり、任意のシステムの `Error` を持つケースはありません。

| エラー | `errorCode` | 発生する場合 | `errorMessage` |
|---|---|---|---|
| `noValidItems` | 1401 | `items` が空です | `No shareable items were provided.` |
| `invalidURL(String)` | 1402 | `.url` アイテムが有効な `http`、`https`、`file` の URL ではありません | `Invalid URL: <value>.` |
| `imageLoadFailed(path:)` | 1403 | `.imageFile` アイテムの画像を読み込めません | `Failed to load image at path: <path>.` |
| `fileNotFound(path:)` | 1404 | `.file` アイテムのファイルが存在しません | `File not found at path: <path>.` |
| `noAnchorView` | 1405 | 1.x の形式がキーウィンドウもメインウィンドウも見つけられなかったか、アプリのモーダルウィンドウが開いていました。または `ShareAnchor.view(_:rect:)` のクロージャーが `nil` を返しました | `No key window available to anchor the sharing picker.` |
| `serviceUnavailable(name:)` | 1406 | 名前を指定したサービスが不明か、そのアイテムを共有できません | `Sharing service unavailable: <name>.` |
| `presentationFailed(FailureDetail)` | 1407 | サービスがエラーを報告しました。`FailureDetail` はその `domain` と `code` を持ちます | `Failed to share: <domain> <code>.` |
| `alreadyInProgress` | 1408 | 別の共有が受け付けられ、まだ完了していません | `A share operation is already in progress.` |
| `invalidItem` | 1409 | C ABI が読み取れなかったアイテムです。Swift の API はこれを通知しません | `An item cannot be shared.` |
| `notForeground` | 1410 | `presenter` が `.foreground` で、アプリがフォアグラウンドにありません | `The app is not in the foreground.` |
| `noPresenter` | 1411 | 2.0.0 の形式がウィンドウを見つけられなかったか、アプリのモーダルウィンドウが開いていたか、`presenter` が `.applicationModal` でした | `No window to anchor the sharing picker.` |

`errorDescription`（したがって `localizedDescription`）も同じ文です。これらの文はログ用の固定の英文です。`invalidURL`、`imageLoadFailed`、`fileNotFound`、`serviceUnavailable` の文には渡された値が含まれるため、その値が非公開の場合はログに出さないでください。

1.x からの変更点: `presentationFailed` は `Error` の代わりに `FailureDetail` を持ち、`unknown(Error)`（1499）はなくなり、`invalidItem`、`notForeground`、`noPresenter` が追加されました。1.x のケースに合わせて書いた `switch` はコンパイルできなくなります。ライブラリは library evolution を有効にしてビルドしているため、ライブラリの enum に対する `switch` には、すべてのケースを列挙していても `@unknown default` の分岐が必要です。

サンプルの Error セクションでは、空のリスト、不正な URL、存在しないファイル、存在しない画像を共有し、不明なサービスを実行します。

```swift
Task {
    do {
        _ = try await MacShareManager.shared.share(
            content: ShareContent(items: [.file(path: "/nonexistent/share-missing.txt")])
        )
    } catch let error as ShareError {
        switch error {
        case .noValidItems, .invalidURL, .imageLoadFailed, .fileNotFound, .invalidItem:
            // コンテンツを共有できません。何も表示されていません
            break
        case .noAnchorView, .noPresenter, .notForeground:
            // ピッカーを表示するウィンドウがありません
            break
        case .alreadyInProgress:
            // 別の共有がまだ完了していません
            break
        case .serviceUnavailable:
            // 名前を指定したサービスが不明か、そのアイテムを共有できません
            break
        case .presentationFailed(let detail):
            logger.error("domain: \(detail.domain, privacy: .public), code: \(detail.code, privacy: .public)")
        @unknown default:
            break
        }
    } catch {
        // share(content:) がスローするのは ShareError だけです
    }
}

Task {
    do {
        _ = try await MacShareManager.shared.shareViaService(
            content: ShareContent(items: [.text("Body text")]),
            serviceName: "invalid.service",
            presenter: .keyOrMainWindow
        )
    } catch {
        // ShareError.serviceUnavailable(name: "invalid.service")、errorCode 1406
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`share(content:completion:)` は、失敗を `isSuccess == false`、`completed == false`、`serviceName == nil` と、`errorMessage` の上記の文で通知します。

```swift
MacShareManager.shared.share(
    content: ShareContent(items: [])
) { isSuccess, completed, serviceName, errorMessage in
    // isSuccess == false, errorMessage == "No shareable items were provided."
}
```

<!-- id: presenter-and-anchor src: 233db828 -->
## 表示元とアンカー

サンプルの 2.0.0 API のセクションでは `share(content:presenter:anchor:completion:)` を使っています。

<!-- id: choosing-the-window src: 4d451017 -->
### ウィンドウを選ぶ

`PresenterSelection` は、ピッカーをどのウィンドウに表示するかと、その前に何を確認するかを決めます。

| 値 | ウィンドウ | 見つからない場合 |
|---|---|---|
| `.keyOrMainWindow`（`share` の既定値） | キーウィンドウ、なければメインウィンドウ | `noPresenter` |
| `.foreground` | 同じウィンドウです。さらに、アプリがアクティブで、ウィンドウが表示されていて、最小化されておらず、アクティブな Space にある必要があります | `notForeground` |
| `.window(_:)` | クロージャーが返すウィンドウです。クロージャーはメインスレッドで 1 回呼ばれます | `noPresenter` |
| `.applicationModal`（ダイアログの既定値） | 共有では受け付けません。ピッカーはウィンドウを必要とするポップオーバーだからです | 何かを表示する前に、常に `noPresenter` |

コンテンツビューを持ち、パネルでも開いているモーダルセッションのウィンドウでもないウィンドウが対象になります。アプリに複数のウィンドウがある場合は、ユーザーが操作しているウィンドウを渡してください。

```swift
// 自分のウィンドウを知っている NSWindowController やビューの中で、ウィンドウを弱参照でキャプチャします。
let presenter: PresenterSelection = .window { [weak window] in window }
```

<!-- id: share-anchored-to-a-view src: 40434c95 -->
### ビューをアンカーにして共有

`ShareAnchor.view(_:rect:)` は、ピッカーをアプリのビュー（たとえば共有を開始したボタン）の、そのビューの座標での `rect` の位置に付けます（`nil` の場合はビューの bounds）。クロージャーは、ピッカーを表示しようとするときにメインスレッドで 1 回呼ばれます。ビューは弱参照でキャプチャしてください。クロージャーが `nil` を返した場合、共有は `noAnchorView` で失敗します。このとき `presenter` が確認するウィンドウは、そのビューのウィンドウです。サンプルは、目印のビューの右半分にピッカーを付けています。

```swift
let bounds = holder.view?.bounds ?? .zero
let rect = CGRect(x: bounds.midX, y: bounds.minY, width: bounds.width / 2, height: bounds.height)

MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                             anchor: .view({ [holder] in holder.view }, rect: rect)) { result in
    switch result {
    case .success(let share):
        logger.debug("completed: \(share.completed, privacy: .public)")
    case .failure(let error):
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`holder` は、目印の `NSView` への弱参照を保持する、サンプルの小さな `@MainActor` のクラスです。

<!-- id: two-shares-at-once src: 3a6767ab -->
### 同時に 2 つの共有

要求は、行われた順にメインキューで受け付けられます。1 回の操作で要求した 2 つの共有のうち、先に受け付けられた方が表示されます。もう一方は、受け付けられた時点で決まる `alreadyInProgress`（1408）で 1 回完了し、システムには届きません。2 つの完了の順序は保証されません。サンプルは 2 つの要求を別々のビューに付けているため、ピッカーがどちらの要求のものかが分かります。

```swift
for (request, holder) in [(1, leftAnchor), (2, rightAnchor)] {
    MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                                 anchor: .view({ [holder] in holder.view }, rect: nil)) { result in
        // 2 つのうち一方は .failure(.alreadyInProgress) で完了します
        logger.debug("request: \(request, privacy: .public)")
    }
}
```

<!-- id: share-after-a-dialog src: e865940b -->
### ダイアログの後の共有

ピッカーは、ライブラリのダイアログやパネルと 1 つのキューで順番を待ちます（[ダイアログ機能](dialog.md) を参照）。

- ライブラリのダイアログやパネルが開いている間（または待っている間）に要求した共有は、それが閉じた後に表示されます。
- ピッカーの表示中に要求したダイアログは、ピッカーが閉じた後に開きます。ユーザーがサービスを選んだ場合は、その時点ですぐに開きます。サービスの実行中にもダイアログを開けます。

サンプルは 1 回の操作でアラートと共有を要求します。ピッカーはアラートの OK の後に表示されます。

```swift
let alert = DialogRequest.alert(title: "The share waits for this dialog", message: nil, style: .informational,
                                buttons: [DialogButton(title: "OK", isDefault: true)],
                                suppression: nil, icon: nil, onHelp: nil)
MacDialogManager.shared.show(alert) { result in
    // アラートへの応答
}
MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")])) { result in
    // アラートが閉じたときに開いたピッカーの後に届きます
}
```

<!-- id: not-verified src: 3d46380b -->
## 確かめていないこと

次のことは、2.0.0 では確かめていません。アプリで試さずに当てにしないでください。

- `shareViaService` で開く「メール」の作成ウィンドウに出る、宛先、件名、本文。テストに使った仮想マシンには「メール」のアカウントがありません。
- 画像を共有するときにピッカーに出るプレビュー。人が見る確認が要り、まだ行っていません。

<!-- id: c-abi src: bbd79d18 -->
## C ABI

- C から、そしてフレームワークの C の関数を呼べる言語（C#、Rust、Dart など）から、同じ共有を使うための API です。Swift のコードは代わりに `MacShareManager` を呼び出します。
- `mac-native-toolkit-capi-{{lib.macos}}.xcframework`（フレームワーク `MacLibraryCApi`）には、C ABI とそのヘッダー `NativeToolkitC/*.h` が含まれます。C ABI は Swift の API を呼び出すため、アプリには同じリリースの両方の xcframework を組み込みます。必要な条件と追加の手順はマニュアルトップの [対応プラットフォーム: macOS](index.md#supported-platform-macos-arm64-x86-64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.md#c-abi) にあります。
- 関数は 2 つです。`ntk_share_content_async` は、種類の混在したアイテムの配列に対してピッカーを表示し、除外するサービスの表示名を指定できます。`ntk_share_with_service_async` は、名前を指定したサービスを宛先と件名とともに実行します。どちらも結果をハンドルとして返します。
- どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。コールバックと、受け付けられた呼び出しの `release` はメインスレッドで実行され、メインスレッドで呼び出した場合に関数の中で実行されることはありません。それ以外のスレッドから呼び出した場合は、関数が戻る前にコールバックが届くことがあります。コールバックと要求の対応は `user_data` で取ってください。コールバックの中でブロックせず、コールバックの外に例外を出さないでください。
- 共有の関数の `NTK_SHARE_ERROR_NONE` は、要求が受け付けられたことを表します。その後、コールバックが 1 回呼ばれ、続いて `release` が呼ばれます。それ以外の値は拒否を表します。コールバックは呼ばれず、`release` は呼び出し元のスレッドですでに実行されているため、`user_data` を自分で解放しないでください。`NULL` のコールバックは拒否されます。`release` は `NULL` でも構いません。
- ライブラリは要求（文字列とアイテム）を、呼び出しが戻る前にコピーします。文字列は NUL 終端の UTF-8 で、不正な UTF-8 は `NTK_SHARE_ERROR_INVALID_PARAMETER` で拒否されます。
- 0 で埋めて `struct_size` を設定した構造体は、すべてのフィールドが既定値です。除外なし、宛先なし、件名なし（この場合、配列は `NULL` でも構いません）で、アイテムもないため、呼び出しは `NTK_SHARE_ERROR_EMPTY_CONTENT` で拒否されます。`items` と `item_count` を設定してください。0 で埋めた `ntk_share_item` は `NULL` の `value` を持つ `NTK_SHARE_ITEM_TEXT` になり、これは `NTK_SHARE_ERROR_INVALID_PARAMETER` で拒否されます。どのアイテムにも `value` が必要です。予約フィールドは 0 にする必要があり、アイテムの配列の要素はすべて同じ `struct_size` を持ちます。
- 共有にはフォアグラウンドが必要です。C ABI は、Swift の API の `.foreground` と同じウィンドウ（アクティブなアプリのキーウィンドウまたはメインウィンドウで、表示されていて、最小化されておらず、アクティブな Space にあるもの）を使い、そのウィンドウのコンテンツビューにピッカーを付けます。バックグラウンドから、またはウィンドウのないアプリ（メニューバーアプリ）からの場合、コールバックには `NTK_SHARE_ERROR_NOT_FOREGROUND` が届きます。C ABI ではウィンドウもアンカーのビューも選べません。
- 共有は取り消せません。取り消しの関数も `CANCELED` の値もありません。コールバックと `release`（そしてそれとともに `user_data`）は、共有が終わるまで、つまりユーザーがピッカーを閉じるか、選ばれたサービスが結果を通知するまで保持されます。結果を通知しないサービスは契約の範囲外です。その場合、コールバックは届かず、以降の共有には `NTK_SHARE_ERROR_SHOW_FAILED` が届きます。
- 結果のハンドル（`ntk_share_result*`）は受け取った側のものです。受け取った側が、コールバックの中でもあとでも、どのスレッドからでも `ntk_share_result_free` で解放します。`ntk_share_result_service_name` が返す文字列は、ハンドルを解放するまで有効です。`ntk_share_result_free(NULL)` は何もしません。
- macOS では、`ntk_last_system_code()` とコールバックの `system_code` は常に 0 です。

<!-- id: building src: ad7b4a05 -->
### ビルド

1. `mac-native-toolkit-{{lib.macos}}.xcframework` と `mac-native-toolkit-capi-{{lib.macos}}.xcframework` をアプリのターゲットに追加し、両方を "Embed & Sign" に設定します。
2. フレームワークからヘッダーを `#include <MacLibraryCApi/NativeToolkitC/Share.h>` でインクルードするか、`dist/{{release}}/mac/include` を Header Search Paths に追加して `#include <NativeToolkitC/Share.h>` と書きます。`Share.h` は `Common.h` を自分でインクルードします。

<!-- id: sharing-with-the-picker src: 68b9ffa4 -->
### ピッカーで共有する

```c
static void NTK_CALL on_share_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                     ntk_share_result* result)
{
    /* メインスレッドで、受け付けられた呼び出しにつき 1 回だけ呼ばれます。error が NONE 以外なら result は NULL です。 */
    (void)user_data; (void)system_code;   /* macOS では system_code は常に 0 です */
    if (error == NTK_SHARE_ERROR_NONE) {
        if (ntk_share_result_completed(result)) {
            size_t size = 0;
            const char* service = ntk_share_result_service_name(result, &size);   /* "Mail" など。ない場合は NULL */
            (void)service;
        } else {
            /* ユーザーがピッカーを閉じたか、サービスをキャンセルしました。エラーではありません。 */
        }
        ntk_share_result_free(result);   /* ここでもあとでも、どのスレッドからでも */
        return;
    }
    switch (error) {
    case NTK_SHARE_ERROR_NOT_FOREGROUND:    /* フォアグラウンドにウィンドウがありません。何も表示されていません */
    case NTK_SHARE_ERROR_SHOW_FAILED:       /* 別の共有が進行中、モーダルウィンドウが開いている、またはアンカーがありません */
        break;
    case NTK_SHARE_ERROR_INVALID_URI:
    case NTK_SHARE_ERROR_FILE_NOT_FOUND:
    case NTK_SHARE_ERROR_IMAGE_LOAD_FAILED: /* アイテムを共有できません。何も表示されていません */
        break;
    case NTK_SHARE_ERROR_NO_SHARE_TARGET:   /* 名前を指定したサービスが不明か、そのアイテムを共有できません */
    case NTK_SHARE_ERROR_ACTIVITY_FAILED:   /* サービスがエラーを報告しました */
        break;
    default:
        break;
    }
}

static void NTK_CALL on_share_release(void* user_data)
{
    /* 1 回だけ呼ばれます。メインスレッドでコールバックの後に、または呼び出しが拒否された場合は
       呼び出し元のスレッドで呼ばれます。user_data はここで解放します。 */
    (void)user_data;
}

/* テキストと URL を 1 回の共有で、"Add to Reading List" のサービスを除いて共有します。 */
static ntk_share_error share_text_and_url(void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_TEXT;
    items[0].value = "Check this out";
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_URL;
    items[1].value = "https://www.apple.com";

    const char* excluded[1];
    excluded[0] = "Add to Reading List";   /* 表示名。ベストエフォートで照合します */

    /* 0 のフィールドは既定値です。除外はありません。 */
    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;
    request.excluded_service_titles = excluded;
    request.excluded_service_title_count = 1;

    /* ライブラリは戻る前に要求をコピーします。items はスコープを抜けても構いません。 */
    return ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
}

/* 画像とファイルを、フルパスで共有します。 */
static ntk_share_error share_image_and_file(const char* image_path, const char* file_path, void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_IMAGE_FILE;
    items[0].value = image_path;
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_FILE;
    items[1].value = file_path;

    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;

    ntk_share_error error = ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 拒否されました。コールバックは呼ばれず、on_share_release はすでに実行されています。 */
    }
    return error;
}
```

- アイテムの `value` は、テキスト、URL、またはフルパスです。空文字列は呼び出しの時点では拒否されません。URL やパスはライブラリが検証し、空のものも含めて、Swift の API と同じく `NTK_SHARE_ERROR_INVALID_URI`、`NTK_SHARE_ERROR_FILE_NOT_FOUND`、`NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` をコールバックで通知します。
- `item_count` が 0 の場合は、アイテムを読む前に `NTK_SHARE_ERROR_EMPTY_CONTENT` を返します。範囲外のアイテムの `kind`、`NULL` の `value`、0 以外の個数を伴う `NULL` の配列、`NULL` の除外する表示名は `NTK_SHARE_ERROR_INVALID_PARAMETER` を返します。
- ライブラリの外で作られたサービスで、表示名に U+0000 を含むものには、除外は対応していません（[特定サービスを除外して共有](#share-excluding-services) を参照）。

<!-- id: sharing-with-a-named-service src: c67cb8da -->
### 名前を指定したサービスで共有する

`service_name` は `NSSharingService.Name` の生の値です。`NULL` と `""` は `NTK_SHARE_ERROR_INVALID_PARAMETER` を返します（コールバックの後、要求の前に確認されます）。不明な名前や、そのアイテムを共有できないサービスは `NTK_SHARE_ERROR_NO_SHARE_TARGET` で完了します。ピッカーの規則（フォアグラウンド、共有は一度に 1 つ、ダイアログとのキュー）が当てはまります。

```c
static void NTK_CALL on_mail_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                    ntk_share_result* result)
{
    (void)user_data; (void)system_code;
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 不明なサービスでは NO_SHARE_TARGET、ほかに NOT_FOREGROUND、SHOW_FAILED など */
        return;
    }
    int32_t completed = ntk_share_result_completed(result);              /* 0: Mail でキャンセルされました */
    const char* service = ntk_share_result_service_name(result, NULL);   /* out_size は NULL でも構いません */
    (void)completed; (void)service;
    ntk_share_result_free(result);
}

ntk_share_item item;
memset(&item, 0, sizeof(item));
item.struct_size = (uint32_t)sizeof(item);
item.kind = NTK_SHARE_ITEM_TEXT;
item.value = "Body text";

const char* recipients[1] = { "test@example.com" };

ntk_share_service_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.items = &item;
request.item_count = 1;
request.recipients = recipients;           /* recipient_count が 0 なら NULL でも構いません */
request.recipient_count = 1;
request.subject = "Sample Subject";        /* NULL: 件名なし */

/* 解放するものがない場合、user_data と release は NULL でも構いません。 */
ntk_share_error error = ntk_share_with_service_async("com.apple.share.Mail.compose", &request,
                                                     &on_mail_result, NULL, NULL);
if (error != NTK_SHARE_ERROR_NONE) {
    /* 拒否されました。コールバックは呼ばれません。 */
}
```

<!-- id: one-share-at-a-time src: 9fe58cd6 -->
### 共有は一度に 1 つ

[同時に 2 つの共有](#two-shares-at-once) と [ダイアログの後の共有](#share-after-a-dialog) の規則は C にも当てはまります。

- 別の共有（ピッカーまたは名前を指定したサービス）が受け付けられ、まだ完了していない間は、共有の呼び出しは `NTK_SHARE_ERROR_NONE` を返し、受け付けの直後にそのコールバックに `NTK_SHARE_ERROR_SHOW_FAILED` が届きます。その共有がシステムに届くことはありません。複数の共有のコールバックの順序は保証されません。
- ライブラリのダイアログやパネルが開いている間に受け付けられた共有は、それが閉じた後に表示されます。ピッカーの表示中に受け付けられたダイアログは、ピッカーが閉じた後に開きます。
- ホスト自身のモーダルウィンドウが開いている間に受け付けられた共有には、ピッカーを表示せずに `NTK_SHARE_ERROR_SHOW_FAILED` が届きます。

<!-- id: error-values src: 60a5b6cf -->
### エラー値

`ntk_share_error` です。0 から 5 は、macOS の C ABI のどの機能でも同じ意味です。ヘッダーには、macOS が返さない番号も宣言されています。

| コード | 名前 | 発生する場合 | 返し方 | Swift API |
|---|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | 受け付けられました（戻り値）。共有が結果とともに終わりました（コールバック） | 両方 | - |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | `NULL` の要求やコールバック、`NULL` または空の `service_name`、不正な UTF-8、2.0.0 のサイズより小さいか 4096 を超える `struct_size`、0 以外の予約フィールド、サイズの異なるアイテム、範囲外のアイテムの `kind`、`NULL` の値、0 以外の個数を伴う `NULL` の配列 | 戻り値 | `invalidItem` |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | macOS では返されません | - | - |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | 構造体のうち、このバージョンが知らない部分に 0 以外の値があります | 戻り値 | - |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | C ABI が知らない `ShareError` のケースです。両方の xcframework が同じリリースである限り返されません | コールバック | - |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | macOS では返されません | - | - |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | フォアグラウンドにウィンドウがありません。何も表示されていません | コールバック | `notForeground` |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | `item_count` が 0 です | 戻り値 | `noValidItems` |
| 8 | `NTK_SHARE_ERROR_NO_SHARE_TARGET` | 名前を指定したサービスが不明か、そのアイテムを共有できません | コールバック | `serviceUnavailable` |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | `NTK_SHARE_ITEM_FILE` アイテムのファイルが存在しません | コールバック | `fileNotFound` |
| 17 | `NTK_SHARE_ERROR_INVALID_URI` | `NTK_SHARE_ITEM_URL` アイテムが有効な `http`、`https`、`file` の URL ではありません | コールバック | `invalidURL` |
| 18 | `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` | `NTK_SHARE_ITEM_IMAGE_FILE` アイテムの画像を読み込めません | コールバック | `imageLoadFailed` |
| 19 | `NTK_SHARE_ERROR_SHOW_FAILED` | 別の共有が受け付けられてまだ完了していない、ホストのモーダルウィンドウが開いている、またはピッカーを付けるビューがありませんでした | コールバック | `alreadyInProgress`、`noPresenter`、`noAnchorView` |
| 21 | `NTK_SHARE_ERROR_ACTIVITY_FAILED` | サービスがエラーを報告しました。その domain と code は C には渡されません | コールバック | `presentationFailed` |

macOS は 10 から 16（Android の `Share.h` の値）と 20（`NTK_SHARE_ERROR_CANCELED_BY_SYSTEM`。サービスの解放は共有の終わりとはみなしません）を返しません。`CANCELED` はありません。共有は取り消せず、ユーザーがピッカーを閉じた場合は `NTK_SHARE_ERROR_NONE` で、`ntk_share_result_completed` が 0 を返します。

| Swift API | C ABI |
|---|---|
| `share(content:presenter:anchor:completion:)`（`.foreground` と `.presenter`） | `ntk_share_content_async`（`ntk_share_request`） |
| `shareViaService(content:serviceName:presenter:completion:)`（`.foreground`） | `ntk_share_with_service_async`（`ntk_share_service_request`） |
| `ShareItem` の `.text` / `.url` / `.imageFile(path:)` / `.file(path:)` | `ntk_share_item`（`NTK_SHARE_ITEM_TEXT` / `_URL` / `_IMAGE_FILE` / `_FILE`） |
| `ShareContent.excludedServiceTitles` | `excluded_service_titles` と `excluded_service_title_count` |
| `ShareContent.recipients` / `subject` | `recipients` と `recipient_count` / `subject` |
| `ShareResult.completed` / `serviceName` | `ntk_share_result_completed` / `ntk_share_result_service_name`。そのあと `ntk_share_result_free` |
| `ShareError` | `ntk_share_error`（上の表を参照） |
| `PresenterSelection`、`ShareAnchor` | ありません。C ABI は常にフォアグラウンドのウィンドウのコンテンツビューを使います |
| `canPerform(content:serviceName:)` | ありません |
| 非推奨の `shareViaService(content:serviceName:)`（すぐに実行されるもの） | ありません |
