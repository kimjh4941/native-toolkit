---
title: "Share 機能 (iOS)"
sidebar:
  label: "Share 機能"
  order: 13
translation:
  intro: "9842dcc3"
---

システムの共有シート（`UIActivityViewController`）です。テキスト・URL・画像・ファイルを単独で、または 1 回の共有に混在させて共有でき、件名、リンクプレビューのタイトル、除外するアクティビティタイプを指定できます。iOS ライブラリ 2.0.0 は、1 つの実装を 2 つの公開 API から提供します。サンプルアプリ（`IosLibraryExample`）は Swift の API を使用しています。

| API | 名前 | モジュール / ヘッダー | 成果物 |
|---|---|---|---|
| Swift API | `IosShareManager` | `import IosLibrary` | `ios-native-toolkit-{{lib.ios}}.xcframework` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `ios-native-toolkit-capi-{{lib.ios}}.xcframework` |

- 成果物: `dist/{{release}}/ios/` に、両方の xcframework と C のヘッダー（`include/NativeToolkitC/*.h`）があります。
- 最小 iOS: 18.0 です。ライブラリを呼ぶ Swift のコードは Xcode 26.3 以降でビルドします。
- 対応範囲: 送信のみです。共有の受信（Share Extension）は含まれません。
- 1.x から移行する場合: [iOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md) を参照してください。共有については、`ShareError` のケースが変わり（[エラー処理](#error-handling) を参照）、完了ハンドラーは `@MainActor @Sendable` になり、`share` は `presenter` を受け取り（[表示元と結果](#presenter-and-result) を参照）、共有シートが別の共有シートの上に表示されることはなくなりました（[同じターンでの 2 つの共有](#two-shares-in-one-turn) を参照）。`ShareRepository` を自分で実装しているアプリは、それを `Sendable` にし、`present(content:)` の代わりに `present(content:presenter:)` を実装します。

以下の節は、サンプルアプリの Share 画面の順序に沿っています。最後の [C ABI](#c-abi) では、同じ操作を C から行う方法を説明します。

<!-- id: iossharemanager src: 438f1bd5 -->
## IosShareManager

`IosShareManager.shared` は共有の入口です。マネージャーは `Sendable` なので、どのスレッドからでも呼び出せます。

```swift
import IosLibrary

let shareManager = IosShareManager.shared
```

| メンバー | 説明 |
|---|---|
| `share(content:presenter:) async throws -> ShareResult` | 共有シートを表示し、どのように終わったかを返します。`presenter` の既定値は `.firstActiveScene` です |
| `share(content:presenter:completion:)` | 同じ操作で、`Result<ShareResult, ShareError>` を `completion` に通知します。`presenter` に既定値はありません |
| `share(content:completion:)` | 1.x のコールバック形式で、`(isSuccess, completed, activityType, errorMessage)` を通知します。常に `.firstActiveScene` を使用します。2.1.0 で非推奨になり、今後のメジャーバージョンで削除されます |

モデルの型は `IosLibrary` モジュールにあります。

| 型 | 内容 |
|---|---|
| `ShareContent` | `items`（`[ShareItem]`、空は不可）、`subject`、`previewTitle`、`excludedActivityTypes`（生の識別子）。`items` 以外には既定値があります |
| `ShareItem` | `.text(String)`、`.url(String)`、`.imageFile(path:)`、`.file(path:)` |
| `ShareResult` | `completed`（ユーザーがシートを閉じた場合は `false`）と `activityType`（選ばれたアクティビティの生の識別子、または `nil`） |
| `ShareError` | [エラー処理](#error-handling) を参照してください |
| `PresenterSelection` | 表示元のビューコントローラの選び方です。[表示元と結果](#presenter-and-result) を参照してください |

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager.webp" alt="Example_IosShareManager" width="400" />
</p>

<!-- id: setup src: 0ecddf15 -->
## セットアップ

<!-- id: add-the-library src: a2af4819 -->
### ライブラリの追加

1. `ios-native-toolkit-{{lib.ios}}.xcframework` を Xcode プロジェクトに追加し、ターゲットの Frameworks, Libraries, and Embedded Content で "Embed & Sign" に設定します。
2. 共有を行うファイルでモジュールをインポートします。

```swift
import IosLibrary
```

共有に初期化は不要です。

<!-- id: threads-and-presenting src: e5d6e42b -->
### スレッドと表示

- `share` はどのスレッドからでも呼び出せます。各コールバック形式の完了ハンドラーは、すべての経路（検証の失敗も含む）で、メインスレッドで 1 回だけ実行され、呼び出しの中で実行されることはありません。`async` 形式はシートが終わったときに戻ります。
- 共有は取り消せません。共有を待っている `Task` を取り消しても共有は終わらず、呼び出しはシートが終わったときに戻ります。
- ユーザーがシートを閉じることはエラーではありません。結果は `completed == false` になります。
- シートは `presenter` が選ぶビューコントローラから表示されます（[表示元と結果](#presenter-and-result) を参照）。iPad では、そのビューコントローラのビューの中央を起点とするポップオーバーになります。起点を指定するパラメーターはありません。シートが現れる場所を選ぶには、`.viewController(_:)` でビューコントローラを渡してください。
- 共有シートが別の共有シートの上に表示されることはありません。[同じターンでの 2 つの共有](#two-shares-in-one-turn) を参照してください。
- このライブラリのダイアログを `presenter: .foreground` で、共有と同じターンに、またはシートが現れる途中に要求すると、ダイアログは待ってからシートの上に開きます。`show...` メソッドか `presenter: .firstActiveScene` でも、シートが現れる途中に要求したダイアログはシートの上に開きますが、共有と同じターンでは、どちらか一方が `presentationFailed` で終わることがあります。
- アプリ自身が表示したビューコントローラ（たとえばアプリ独自の `UIActivityViewController`）がまだ表示中で、その `present` 呼び出しの完了ハンドラーが実行される前には、`share` を呼び出さないでください。UIKit がライブラリのシートの表示を拒否したうえでそれを保持することがあり、その場合、共有は終わりません。共有する前に、自分の `present` の完了ハンドラーを待ってください。
- シートの表示中にアプリがウィンドウ、そのルートビューコントローラ、またはシーンを置き換えた場合や、表示された `UIActivityViewController` をアプリが保持し続けた場合、またシステムがシートのシーンを切断したもののシートが解放されなかった場合は、結果は保証されません。

以下の例では、サンプルと同じく `share(content:)`（既定の presenter を使う `async` 形式）を使用します。SwiftUI の `Button` のアクションは同期的なため、各呼び出しは `Task` の中で実行します。

<!-- id: text-share src: 624b6491 -->
## テキスト共有

<!-- id: share-text src: 9c3979e1 -->
### テキストを共有

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.text("Shared from IosLibraryExample")])
        )
        // completed == false: ユーザーがシートを閉じました
        print(result.completed, result.activityType ?? "nil")
    } catch {
        // エラー処理を参照
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareText.webp" alt="Example_IosShareManager_ShareText" width="400" />
</p>

<!-- id: url-share src: a599f0ad -->
## URL 共有

<!-- id: share-url src: ed954497 -->
### URL を共有

URL は文字列として渡し、両端の空白を取り除いたうえでライブラリが検証します。`http` と `https` にはホストが必要で、`file` はファイル URL である必要があります。それ以外の文字列は、空文字列も含めて `ShareError.invalidURL` で失敗します。

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.url("https://www.apple.com")])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareURL.webp" alt="Example_IosShareManager_ShareURL" width="400" />
</p>

<!-- id: share-url-with-preview src: b7e618a2 -->
### プレビュー付き URL 共有

`previewTitle` を指定すると、リンクの取得を待たずに、共有シートのヘッダーにすぐタイトルが表示されます。このタイトルは最初のアイテムに適用されます。そのアイテムが URL の場合、プレビューには URL も含まれます。

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(
                items: [.url("https://www.apple.com")],
                previewTitle: "Apple"
            )
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareURLWithPreview.webp" alt="Example_IosShareManager_ShareURLWithPreview" width="400" />
</p>

<!-- id: image-share src: 7b42c6e4 -->
## 画像共有

<!-- id: share-image src: fb7eb4a2 -->
### 画像を共有

`.imageFile(path:)` には、ローカルの画像ファイルのフルパスを渡します。ライブラリはそれを `UIImage` として読み込み、読み込めない場合は `ShareError.imageLoadFailed` で失敗します。

```swift
guard let imagePath = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png")?.path else {
    return
}

Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.imageFile(path: imagePath)])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareImage.webp" alt="Example_IosShareManager_ShareImage" width="400" />
</p>

<!-- id: share-multiple-images src: 9984ac51 -->
### 複数画像を共有

`items` は複数の要素を受け付けるため、複数の画像を一度に共有できます。サンプルは、同梱の画像を一時ディレクトリの 2 つのファイルにコピーして使用しています。

```swift
let imagePaths: [String] = /* ローカルの画像ファイルのフルパス */

Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareMultipleImages.webp" alt="Example_IosShareManager_ShareMultipleImages" width="400" />
</p>

<!-- id: file-share src: d67be14c -->
## ファイル共有

<!-- id: share-file src: 60cc5c3a -->
### ファイルを共有

`.file(path:)` には、ローカルファイルのフルパスを渡します。ライブラリはファイルが存在することを確認し（存在しない場合は `ShareError.fileNotFound`）、ファイル URL として共有します。

```swift
let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")

Task {
    do {
        try "Shared from IosLibraryExample.".write(to: fileURL, atomically: true, encoding: .utf8)
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.file(path: fileURL.path)])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareFile.webp" alt="Example_IosShareManager_ShareFile" width="400" />
</p>

<!-- id: share-multiple-files src: 1deac45f -->
### 複数ファイルを共有

```swift
let fileURLs: [URL] = /* ローカルファイルの URL */

Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareMultipleFiles.webp" alt="Example_IosShareManager_ShareMultipleFiles" width="400" />
</p>

<!-- id: combined-content src: e53762bc -->
## 組み合わせコンテンツ

<!-- id: share-multiple-items src: f876048c -->
### 複数アイテムを共有

テキスト・URL・画像・ファイルなど、異なる種類のアイテムを 1 回の共有に混在させられます。

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [
                .text("Check this out"),
                .url("https://www.apple.com")
            ])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareMultiple.webp" alt="Example_IosShareManager_ShareMultiple" width="400" />
</p>

<!-- id: share-with-subject src: a9cab1ac -->
### 件名付き共有

`subject` は、件名に対応するアクティビティ（たとえば Mail の件名欄）で使用されます。`previewTitle` と同じく、最初のアイテムに付けられます。

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(
                items: [.text("Body text")],
                subject: "Sample Subject"
            )
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareWithSubject.webp" alt="Example_IosShareManager_ShareWithSubject" width="400" />
</p>

<!-- id: exclude-activity-types src: 2f434700 -->
### アクティビティタイプの除外

`excludedActivityTypes` に生のアクティビティタイプ識別子を渡すと、それらのアクティビティがシートに表示されなくなります。

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(
                items: [.url("https://www.apple.com")],
                excludedActivityTypes: [
                    "com.apple.UIKit.activity.CopyToPasteboard",
                    "com.apple.UIKit.activity.PostToFacebook"
                ]
            )
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareExcludingActivities.webp" alt="Example_IosShareManager_ShareExcludingActivities" width="400" />
</p>

<!-- id: error-handling src: c434f44a -->
## エラー処理

`async` 形式は `ShareError` をスローし、`share(content:presenter:completion:)` はそれを `.failure` として通知します。ユーザーがシートを閉じることはエラーではありません（`completed == false`）。どのケースも安定しており、任意のシステムの `Error` を持つケースはありません。

| エラー | 発生する場合 | 説明（`localizedDescription`） |
|---|---|---|
| `noValidItems` | `items` が空です | `No shareable items were provided.` |
| `invalidURL(String)` | `.url` アイテムが有効な `http`、`https`、`file` の URL ではありません | `Invalid URL: <value>.` |
| `imageLoadFailed(path:)` | `.imageFile` アイテムの画像を読み込めません | `Failed to load image at path: <path>.` |
| `fileNotFound(path:)` | `.file` アイテムのファイルが存在しません | `File not found at path: <path>.` |
| `noRootViewController` | `.firstActiveScene` が表示元のビューコントローラを見つけられませんでした | `No root view controller available to present the share sheet.` |
| `notForeground` | `.foreground` または `.viewController(_:)` がフォアグラウンドのビューコントローラを見つけられませんでした | `The app has no view controller in the foreground to present the share sheet.` |
| `presentationFailed` | シートが表示されませんでした。表示元のビューコントローラが落ち着いていなかった、UIKit が表示を拒否した、表示し終わる前にシートが解放された、またはフォアグラウンドが共有シートだった（[同じターンでの 2 つの共有](#two-shares-in-one-turn) を参照）場合です | `Failed to present the share sheet.` |
| `dismissedBySystem` | シートが結果を通知せずに消えました。ライブラリの外から閉じられたか、シーンが切断されてシートが解放された場合です | `The share sheet was dismissed without a result.` |
| `activityFailed(FailureDetail)` | 選ばれたアクティビティがエラーを報告しました。`FailureDetail` はその `NSError` の `domain` と `code` を持ちます | `The share activity failed.` |

iOS 27 では、ライブラリの外から閉じられたシートを、システム自身が「アクティビティを選ばずに閉じられた」と通知します。そのため共有は `dismissedBySystem` ではなく、ユーザーが閉じたときと同じ `completed == false` で終わります。アプリがシートを閉じ、そのことを知る必要がある場合は、アプリのコードで記録してください。

最初の 4 つでは、シートは表示されません。説明は固定の英文で、`invalidURL`、`imageLoadFailed`、`fileNotFound` の説明には渡された URL またはパスが含まれます。

1.x からの変更点: `presentationFailed` は `Error` を持たなくなり、`unknown(Error)` はなくなり、`notForeground`、`dismissedBySystem`、`activityFailed` が追加されました。1.x のケースに合わせて書いた `switch` はコンパイルできなくなります。ケースは追加されることがあるため、`@unknown default` の分岐を書いてください。

サンプルの Error セクションでは、空のリスト、不正な URL、存在しないファイル、存在しない画像を共有します。

```swift
Task {
    do {
        _ = try await IosShareManager.shared.share(
            content: ShareContent(items: [.url("not a valid url")])
        )
    } catch let error as ShareError {
        switch error {
        case .noValidItems, .invalidURL, .imageLoadFailed, .fileNotFound:
            // コンテンツを共有できません。シートは表示されていません
            break
        case .noRootViewController, .notForeground:
            // 表示元のビューコントローラがありません
            break
        case .presentationFailed:
            // シートは表示されませんでした
            break
        case .dismissedBySystem:
            // シートが結果なしで消えました
            break
        case .activityFailed(let detail):
            print(detail.domain, detail.code)
        @unknown default:
            break
        }
    } catch {
        // share(content:presenter:) がスローするのは ShareError だけです
    }
}
```

2.1.0 で非推奨になった `share(content:completion:)` は、失敗を `isSuccess == false`、`completed == false`、`activityType == nil` と、`errorMessage` としての上記の説明で通知します。1.x と異なり、シートがライブラリの外から閉じられた場合も、その完了ハンドラーは 1 回呼ばれます（`"The share sheet was dismissed without a result."`。iOS 27 では `isSuccess == true`、`completed == false`）。

<!-- id: presenter-and-result src: 1f4abbb6 -->
## 表示元と結果

`PresenterSelection` は、シートをどのビューコントローラから表示するかを決めます。

| 値 | ビューコントローラ | 表示する前 |
|---|---|---|
| `.firstActiveScene`（`async` 形式の既定値。`share(content:completion:)` は常にこれを使用） | 最初の `foregroundActive` のウィンドウシーンのキーウィンドウで、最も上に表示されているビューコントローラ | 待たずに 1 回だけ探します。見つからない場合は `noRootViewController` で、そのビューコントローラが表示中・閉じる途中、または何かを表示している場合は `presentationFailed` で失敗します |
| `.foreground` | `foregroundActive` または `foregroundInactive` のウィンドウシーンのキーウィンドウで、閉じる途中ではない最も上のビューコントローラ | 見つからない場合は `notForeground` で失敗します。そのビューコントローラが遷移中の場合は、遷移が終わるのを 1 回待ってから確認し直し、まだ落ち着いていなければ `presentationFailed` で失敗します |
| `.viewController(_:)` | クロージャが返すビューコントローラ。クロージャは、シートを表示する直前にメインスレッドで 1 回呼ばれます | クロージャが `nil` を返した場合は `notForeground` で失敗します。それ以外は `.foreground` と同じく 1 回だけ待ちます |

`foregroundInactive` は、アプリが見えているもののアクティブではない状態を指します。起動直後や、コントロールセンターや通知センターがアプリの上に引き出されている間です。iPad でアプリの 2 つのウィンドウを並べて表示している場合は両方がアクティブになり得るため、`.firstActiveScene` と `.foreground` はユーザーが見ていないウィンドウを選ぶことがあります。その場合は `.viewController(_:)` でビューコントローラを渡してください。

```swift
// ビューコントローラの中で: このビューコントローラが生きている間、ここから表示します。
let presenter: PresenterSelection = .viewController { [weak self] in self }
```

クロージャはシートが表示されるまで保持されるため、ビューコントローラは弱参照でキャプチャしてください。

<!-- id: share-from-the-foreground src: 4217d637 -->
### フォアグラウンドから共有

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.text("Shared through the Swift API")]),
            presenter: .foreground
        )
        print(result.completed, result.activityType ?? "nil")
    } catch let error as ShareError {
        // アプリがバックグラウンドにある場合は notForeground
        print(error)
    } catch {
        // share(content:presenter:) がスローするのは ShareError だけです
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareRequestText.webp" alt="Example_IosShareManager_ShareRequestText" width="400" />
</p>

<!-- id: result-callback src: 0b55a965 -->
### 結果のコールバック

`share(content:presenter:completion:)` は、同じ結果をメインスレッドで完了ハンドラーに通知します。サンプルはタップの 3 秒後にライブラリの外からシートを閉じます。その場合、完了ハンドラーは 1 回呼ばれます。結果は iOS 26 までは `.dismissedBySystem`、iOS 27 では `completed == false` です。

```swift
IosShareManager.shared.share(
    content: ShareContent(items: [.text("Dismissed from outside after 3 seconds")]),
    presenter: .foreground
) { result in
    switch result {
    case .success(let share):
        print(share.completed, share.activityType ?? "nil")
    case .failure(.dismissedBySystem):
        // シートが結果を通知せずに消えました
        break
    case .failure(let error):
        print(error)
    }
}

DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
    let top = IosDialogManager.shared.foregroundViewController()
    top?.presentingViewController?.dismiss(animated: true)
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareThenDismissFromOutside.webp" alt="Example_IosShareManager_ShareThenDismissFromOutside" width="400" />
</p>

<!-- id: two-shares-in-one-turn src: bf677bdf -->
### 同じターンでの 2 つの共有

共有シートが別の共有シートの上に表示されることはありません。共有が重なった場合は次のようになります。

- メインキューの同じターンで 2 つの共有を要求した場合: 1 つのシートが表示され、もう一方の共有はそのシートが表示し終わるまで（最大 10 秒）待ってから `presentationFailed` で終わります。どちらが表示されるかは決まっておらず、常に最初の呼び出しとは限りません。完了ハンドラーはそれぞれ 1 回だけ呼ばれます（1.x では、2 つのうち一方の完了ハンドラーが呼ばれませんでした）。
- フォアグラウンドが共有シート（ライブラリのものでもアプリ独自のものでも）のときに要求した共有は、`presentationFailed` で終わります。
- `.firstActiveScene` は待ちません。同じウィンドウでライブラリの共有シートがまだ表示途中のときに要求した共有は、すぐに `presentationFailed` で終わります。
- ライブラリの共有シートが表示し終わるまでに 10 秒より長くかかった場合（たとえばその間にアプリがバックグラウンドに移った場合）、それを待っている共有は `presentationFailed` で終わります。さらに、そのウィンドウでのライブラリのそれ以降の表示（共有と、`presenter` の API で表示するダイアログ）は、そのシートが表示し終わるか解放されるまで、すぐに `presentationFailed` で終わります。[スレッドと表示](#threads-and-presenting) で避けるよう説明した、UIKit が拒否したシートを保持するケースのあとも同じです。

```swift
for number in 1...2 {
    IosShareManager.shared.share(
        content: ShareContent(items: [.text("Share \(number) of two in one turn")]),
        presenter: .foreground
    ) { result in
        // 2 つのうち一方は .failure(.presentationFailed) で終わります
        print(number, result)
    }
}
```

<p align="center">
    <img src="/images/ios/share/Example_IosShareManager_ShareTwiceInOneTurn.webp" alt="Example_IosShareManager_ShareTwiceInOneTurn" width="400" />
</p>

<!-- id: not-verified src: 977e400c -->
## 確かめていないこと

次のことは、2.0.0 では確かめていません。アプリで試さずに当てにしないでください。

- 実機での「ファイル」への保存。実機にファイルが残るため、シミュレーターだけで確かめました。

<!-- id: c-abi src: 53b656f1 -->
## C ABI

- C から、そしてフレームワークの C の関数を呼べる言語から、同じ共有を使うための API です。Swift のコードは代わりに `IosShareManager` を呼び出します。
- `ios-native-toolkit-capi-{{lib.ios}}.xcframework`（フレームワーク `IosLibraryCApi`）には、C ABI とそのヘッダー `NativeToolkitC/*.h` が含まれます。C ABI は Swift の API を呼び出すため、アプリには同じリリースの両方の xcframework を組み込みます。必要な条件と追加の手順はマニュアルトップの [対応プラットフォーム: iOS](index.md#supported-platform-ios-device-arm64-simulator-arm64-x86-64) に、すべての機能に共通する規則は [C ABI](index.md#c-abi) にあります。
- どの種類のコンテンツも、1 つの関数 `ntk_share_content_async` で共有します。Swift の API と同じく、種類の混在したアイテムの配列を受け取り、結果をハンドルとして返します。
- どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。コールバックと、受け付けられた呼び出しの `release` はメインキューで実行され、メインスレッドで呼び出した場合に関数の中で実行されることはありません。それ以外のスレッドから呼び出した場合は、関数が戻る前にコールバックが届くことがあります。コールバックと要求の対応は `user_data` で取ってください。コールバックの中でブロックせず、コールバックの外に例外を出さないでください。
- `ntk_share_content_async` の `NTK_SHARE_ERROR_NONE` は、要求が受け付けられたことを表します。その後、コールバックが 1 回呼ばれ、続いて `release` が呼ばれます。それ以外の値は拒否を表します。コールバックは呼ばれず、`release` は呼び出し元のスレッドですでに実行されているため、`user_data` を自分で解放しないでください。`NULL` のコールバックは拒否されます。`release` は `NULL` でも構いません。
- ライブラリは要求（文字列、アイテム、除外するタイプ）を、呼び出しが戻る前にコピーします。文字列は NUL 終端の UTF-8 で、不正な UTF-8 は `NTK_SHARE_ERROR_INVALID_PARAMETER` で拒否されます。
- 0 で埋めて `struct_size` を設定した構造体は、すべてのフィールドが既定値です。`ntk_share_request` では、件名なし、プレビューのタイトルなし、除外なし（この場合 `excluded_activity_types` は `NULL` でも構いません）で、アイテムもないため、呼び出しは `NTK_SHARE_ERROR_EMPTY_CONTENT` で拒否されます。`items` と `item_count` を設定してください。`ntk_share_item` では `NULL` の `value` を持つ `NTK_SHARE_ITEM_TEXT` になり、これは `NTK_SHARE_ERROR_INVALID_PARAMETER` で拒否されます。どのアイテムにも `value` が必要です。予約フィールドは 0 にします。アイテムの配列の要素はすべて同じ `struct_size` を持ちます。
- 共有にはフォアグラウンドが必要です。C ABI は、Swift の `.foreground` と同じくフォアグラウンドのビューコントローラから表示します。バックグラウンドからの場合、コールバックには `NTK_SHARE_ERROR_NOT_FOREGROUND` が届きます。C ABI ではビューコントローラを選べません。アプリの複数のウィンドウを並べて表示している iPad では、どのウィンドウにシートが表示されるかは決まっていません。iPad では、シートは表示元のビューの中央を起点とするポップオーバーになります。
- 共有は取り消せません。取り消しの関数も `CANCELED` の値もありません。コールバックと `release`（そしてそれとともに `user_data`）は、シートが終わるまで保持されます。シートの表示中にホストがウィンドウやルートビューコントローラを置き換えた場合や、システムがシーンを切断してもシートが保持された場合は、それらが呼ばれないことがあり、`user_data` はリークします。
- 結果のハンドル（`ntk_share_result*`）は受け取った側のものです。受け取った側が、コールバックの中でもあとでも、どのスレッドからでも `ntk_share_result_free` で解放します。`ntk_share_result_activity_type` が返す文字列は、ハンドルを解放するまで有効です。`ntk_share_result_free(NULL)` は何もしません。
- iOS では、`ntk_last_system_code()` とコールバックの `system_code` は常に 0 です。

<!-- id: building src: 7ca70b1c -->
### ビルド

1. `ios-native-toolkit-{{lib.ios}}.xcframework` と `ios-native-toolkit-capi-{{lib.ios}}.xcframework` をアプリのターゲットに追加し、両方を "Embed & Sign" に設定します。
2. フレームワークからヘッダーを `#include <IosLibraryCApi/NativeToolkitC/Share.h>` でインクルードするか、`dist/{{release}}/ios/include` を Header Search Paths に追加して `#include <NativeToolkitC/Share.h>` と書きます。`Share.h` は `Common.h` を自分でインクルードします。

<!-- id: sharing-content src: ded2a2b2 -->
### コンテンツの共有

```c
static void NTK_CALL on_share_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                     ntk_share_result* result)
{
    /* メインスレッドで、受け付けられた呼び出しにつき 1 回だけ呼ばれます。error が NONE 以外なら result は NULL です。 */
    (void)user_data; (void)system_code;   /* iOS では system_code は常に 0 です */
    if (error == NTK_SHARE_ERROR_NONE) {
        if (ntk_share_result_completed(result)) {
            size_t size = 0;
            const char* activity = ntk_share_result_activity_type(result, &size);   /* 不明な場合は NULL です */
            (void)activity;
        } else {
            /* ユーザーがシートを閉じました。エラーではありません。 */
        }
        ntk_share_result_free(result);   /* ここでもあとでも、どのスレッドからでも構いません */
        return;
    }
    switch (error) {
    case NTK_SHARE_ERROR_NOT_FOREGROUND:    /* アプリがバックグラウンドにありました。何も表示されていません */
    case NTK_SHARE_ERROR_SHOW_FAILED:       /* シートは表示されませんでした */
        break;
    case NTK_SHARE_ERROR_INVALID_URI:
    case NTK_SHARE_ERROR_FILE_NOT_FOUND:
    case NTK_SHARE_ERROR_IMAGE_LOAD_FAILED: /* 共有できないアイテムがあります。何も表示されていません */
        break;
    case NTK_SHARE_ERROR_CANCELED_BY_SYSTEM: /* シートが結果なしで消えました */
    case NTK_SHARE_ERROR_ACTIVITY_FAILED:    /* 選ばれたアクティビティがエラーを報告しました */
        break;
    default:
        break;
    }
}

static void NTK_CALL on_share_release(void* user_data)
{
    /* 1 回だけ呼ばれます。メインスレッドでコールバックのあとに、または呼び出しが拒否された場合は
       呼び出し元のスレッドで呼ばれます。user_data はここで解放します。 */
    (void)user_data;
}

/* テキストと URL を 1 回の共有で。件名、プレビューのタイトル、除外するアクティビティ付きです。 */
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
    excluded[0] = "com.apple.UIKit.activity.PostToFacebook";

    /* 0 のフィールドは既定値です。件名なし、プレビューのタイトルなし、除外なしです。 */
    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;
    request.subject = "Sample Subject";      /* Swift と同じく、最初のアイテムに付けられます */
    request.preview_title = "Apple";
    request.excluded_activity_types = excluded;
    request.excluded_activity_type_count = 1;

    /* ライブラリは戻る前に要求をコピーします。items がスコープを外れても構いません。 */
    return ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
}

/* 画像とファイルを、フルパスで。 */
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

- アイテムの `value` は、テキスト、URL、またはフルパスです。空文字列は呼び出しの時点では拒否されません。空または空白だけのテキストは、Swift の API と同じくそのまま共有されます。URL やパスはライブラリが検証し、空のものも含めて、Swift の API と同じく `NTK_SHARE_ERROR_INVALID_URI`、`NTK_SHARE_ERROR_FILE_NOT_FOUND`、`NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` をコールバックで通知します。
- `item_count` が 0 の場合は `NTK_SHARE_ERROR_EMPTY_CONTENT` を返します。範囲外のアイテムの `kind`、`NULL` の `value`、0 以外の個数を伴う `NULL` の配列、`NULL` の除外タイプは `NTK_SHARE_ERROR_INVALID_PARAMETER` を返します。

<!-- id: one-share-sheet-at-a-time src: a2ec21e6 -->
### 共有シートは一度に 1 つ

[同じターンでの 2 つの共有](#two-shares-in-one-turn) の規則は C にも当てはまります。

- メインキューの同じターンで 2 回 `ntk_share_content_async` を呼び出した場合、一方がシートを表示し、もう一方はそのシートが表示し終わるまで（最大 10 秒）待ってから、コールバックに `NTK_SHARE_ERROR_SHOW_FAILED` が届きます。どちらが表示されるかは決まっておらず、複数の共有のコールバックの順序も保証されません。受け付けられた呼び出しには、それぞれコールバックと `release` が 1 回ずつ届きます。
- フォアグラウンドが共有シートのときの呼び出しには `NTK_SHARE_ERROR_SHOW_FAILED` が届きます。
- ホスト自身が表示したビューコントローラ（たとえばホスト独自の `UIActivityViewController`）がまだ表示中で、その `present` 呼び出しの完了ハンドラーが実行される前には、`ntk_share_content_async` を呼び出さないでください。UIKit がライブラリのシートの表示を拒否したうえでそれを保持することがあり、その場合、コールバックと `release` が呼ばれないことがあります。ホストの `present` の完了ハンドラーのあとで呼び出してください。
- 共有シートが表示し終わるまでに 10 秒より長くかかった場合、待っている呼び出しには `NTK_SHARE_ERROR_SHOW_FAILED` が届き、そのウィンドウでのそれ以降の共有にも、そのシートが表示し終わるか解放されるまで `NTK_SHARE_ERROR_SHOW_FAILED` が届きます。

<!-- id: error-values src: 14a3b3f3 -->
### エラー値

`ntk_share_error` です。0 から 5 は、iOS の C ABI のどの機能でも同じ意味です。欠けている番号（8、10 から 16）は、iOS では宣言されていません。

| コード | 名前 | 発生する場合 | 返し方 |
|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | 受け付けられました（戻り値）。シートが結果とともに終わりました（コールバック） | 両方 |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | `NULL` の要求やコールバック、不正な UTF-8、小さすぎるか 4096 を超える `struct_size`、0 以外の予約フィールド、サイズの異なるアイテム、範囲外のアイテムの `kind`、`NULL` の値 | 戻り値 |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | iOS では返されません | - |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | 構造体のうち、このバージョンが知らない部分に 0 以外の値があります | 戻り値 |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | C ABI が知らない `ShareError` のケースです。両方の xcframework が同じリリースである限り返されません | コールバック |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | iOS では返されません | - |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | アプリにフォアグラウンドのビューコントローラがありません。何も表示されていません | コールバック |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | `item_count` が 0 です | 戻り値 |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | `NTK_SHARE_ITEM_FILE` アイテムのファイルが存在しません | コールバック |
| 17 | `NTK_SHARE_ERROR_INVALID_URI` | `NTK_SHARE_ITEM_URL` アイテムが有効な `http`、`https`、`file` の URL ではありません | コールバック |
| 18 | `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` | `NTK_SHARE_ITEM_IMAGE_FILE` アイテムの画像を読み込めません | コールバック |
| 19 | `NTK_SHARE_ERROR_SHOW_FAILED` | シートが表示されませんでした。フォアグラウンドのビューコントローラが落ち着いていなかった、UIKit が拒否した、またはフォアグラウンドが共有シートだった場合です | コールバック |
| 20 | `NTK_SHARE_ERROR_CANCELED_BY_SYSTEM` | シートが結果なしで消えました。ライブラリの外から閉じられたか、シーンが切断されてシートが解放された場合です | コールバック |
| 21 | `NTK_SHARE_ERROR_ACTIVITY_FAILED` | 選ばれたアクティビティがエラーを報告しました。その domain と code は C には渡されません | コールバック |

iOS 27 では、ライブラリの外から閉じられたシートは 20 ではなく `NTK_SHARE_ERROR_NONE` で通知され、`ntk_share_result_completed` が 0 を返します。

`CANCELED` はありません。共有は取り消せず、ユーザーがシートを閉じた場合は `NTK_SHARE_ERROR_NONE` で、`ntk_share_result_completed` が 0 を返します。

| Swift API | C ABI |
|---|---|
| `share(content:presenter:completion:)`（`.foreground`） | `ntk_share_content_async`（`ntk_share_request`） |
| `ShareItem` の `.text` / `.url` / `.imageFile(path:)` / `.file(path:)` | `ntk_share_item`（`NTK_SHARE_ITEM_TEXT` / `_URL` / `_IMAGE_FILE` / `_FILE`） |
| `ShareContent.subject` / `previewTitle` / `excludedActivityTypes` | `subject` / `preview_title` / `excluded_activity_types` と `excluded_activity_type_count` |
| `ShareResult.completed` / `activityType` | `ntk_share_result_completed` / `ntk_share_result_activity_type`。そのあと `ntk_share_result_free` |
| `ShareError` | `ntk_share_error`: `noRootViewController` と `notForeground` は 6、`noValidItems` は 7、`fileNotFound` は 9、`invalidURL` は 17、`imageLoadFailed` は 18、`presentationFailed` は 19、`dismissedBySystem` は 20、`activityFailed` は 21 |
| `PresenterSelection` | ありません。C ABI は常にフォアグラウンドから表示します |
