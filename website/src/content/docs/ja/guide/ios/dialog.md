---
title: "ダイアログ機能 (iOS)"
sidebar:
  label: "ダイアログ機能"
  order: 11
translation:
  intro: "b34d0e61"
---

iOS ライブラリは、ダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift API | `IosDialogManager` | `IosLibrary` | `ios-native-toolkit-{{lib.ios}}.xcframework` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `ios-native-toolkit-capi-{{lib.ios}}.xcframework`（`ios-native-toolkit-{{lib.ios}}.xcframework` と一緒に埋め込みます） |

- ライブラリには iOS 18.0 以降が必要です。Swift API を使うアプリは Xcode 26.3 以降でビルドします。
- 出せるのは、アラート、確認、ディストラクティブなダイアログ、アクションシート、テキスト入力、ログインのダイアログです。アラートは外側をタップしても閉じないため、「利用者が閉じた」という応答はありません。
- 1.x のライブラリ向けに書いたコードは更新が必要です。[iOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md) を参照してください。ダイアログについては、`show...` メソッドの名前、引数、既定値は変わりませんが、次の点が変わりました。
  - コールバックは `@MainActor @Sendable` で、メインスレッドで呼ばれます。
  - 失敗は `completion` だけで報告されます。`showLoginDialog` が `isSuccess == false` で `onLogin` を呼ぶことはなくなりました。UIKit が表示を拒んだ場合は、`completion(false, "Failed to present the dialog")` が 1 回呼ばれます。
  - `getRootViewController()` は `@MainActor` です。同期的な nonisolated のコンテキストからは呼び出せません。
  - 2.0.0 で追加されたもの: リクエストごとに 1 つの結果を報告する `show(_:presenter:requestBox:completion:)` とその `async` 版、`cancel(_:)`、`foregroundViewController()`、そして `DialogRequest`、`DialogAnswer`、`DialogInput`、`DialogError`、`PresenterSelection`、`RequestBox` の各型です。

<!-- id: iosdialogmanager src: e01b669a -->
## IosDialogManager

- `IosDialogManager.shared` は、プロセス全体で 1 つのインスタンスです。`getRootViewController()` と `foregroundViewController()` 以外のメソッドは、どのスレッドからでも呼び出せます。この 2 つは UIKit の状態を読むため、`@MainActor` です。
- ダイアログは `show(_:presenter:requestBox:completion:)` か、その `async` 版で表示します。`DialogRequest` を受け取り、1 つの `Result<DialogAnswer, DialogError>` を報告します。押されたボタンか、ボタンが押されないままリクエストが終わった理由のどちらかです。キャンセルでき、どのビューコントローラーから表示するかも指定できます。
- `showActionSheet(...)` は iPad のポップオーバーが指す位置を選べ、`showDialog(...)` は独自の `UIAlertAction` を受け取ります。どちらも 1.x の形です。ボタンのコールバックが押されたボタンを報告し、`completion` がダイアログを表示できたかどうかを報告します。
- `showAlert`、`showConfirmDialog`、`showDestructiveDialog`、`showTextInputDialog`、`showLoginDialog` は 2.1.0 で非推奨になりました。引き続き動作しますが、今後のメジャーバージョンで削除されます。代わりに `show` を `.alert`、`.confirm`、`.destructive`、`.textInput`、`.login` で使用してください。報告の内容は異なります。以前のメソッドの `completion` はダイアログを表示できたかどうかを知らせますが、`show` はリクエストが終わったときに 1 回だけ報告します。押されたボタンか、表示できなかった場合や押されないまま閉じた場合の `DialogError` です。
- どのコールバックもメインスレッドで最大 1 回呼ばれ、ダイアログを表示した呼び出しの中で呼ばれることはありません。その呼び出しをメインスレッドから行った場合も同じです。コールバックの型は `@MainActor @Sendable` のため、SwiftUI のビューの中で書いたクロージャーからビューの状態を直接使えます。
- ダイアログの表示には、前面にあるウィンドウシーンが必要です。ライブラリは表示中のダイアログを弱参照で保持し、リクエストが終わるとコールバックを手放します。大きなオブジェクトをクロージャーで強参照しないようにしてください。
- 指定しなかった文言は、端末の言語にかかわらず英語です。ボタン（`OK`、`Cancel`、`Delete`、`Login`）と、ログインの入力欄のヒント（`Username`、`Password`）が該当します。ライブラリは翻訳を持ちません。アプリの String Catalog などから、利用者の言語の文言を渡してください。

`show...` メソッドは次のように報告します。

| コールバック | 呼ばれる場面 |
|---|---|
| ボタンのコールバック（`onButton`、`onConfirm`、`onCancel`、`onDestructive`、`onAction`、`onLogin`） | 利用者がそのボタンを押した場合です。ボタンのテキスト（入力ダイアログとログインダイアログでは入力された内容も）、`isSuccess == true`、`errorMessage == nil` を受け取ります |
| `completion(true, nil)` | UIKit がダイアログを表示した場合です |
| `completion(false, "Failed to get root view controller")` | 表示元のビューコントローラーが見つからなかった場合です |
| `completion(false, "Failed to present the dialog")` | UIKit が表示を拒んだ場合です。例えば、共有を要求した直後で、共有シートがまだ現れ始めていないときに要求した場合です |

- ボタンが押されないままダイアログが消えた場合（ほかのコードが閉じた、またはシーンが切断された）は、どれも呼ばれません。`show...` メソッドにはこの場合の結果がありません。`show(_:presenter:requestBox:completion:)` は `DialogError.dismissedBySystem` として報告します。
- `show...` メソッドは、最初の `foregroundActive` のシーンのキーウィンドウで最も上にあるビューコントローラーから表示し、待ちません。別のダイアログや共有シートが現れる途中で要求したダイアログは、それが現れ終わった後に、その上に表示されます。共有を要求した直後で、シートがまだ現れ始めていないときに要求したダイアログは、`"Failed to present the dialog"` で失敗します。失敗させずに待たせるには、`show(_:presenter:requestBox:completion:)` を `presenter: .foreground` で使用してください（[表示元のビューコントローラーを選ぶ](#choosing-the-view-controller) を参照）。

<!-- id: basic-dialog src: 39c7df44 -->
### 基本ダイアログ

- メッセージとボタン 1 つを表示します。

```swift
import IosLibrary

Task {
    do {
        let answer = try await IosDialogManager.shared.show(.alert(
            // タイトルを設定します。nil の場合、タイトルは表示されません。
            title: "Hello from iOS",
            // メッセージを設定します。nil の場合、メッセージは表示されません。
            message: "This is a native iOS dialog!",
            // ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
            buttonTitle: "OK"
        ))
        // answer.button は .primary、answer.title はボタンのテキスト（"OK"）です。
    } catch {
        // ダイアログを表示できなかったか、ボタンが押されないまま閉じました。DialogError です
        // （「1 つのリクエストに 1 つの結果」を参照）。
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowAlert.webp" alt="Example_IosDialogManager_ShowAlert" width="400" />
</p>

<!-- id: confirmation-dialog src: aea55388 -->
### 確認ダイアログ

- メッセージと、確認ボタン・キャンセルボタンを表示します。

```swift
import IosLibrary

Task {
    do {
        let answer = try await IosDialogManager.shared.show(.confirm(
            // タイトルを設定します。nil の場合、タイトルは表示されません。
            title: "Confirm Action",
            // メッセージを設定します。nil の場合、メッセージは表示されません。
            message: "Are you sure you want to proceed?",
            // 確認ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
            confirmTitle: "Yes",
            // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
            cancelTitle: "No"
        ))
        // answer.button は .primary（"Yes"）か .cancel（"No"）です。
    } catch {
        // ダイアログを表示できなかったか、ボタンが押されないまま閉じました。DialogError です
        // （「1 つのリクエストに 1 つの結果」を参照）。
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowConfirmDialog.webp" alt="Example_IosDialogManager_ShowConfirmDialog" width="400" />
</p>

<!-- id: destructive-dialog src: f8079a94 -->
### ディストラクティブなダイアログ

- メッセージと、赤で表示されるディストラクティブなボタン・キャンセルボタンを表示します。iOS だけの機能です。

```swift
import IosLibrary

Task {
    do {
        let answer = try await IosDialogManager.shared.show(.destructive(
            // タイトルを設定します。nil の場合、タイトルは表示されません。
            title: "Delete File",
            // メッセージを設定します。nil の場合、メッセージは表示されません。
            message: "This action cannot be undone. Are you sure?",
            // ディストラクティブなボタンのテキストを設定します。未設定の場合、"Delete" が使用されます。
            destructiveTitle: "Delete",
            // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
            cancelTitle: "Cancel"
        ))
        // answer.button は .destructive（"Delete"）か .cancel（"Cancel"）です。
    } catch {
        // ダイアログを表示できなかったか、ボタンが押されないまま閉じました。DialogError です
        // （「1 つのリクエストに 1 つの結果」を参照）。
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowDestructiveDialog.webp" alt="Example_IosDialogManager_ShowDestructiveDialog" width="400" />
</p>

<!-- id: action-sheet src: 8ce66b78 -->
### アクションシート

- 選択肢の一覧とキャンセルボタンを表示します。iOS だけの機能です。
- iPad では、アクションシートは `sourceView` の中に固定されたポップオーバーになります。`sourceRect` は、ポップオーバーが指す `sourceView` 内の矩形です。`nil` の場合は `sourceView` の境界全体が使われます。`sourceView` が大きい場合（例えば画面全体）は、ポップオーバーの置き場所がなく、選択肢のないまま表示されます。サンプルが中心の点を渡しているように、小さな矩形を渡してください。
- iPad と、iOS 26 の iPhone では、アクションシートの外側をタップするとキャンセルボタンを選んだことになります。`onAction` は `cancelTitle` を受け取ります。
- `getRootViewController()` は `@MainActor` です。SwiftUI のボタンのアクションはメインアクターで実行されるため、直接呼び出せます。

```swift
import IosLibrary
import UIKit

if let rootVC = IosDialogManager.shared.getRootViewController() {
    IosDialogManager.shared.showActionSheet(
        // タイトルを設定します。未設定の場合、タイトルは表示されません。
        title: "Please select",
        // メッセージを設定します。未設定の場合、メッセージは表示されません。
        message: "Please choose an option",
        // 選択肢を設定します。必須項目です。
        options: ["Camera", "Photo Library", "Documents"],
        // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
        cancelTitle: "Cancel",
        // iPad のポップオーバーを固定するビューを設定します。必須項目です。
        sourceView: rootVC.view,
        // 中心の点です。ビュー全体（nil）では、iPad のポップオーバーに選択肢を置く場所がありません。
        sourceRect: CGRect(x: rootVC.view.bounds.midX, y: rootVC.view.bounds.midY, width: 0, height: 0),
        // アニメーションで表示するかを設定します。未設定の場合、true が使用されます。
        animated: true,
        // 選択肢またはキャンセルボタンが選ばれたときに呼ばれます。
        onAction: { action, isSuccess, errorMessage in
            // action: 選ばれた選択肢（"Camera" など）、またはキャンセルボタンの場合は "Cancel" です。
        },
        // アクションシートを表示できたとき、またはできなかったときに 1 回呼ばれます。
        completion: { isSuccess, errorMessage in
            // isSuccess: アクションシートが表示されると true です。
            // errorMessage: 成功の場合は nil、それ以外は "Failed to get root view controller"
            // または "Failed to present the dialog" です。
        }
    )
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowActionSheet.webp" alt="Example_IosDialogManager_ShowActionSheet" width="400" />
</p>

<!-- id: text-input-dialog src: def1a9da -->
### 入力ダイアログ

- メッセージとテキストフィールド 1 つを表示します。

```swift
import IosLibrary

Task {
    do {
        let answer = try await IosDialogManager.shared.show(.textInput(
            // タイトルを設定します。nil の場合、タイトルは表示されません。
            title: "Enter Name",
            // メッセージを設定します。nil の場合、メッセージは表示されません。
            message: "Please enter your name",
            // プレースホルダーを設定します。未設定の場合、プレースホルダーは表示されません。
            placeholder: "Your name here",
            // 確認ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
            confirmTitle: "OK",
            // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
            cancelTitle: "Cancel",
            // フィールドが空のときも確認ボタンを有効にするかを設定します。未設定の場合、true が使用されます。
            enableConfirmWhenEmpty: false
        ))
        // answer.button は .primary（"OK"）か .cancel（"Cancel"）です。.cancel の場合、入力は nil です。
        if case .text(let text)? = answer.input {
            // 利用者が入力した内容です。ログにはテキストではなく長さを出してください。
            _ = text.utf8.count
        }
    } catch {
        // ダイアログを表示できなかったか、ボタンが押されないまま閉じました。DialogError です
        // （「1 つのリクエストに 1 つの結果」を参照）。
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowTextInputDialog.webp" alt="Example_IosDialogManager_ShowTextInputDialog" width="400" />
</p>

<!-- id: login-dialog src: 35312201 -->
### ログインダイアログ

- メッセージと、ユーザー名のフィールド・パスワードのフィールド（セキュア入力）を表示します。

```swift
import IosLibrary

Task {
    do {
        let answer = try await IosDialogManager.shared.show(.login(
            // タイトルを設定します。nil の場合、タイトルは表示されません。
            title: "Login Required",
            // メッセージを設定します。nil の場合、メッセージは表示されません。
            message: "Please enter your credentials",
            // ユーザー名のプレースホルダーを設定します。未設定の場合、"Username" が使用されます。
            usernamePlaceholder: "Username",
            // パスワードのプレースホルダーを設定します。未設定の場合、"Password" が使用されます。
            passwordPlaceholder: "Password",
            // ログインボタンのテキストを設定します。未設定の場合、"Login" が使用されます。
            loginTitle: "Login",
            // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
            cancelTitle: "Cancel",
            // フィールドが空のときもログインボタンを有効にするかを設定します。未設定の場合、true が使用されます。
            enableLoginWhenEmpty: false
        ))
        // answer.button は .primary（"Login"）か .cancel（"Cancel"）です。.cancel の場合、入力は nil です。
        if case .login(let username, let password)? = answer.input {
            // 利用者が入力した内容です。パスワードは決してログに出さないでください。
            _ = (username, password)
        }
    } catch {
        // ダイアログを表示できなかったか、ボタンが押されないまま閉じました。DialogError です
        // （「1 つのリクエストに 1 つの結果」を参照）。
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowLoginDialog.webp" alt="Example_IosDialogManager_ShowLoginDialog" width="400" />
</p>

<!-- id: one-request-one-result src: aca2159a -->
### 1 つのリクエストに 1 つの結果

- `show(_:presenter:requestBox:completion:)` は 1 つの `DialogRequest` を表示し、`completion` をメインスレッドでちょうど 1 回、`Result<DialogAnswer, DialogError>` を渡して呼びます。戻り値はそのリクエストの `RequestBox` で、`cancel(_:)` に渡します。
- completion のない `show(_:presenter:)` は `async throws` です。`DialogAnswer` を返し、`DialogError` をスローします。タスクがキャンセルされるとリクエストもキャンセルされ、呼び出しは `CancellationError` をスローします（それより前にボタンが押されていた場合を除きます）。
- リクエストの既定値は `show...` メソッドと同じです。タイトル、メッセージ、プレースホルダーに `nil` を渡すと、それぞれ表示されません。

| リクエスト（`DialogRequest`） | ボタン（`DialogAnswer.Button`） | `DialogAnswer.input` |
|---|---|---|
| `.alert(title:message:buttonTitle:)` | `.primary` | `nil` |
| `.confirm(title:message:confirmTitle:cancelTitle:)` | `.primary`, `.cancel` | `nil` |
| `.destructive(title:message:destructiveTitle:cancelTitle:)` | `.destructive`, `.cancel` | `nil` |
| `.actionSheet(title:message:options:cancelTitle:)` | `.option(index:)`, `.cancel` | `nil` |
| `.textInput(title:message:placeholder:confirmTitle:cancelTitle:enableConfirmWhenEmpty:)` | `.primary`, `.cancel` | `.primary` では `.text(text)`, `.cancel` では `nil` |
| `.login(title:message:usernamePlaceholder:passwordPlaceholder:loginTitle:cancelTitle:enableLoginWhenEmpty:)` | `.primary`, `.cancel` | `.primary` では `.login(username:password:)`, `.cancel` では `nil` |

- `DialogAnswer.title` は、押されたボタンのテキストで、リクエストで指定したとおりです（`.option(index:)` では選択肢のテキストです）。`.option(index:)` は `options` 内のインデックスです。
- `DialogInput` の `description` は、入力された内容の長さだけを示します（`text(length: 5)`）。そのため、応答を出力しても利用者の入力はログに残りません。
- `show` で表示したアクションシートは、iPad では、表示元のビューコントローラーのビューの中心に固定されます。固定する位置を選ぶには `showActionSheet` を使用してください。
- `DialogAnswer.Button`、`DialogInput`、`DialogError` には、今後のバージョンでケースが増えることがあります。サンプルと同じように、switch では `@unknown default` の分岐を書いてください。

```swift
import IosLibrary

// 6 種類のリクエストです。テキストはサンプルのものです。
let alert: DialogRequest = .alert(title: "Request Alert", message: "Shown by show(_:presenter:)")
let confirm: DialogRequest = .confirm(title: "Request Confirm", message: "Proceed?", confirmTitle: "Yes", cancelTitle: "No")
let destructive: DialogRequest = .destructive(title: "Request Delete", message: "This cannot be undone.")
let actionSheet: DialogRequest = .actionSheet(title: "Request Sheet", message: "Choose a color", options: ["Red", "Green", "Blue"])
let textInput: DialogRequest = .textInput(title: "Request Name", message: "Enter your name", placeholder: "Your name here",
                                          enableConfirmWhenEmpty: false)
let login: DialogRequest = .login(title: "Request Login", message: "Enter your credentials", enableLoginWhenEmpty: false)

Task {
    do {
        let answer = try await IosDialogManager.shared.show(confirm, presenter: .foreground)
        switch answer.button {
        case .primary:
            // 確認ボタン（"Yes"）です。.textInput と .login では、answer.input に入力された内容があります。
            break
        case .cancel:
            // キャンセルボタン（"No"）です。
            break
        case .destructive:
            break
        case .option(let index):
            // options の index 番目の選択肢です。
            _ = index
        @unknown default:
            break
        }
        if case .text(let text)? = answer.input {
            // 利用者が入力ダイアログに入力した内容です。ログにはテキストではなく長さを出してください。
            _ = text.utf8.count
        }
        if case .login(let username, let password)? = answer.input {
            // パスワードは決してログに出さないでください。
            _ = (username, password)
        }
    } catch let error as DialogError {
        // .notForeground、.presentationFailed、.dismissedBySystem のいずれかです（下の表を参照）。
        print(error)
    } catch {
        // CancellationError: タスクがキャンセルされ、ダイアログは閉じられました。
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowRequestConfirm.webp" alt="Example_IosDialogManager_ShowRequestConfirm" width="400" />
</p>

次の場合、リクエストは応答がないまま終わります。

| `DialogError` | 返る場面 |
|---|---|
| `.canceled` | `cancel(_:)` がリクエストを終わらせた場合です。`async` 版は代わりに `CancellationError` をスローします |
| `.notForeground` | 表示元のビューコントローラーが見つからなかった場合です。アプリの前面にウィンドウシーンがないか、`.viewController(_:)` のクロージャーが `nil` を返しました |
| `.presentationFailed` | 1 回待った後も表示元のビューコントローラーが遷移中だった、UIKit が表示を拒んだか 10 秒以内にダイアログを表示しなかった、または同じウィンドウでこのライブラリの共有シートが 10 秒以内に表示を終えなかった場合です |
| `.dismissedBySystem` | ボタンが押されないままダイアログが消えた場合です。ほかのコードが閉じたか、シーンが切断されてダイアログが解放されました |
| `.invalidRequest` | 渡した `RequestBox` が、すでに別のリクエストで使われている場合です。最初のリクエストには影響しません |

- ダイアログの表示中にアプリがウィンドウ、そのルートビューコントローラー、またはシーンを置き換えた場合や、表示されたアラートを保持し続けた場合は、結果が届く保証はありません。ダイアログのシーンが切断されてもダイアログが解放されない場合も同じです。その場合は、リクエストをキャンセルして結果を受け取ってください。
- `DialogError` の `errorDescription` は、ログ用の固定の英文です。そのまま利用者に見せないでください。

<!-- id: choosing-the-view-controller src: 2ee3087e -->
### 表示元のビューコントローラーを選ぶ

- `presenter` は、ダイアログをどのビューコントローラーから表示するかを決めます。型は `PresenterSelection` です。

| `presenter` | ビューコントローラー | 待機 |
|---|---|---|
| `.firstActiveScene`（既定値） | 最初の `foregroundActive` のシーンのキーウィンドウで、最も上に表示されているビューコントローラーです。`show...` メソッドは常にこれを使用します | 待ちません。別のダイアログか共有シートが現れる途中に要求したダイアログは、それが現れ終わってから、その上に表示されます。共有の直後で、シートがまだ現れ始めていないときに要求したダイアログは、`.presentationFailed` で終わります |
| `.foreground` | `foregroundActive` または `foregroundInactive` のシーンのキーウィンドウで、閉じる途中ではない最も上のビューコントローラーです（`foregroundInactive` は、起動直後や、アプリの上にコントロールセンターを引き出している間です） | そのビューコントローラーが遷移中の場合、リクエストは遷移の終わりを 1 回待ちます。続けて行った 2 つのリクエストはどちらも表示され、2 つ目は 1 つ目の上に表示されます |
| `.viewController(_:)` | クロージャーが返すビューコントローラーです。クロージャーは、ダイアログを表示する直前にメインスレッドで 1 回呼ばれます | `.foreground` と同じです |

- アプリのウィンドウを 2 つ並べて表示している iPad では、両方のシーンが `foregroundActive` になることがあり、`.firstActiveScene` と `.foreground` は利用者が見ていないほうのウィンドウを選ぶ場合があります。その場合は `.viewController(_:)` でビューコントローラーを渡してください。
- `foregroundViewController()` は `.foreground` が選ぶビューコントローラーを、`getRootViewController()` は `.firstActiveScene` が選ぶビューコントローラーを返します。どちらも `@MainActor` です。

サンプルは、メインキューの同じ周回で `.foreground` を指定して 2 つのアラートを表示します。2 つ目は 1 つ目の上に表示されます。

```swift
import IosLibrary

for (title, button) in [("First", "First OK"), ("Second", "Second OK")] {
    IosDialogManager.shared.show(.alert(title: title, message: nil, buttonTitle: button),
                                 presenter: .foreground) { result in
        switch result {
        case .success(let answer):
            // answer.title は "First OK" または "Second OK" です。
            print(answer.button)
        case .failure(let error):
            print(error)
        }
    }
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowTwoInOneTurn.webp" alt="Example_IosDialogManager_ShowTwoInOneTurn" width="400" />
</p>

独自のビューコントローラーでは、そのビューコントローラーを渡し、弱参照でキャプチャします。

```swift
import IosLibrary
import UIKit

final class SettingsViewController: UIViewController {
    func confirmReset() {
        IosDialogManager.shared.show(.confirm(title: "Confirm Action", message: "Are you sure you want to proceed?"),
                                     presenter: .viewController { [weak self] in self }) { result in
            if case .success(let answer) = result, answer.button == .primary {
                // 利用者が "OK" を押しました。
            }
        }
    }
}
```

<!-- id: canceling-a-dialog src: a2c71422 -->
### ダイアログをキャンセルする

- `cancel(_:)` は、`show(_:presenter:requestBox:completion:)` が返したボックスを受け取ります。リクエストはすぐに `.failure(.canceled)` で終わり（completion はその後メインスレッドで呼ばれます）、ダイアログは閉じられます。すでに終わったリクエストは変わりません。
- `cancel(_:)` はどのスレッドからでも呼び出せ、待ちません。
- ダイアログの上に別のビューコントローラーが表示されている場合、ダイアログは閉じられません（閉じると、その上のビューコントローラーも閉じてしまうためです）。ダイアログはそのビューコントローラーが消えるまで残り、その後はボタンを押しても何も起きません。リクエストは、すでに `.canceled` で終わっています。
- リクエストを開始する前にボックスを持っておくには、`RequestBox()` で作成して `requestBox` に渡します。リクエストの開始前にキャンセルされたボックスを渡すと、リクエストは何も表示せずにすぐ `.canceled` で終わります。ボックスは 1 つのリクエストのものです。2 つ目のリクエストに渡すと、そのリクエストは `.invalidRequest` で終わります。
- `async` 版では、代わりに `Task` をキャンセルします。`CancellationError` がスローされます。

```swift
import IosLibrary

let box = IosDialogManager.shared.show(.alert(title: "Cancel Me", message: "Cancelled after 3 seconds"),
                                       presenter: .foreground) { result in
    // ボタンが押される前に cancel(_:) が呼ばれた場合は .failure(.canceled) です。
    print(result)
}

// 3 秒後にダイアログを閉じます。
DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
    IosDialogManager.shared.cancel(box)
}
```

<p align="center">
    <img src="/images/ios/dialog/Example_IosDialogManager_ShowThenCancel.webp" alt="Example_IosDialogManager_ShowThenCancel" width="400" />
</p>

<!-- id: not-verified src: b852fff3 -->
## 確かめていないこと

次のことは、2.0.0 では確かめていません。アプリで試さずに当てにしないでください。

- Associated Domains を設定したアプリで、iOS がパスワードの保存や入力を提案するか。設定していないサンプルアプリでは、iPhone の iOS 18.7.12 はどちらも提案しませんでした。

<!-- id: c-abi src: 0f4cb201 -->
## C ABI

- 同じダイアログを、C と、C の関数を呼べる言語（C#、Dart、Rust など）から使うための API です。Swift のアプリは、代わりに `IosDialogManager` を呼び出してください。
- `ios-native-toolkit-capi-{{lib.ios}}.xcframework` と `ios-native-toolkit-{{lib.ios}}.xcframework` を、どちらも **Embed & Sign** で、同じバージョンのものを埋め込みます。C ABI は Swift API を呼び出すためです。`<IosLibraryCApi/NativeToolkitC/Dialog.h>` を include するか、`dist/{{release}}/ios/include` をヘッダー検索パスに加えて `<NativeToolkitC/Dialog.h>` を include します。必要な条件と追加の手順はマニュアルトップの [対応プラットフォーム: iOS](index.md#supported-platform-ios-device-arm64-simulator-arm64-x86-64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.md#c-abi) にあります。
- ヘッダーは素の C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。文字列は NUL 終端の UTF-8 で、厳密に検査されます。不正な UTF-8 は拒否されます。タイトル、メッセージ、`placeholder` が `NULL` の場合は表示されません。それ以外のテキストが `NULL` の場合は Swift の既定値（`"OK"`、`"Cancel"`、`"Delete"`、`"Username"`、`"Password"`、`"Login"`）が使われます。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値で、`reserved` フィールドは 0 のままにする必要があります。既定値を 0 に保つため、2 つのフラグは Swift API と名前の向きが逆になっています。`confirm_disabled_when_empty` は `enableConfirmWhenEmpty` の逆、`login_disabled_when_empty` は `enableLoginWhenEmpty` の逆です。真偽値は `int32_t` です。
- C ABI は非同期のみです。どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。戻り値は、リクエストが受け付けられたかどうかだけを示します。呼び出しの時点で拒否された場合、コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。
- 受け付けられたリクエストはメインスレッド（メインキュー）でちょうど 1 回完了し、その後に `release` がちょうど 1 回呼ばれます。どちらも、リクエストを開始した呼び出しの中では実行されません。メインスレッド以外から呼び出した場合は、その呼び出しが戻る前、`out_request_id` が見えるようになる前に完了が届くことがあるため、完了とリクエストは `user_data` で対応付けてください。
- ダイアログの表示には、前面にあるウィンドウシーン（キーウィンドウを持つ `foregroundActive` または `foregroundInactive`）が必要です。アプリがバックグラウンドにあるときに呼び出すと、リクエストは `NTK_DIALOG_ERROR_NOT_FOREGROUND` で完了します。C ABI は Swift API の `.foreground` と同じく前面のビューコントローラーから表示するため、別のダイアログが表示される途中で行ったリクエストは、その表示を待ってから上に表示されます。
- アプリのウィンドウを複数並べて表示している iPad では、ダイアログがどのウィンドウに表示されるかは決まっていません。C ABI にはビューコントローラーを渡す方法がありません。Swift API の `.viewController(_:)` にはあります。iPad のアクションシートは、表示元のビューの中心に固定されたポップオーバーで、C ABI では別の位置を選べません。
- コールバックに渡される `ntk_dialog_result` は受け取った側が所有し、コールバックの中またはその後に、どのスレッドからでも `ntk_dialog_result_free` で解放します。エラーが `NTK_DIALOG_ERROR_NONE` でない場合は `NULL` です。結果を読む関数は結果の中を指すポインターを返し、それは結果を解放するまで有効です。`out_size` は `NULL` で構いません。`ntk_dialog_result_free(NULL)` は何もしません。iOS では、`system_code` と `ntk_last_system_code()` は常に 0 です。
- リクエスト ID は `uint64_t` で、再利用されません。`ntk_dialog_cancel` はどのスレッドからでも ID を受け取り、待たずに `NTK_DIALOG_ERROR_NONE` を返します。不明な ID やすでに完了したリクエストは無視します。別の画面に覆われたダイアログはその画面が消えるまで残りますが（その後はボタンを押しても何も起きません）、リクエストは `NTK_DIALOG_ERROR_CANCELED` で完了します。
- ダイアログの表示中にアプリがウィンドウやルートビューコントローラーを置き換えた場合や、システムがシーンを切断してもダイアログが解放されない場合は、コールバックと `release` が届かないことがあります。その場合は `ntk_dialog_cancel` でリクエストを終わらせます。
- コールバックでメインスレッドを長くブロックしたり、例外（C++、Objective-C、Rust の panic、C# の例外）を外に漏らしたりしないでください。
- 「利用者が閉じた」という応答はありません。アクションシートの外側のタップ（iPad と、iOS 26 の iPhone）はキャンセルボタン、つまり `NTK_DIALOG_BUTTON_NEGATIVE` です。ほかのコードが閉じたダイアログは `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` で完了します。

<!-- id: alert-confirmation-and-destructive-dialogs src: 7d3d0def -->
### アラート、確認、ディストラクティブなダイアログ

`ntk_dialog_result_button` は押されたボタンを示し、`ntk_dialog_result_button_text` はそのテキストを返します。ボタンの値は今後のバージョンで増えることがあるため、`default` の分岐を書いてください。

```c
static void NTK_CALL on_dialog_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                      uint32_t system_code, ntk_dialog_result* result)
{
    /* メインスレッドで、受け付けたリクエストごとに 1 回呼ばれます。iOS では system_code は常に 0 です。 */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result は NULL です。ntk_dialog_cancel の後は CANCELED、ほかのコードがダイアログを
           閉じた場合は CANCELED_BY_SYSTEM、前面にシーンがなかった場合は NOT_FOREGROUND、
           ダイアログを表示できなかった場合は SHOW_FAILED です。 */
        return;
    }
    size_t size = 0;
    const char* label = ntk_dialog_result_button_text(result, &size);   /* "OK"、"Yes"、"Delete" など */
    switch (ntk_dialog_result_button(result)) {
    case NTK_DIALOG_BUTTON_POSITIVE:      /* アラートのボタン、または確認ボタン */
        break;
    case NTK_DIALOG_BUTTON_NEGATIVE:      /* キャンセルボタン */
        break;
    case NTK_DIALOG_BUTTON_DESTRUCTIVE:   /* ディストラクティブなボタン */
        break;
    default:
        break;
    }
    (void)label;
    /* 結果は受け取った側のものです。ここで解放するか、後でどのスレッドからでも解放します。 */
    ntk_dialog_result_free(result);
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* ちょうど 1 回呼ばれます。完了の後にメインスレッドで呼ばれるか、呼び出しが拒否された
       場合は、その呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。 */
    (void)user_data;
}

/* --- 基本ダイアログ ------------------------------------------------- */
ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from iOS";                   /* NULL の場合: タイトルなし */
alert.message = "This is a native iOS dialog!";   /* NULL の場合: メッセージなし */
alert.button_text = "OK";                         /* NULL の場合: "OK" */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_dialog_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* 拒否されました。コールバックは呼ばれず、release_user_data はすでに実行されています。 */
    return;
}

/* 後で、どのスレッドからでも: ダイアログが閉じ、NTK_DIALOG_ERROR_CANCELED で
   完了します。完了済みの ID や不明な ID では何も起きません。 */
ntk_dialog_cancel(request_id);

/* --- 確認ダイアログ ------------------------------------------------- */
ntk_dialog_confirm_request confirm;
memset(&confirm, 0, sizeof(confirm));
confirm.struct_size = (uint32_t)sizeof(confirm);
confirm.title = "Confirm Action";
confirm.message = "Are you sure you want to proceed?";
confirm.confirm_text = "Yes";                     /* NULL の場合: "OK" */
confirm.cancel_text = "No";                       /* NULL の場合: "Cancel" */

/* out_request_id は NULL で構いません。その場合、リクエストはキャンセルできません。 */
error = ntk_dialog_show_confirm_async(&confirm, &on_dialog_result, NULL, &release_user_data, NULL);

/* --- ディストラクティブなダイアログ --------------------------------- */
ntk_dialog_destructive_request destructive;
memset(&destructive, 0, sizeof(destructive));
destructive.struct_size = (uint32_t)sizeof(destructive);
destructive.title = "Delete File";
destructive.message = "This action cannot be undone. Are you sure?";
destructive.destructive_text = "Delete";          /* NULL の場合: "Delete" */
destructive.cancel_text = "Cancel";               /* NULL の場合: "Cancel" */

/* 解放するものがない場合、user_data と release は NULL で構いません。 */
error = ntk_dialog_show_destructive_async(&destructive, &on_dialog_result, NULL, NULL, NULL);
```

<!-- id: action-sheets src: bfccaa5e -->
### アクションシート

`ntk_dialog_result_option_index` は選ばれた選択肢の 0 から始まるインデックスで、ほかのボタンでは -1 です。`option_count` は 0 でも構わず、その場合はキャンセルボタンだけになります。個数が 0 でない場合、`options` を `NULL` にすることはできず、どの選択肢も `NULL` にはできません。

```c
static void NTK_CALL on_action_sheet(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_OPTION) {
        int64_t index = ntk_dialog_result_option_index(result);          /* "Camera" では 0 */
        const char* option = ntk_dialog_result_button_text(result, NULL);
        (void)index; (void)option;
    } else {
        /* NTK_DIALOG_BUTTON_NEGATIVE: キャンセルボタン、またはアクションシートの外側のタップです。 */
    }
    ntk_dialog_result_free(result);
}

const char* const options[] = { "Camera", "Photo Library", "Documents" };

ntk_dialog_action_sheet_request sheet;
memset(&sheet, 0, sizeof(sheet));
sheet.struct_size = (uint32_t)sizeof(sheet);
sheet.title = "Please select";
sheet.message = "Please choose an option";
sheet.options = options;
sheet.option_count = 3;
sheet.cancel_text = "Cancel";                     /* NULL の場合: "Cancel" */

ntk_dialog_error error = ntk_dialog_show_action_sheet_async(&sheet, &on_action_sheet, NULL, NULL, NULL);
```

<!-- id: text-input-and-login-dialogs src: 6df3c774 -->
### 入力ダイアログとログインダイアログ

テキスト、ユーザー名、パスワードは `NTK_DIALOG_BUTTON_POSITIVE` の場合だけ読めます。キャンセルボタンでは、読む関数は `NULL` を返します。これらは結果の中を指しており、結果を解放するまで有効です。

```c
static void NTK_CALL on_text_input(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                   uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        size_t size = 0;
        const char* text = ntk_dialog_result_text(result, &size);   /* UTF-8。ログにはテキストではなく size を出してください */
        (void)text;
    }
    ntk_dialog_result_free(result);
}

static void NTK_CALL on_login(void* user_data, uint64_t request_id, ntk_dialog_error error,
                              uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        const char* username = ntk_dialog_result_username(result, NULL);
        const char* password = ntk_dialog_result_password(result, NULL);   /* 決してログに出さないでください */
        (void)username; (void)password;
    }
    ntk_dialog_result_free(result);
}

/* --- 入力 ----------------------------------------------------------- */
ntk_dialog_text_input_request input;
memset(&input, 0, sizeof(input));
input.struct_size = (uint32_t)sizeof(input);
input.title = "Enter Name";
input.message = "Please enter your name";
input.placeholder = "Your name here";             /* NULL の場合: プレースホルダーなし */
input.confirm_text = "OK";                        /* NULL の場合: "OK" */
input.cancel_text = "Cancel";                     /* NULL の場合: "Cancel" */
input.confirm_disabled_when_empty = 1;            /* 0 の場合: 空でも確認ボタンが有効 */

ntk_dialog_error error = ntk_dialog_show_text_input_async(&input, &on_text_input, NULL, NULL, NULL);

/* --- ログイン ------------------------------------------------------- */
ntk_dialog_login_request login;
memset(&login, 0, sizeof(login));
login.struct_size = (uint32_t)sizeof(login);
login.title = "Login Required";
login.message = "Please enter your credentials";
login.username_placeholder = "Username";          /* NULL の場合: "Username" */
login.password_placeholder = "Password";          /* NULL の場合: "Password" */
login.login_text = "Login";                       /* NULL の場合: "Login" */
login.cancel_text = "Cancel";                     /* NULL の場合: "Cancel" */
login.login_disabled_when_empty = 1;              /* 0 の場合: 空でもログインボタンが有効 */

error = ntk_dialog_show_login_async(&login, &on_login, NULL, NULL, NULL);
```

| エラー | 返り値 / 完了 | 意味 |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | 両方 | 受け付けた、または応答があった |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 返り値 | `NULL` のコールバックやリクエスト、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 でない予約フィールド、個数が 0 でないのに `NULL` の `options`、または `NULL` の選択肢です |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | 返り値 | このライブラリが知らない 0 以外のフィールドを持つ、新しい `struct_size` です |
| `NTK_DIALOG_ERROR_UNKNOWN` | 完了 | 2.0.0 では発生しない想定です。詳細はログにあります |
| `NTK_DIALOG_ERROR_CANCELED` | 完了 | `ntk_dialog_cancel`（`DialogError.canceled`） |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | 完了 | ボタンが押されないままダイアログが消えました。ほかのコードが閉じたか、シーンが切断されてダイアログが解放されました（`DialogError.dismissedBySystem`） |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | 完了 | 前面にウィンドウシーンがありませんでした（`DialogError.notForeground`） |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | 完了 | 1 回待った後もビューコントローラーが遷移中だった、UIKit が表示を拒んだ、または同じウィンドウの共有シートが 10 秒以内に表示を終えませんでした（`DialogError.presentationFailed`） |

`NTK_DIALOG_ERROR_NOT_INITIALIZED` と `NTK_DIALOG_ERROR_OUT_OF_MEMORY` は宣言されていますが、iOS では返りません。

| Swift API | C ABI |
|---|---|
| `show(.alert(...))` | `ntk_dialog_show_alert_async` |
| `show(.confirm(...))` | `ntk_dialog_show_confirm_async` |
| `show(.destructive(...))` | `ntk_dialog_show_destructive_async` |
| `show(.actionSheet(...))` | `ntk_dialog_show_action_sheet_async` |
| `show(.textInput(...))` | `ntk_dialog_show_text_input_async` |
| `show(.login(...))` | `ntk_dialog_show_login_async` |
| `cancel(_:)` | `ntk_dialog_cancel` |
| `DialogAnswer.button` | `ntk_dialog_result_button`, `ntk_dialog_result_option_index` |
| `DialogAnswer.title` | `ntk_dialog_result_button_text` |
| `DialogAnswer.input` | `ntk_dialog_result_text`, `ntk_dialog_result_username`, `ntk_dialog_result_password` |
| - | `ntk_dialog_result_free` |
