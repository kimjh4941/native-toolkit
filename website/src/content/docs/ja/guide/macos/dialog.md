---
title: "ダイアログ機能 (macOS)"
sidebar:
  label: "ダイアログ機能"
  order: 11
translation:
  intro: "4d4151f2"
---

macOS ライブラリは、ダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift API | `MacDialogManager` | `MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`（`mac-native-toolkit-{{lib.macos}}.xcframework` と一緒に埋め込みます） |

- ライブラリには macOS 15.0 以降が必要です。Swift API を使うアプリは Xcode 26.3 以降でビルドします。
- macOS にあるのは、アラート（`NSAlert`）と、オープンパネル・保存パネル（`NSOpenPanel`、`NSSavePanel`）です。テキスト入力、ログイン、リストからの選択のダイアログは、このライブラリの macOS 版にはありません。
- 1.x のライブラリ向けに書いたコードは更新が必要です。[macOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md) を参照してください。ダイアログについては、`show...` メソッドの名前、引数、既定値は変わりませんが、次の点が変わりました。
  - 完了ハンドラーは `@MainActor @Sendable` で、メインスレッドで、常に非同期に、ちょうど 1 回呼ばれます。何かを表示する前に見つかった失敗（空のタイトル、ボタンがない、既定のボタンが 2 つ以上、不正な `IconConfiguration`。[ShowDialog](#showdialog-basic-dialog) の表を参照）も、呼び出しが戻った後に完了ハンドラーで届きます。
  - ダイアログの表示中も、メインキューとメインアクターに積まれたほかの処理は動き続けます。ほかの操作の完了ハンドラーも同じです。2.0.0 より前は、ダイアログが閉じるまで待たされていました。
  - このライブラリのダイアログ、パネル、共有ピッカーは 1 つのキューで待ち、1 つずつ表示されます。このライブラリの別のダイアログが開いている間に要求したダイアログは、そのダイアログが閉じた後に開きます。
  - ヘルプボタンでリクエストが完了することはなくなりました。アラートを開いたまま `DialogOptions.onHelp` を呼びます。`DialogResult.helpButtonPressed` は非推奨で、常に `false` です。
  - `NSApp.abortModal()` または `NSApp.stopModal()` で閉じられたダイアログは `DialogError.cancelledBySystem` で、ライブラリが知らない戻り値は `.executionFailed` で完了します。2.0.0 より前は、どちらも最初のボタンが押されたように見えることがありました。4 つ目以降のボタンは、そのボタン自身のインデックスで報告されるようになりました（4 つ目は `.button(index: 3)`）。2.0.0 より前は、最初のボタンとして報告されていました。
  - `showSaveFileDialog` は、ほかのパネルと同じく空のタイトルを拒否します。
  - `DialogError` には、固定の番号（1301〜1308）を持つ新しいケースがあります。また、`MacDialogManager` は `NSAlertDelegate` に準拠しなくなりました。
  - 2.0.0 で追加されたもの: リクエストごとに 1 つの `Result<DialogAnswer, DialogError>` を報告する `show(_:presenter:requestBox:completion:)` とその `async` 版、`cancel(_:)`、そして `DialogRequest`、`DialogAnswer`、`DialogStyle`、`DialogSuppression`、`PresenterSelection`、`RequestBox` の各型です。

<!-- id: macdialogmanager src: 6d205275 -->
## MacDialogManager

- `MacDialogManager.shared` は、プロセス全体で 1 つのインスタンスです。どのメソッドも、どのスレッドからでも呼び出せます。
- ダイアログはアプリケーションモーダルです。ライブラリが `runModal()` を実行し、ウィンドウは必要ありません。ライブラリは、呼び出しが戻った後に（メインキューではなくメインランループを通じて）メインスレッドでダイアログを開始します。呼び出しの中で開始することはありません。
- このライブラリのダイアログとパネル、そして共有ピッカーは 1 つのキューで待ち、リクエストがメインキューに届いた順に 1 つずつ表示されます。アプリ自身のダイアログが開いている間は、このライブラリのダイアログはその上に開きます。
- **ダイアログの表示中も、メインキューとメインアクターは動き続けます。** タイマー、`DispatchQueue.main.async` のブロック、ほかの操作の完了ハンドラーは通常どおり実行されます。完了ハンドラーから別のダイアログを開始することもできます。そのダイアログは、開いているダイアログが閉じるまでキューで待ちます。
- どの完了ハンドラーもメインスレッドでちょうど 1 回呼ばれ、ダイアログを表示した呼び出しの中で呼ばれることはありません。完了ハンドラーの型は `@MainActor @Sendable` のため、SwiftUI のビューの中で書いたクロージャーからビューの状態を直接使えます。
- ダイアログを閉じるには、`cancel(_:)`（`show(_:presenter:requestBox:completion:)` で行ったリクエスト）、`NSApp.abortModal()`、`NSApp.stopModal()` を使います。ダイアログのウィンドウを `close()` で閉じても `runModal()` は終わりません。ダイアログはモーダルのまま残り、完了ハンドラーは呼ばれません。
- `DispatchQueue.main.async` のブロックの中からアプリ自身のモーダルセッションを開始するアプリ（例えば、そこで `NSAlert` を実行する場合）は、そのセッションが開いている間メインキューを占有します。このライブラリの完了ハンドラーは、そのセッションが閉じるまで待ちます。
- クロージャーで大きなオブジェクトを強参照しないようにしてください。ライブラリは、リクエストが終わるまでクロージャーを保持します。

ダイアログを表示する方法は 2 つあり、サンプルの画面は両方をこの順で示しています。

- 種類ごとに 1 つの `show...` メソッド（`showDialog`、`showFileDialog`、`showMultiFileDialog`、`showFolderDialog`、`showMultiFolderDialog`、`showSaveFileDialog`、そして独自の `OpenDialogOptions` を渡す `showOpenDialog`）。1.x の API です。常にアプリケーションモーダルで、キャンセルできません。
- `show(_:presenter:requestBox:completion:)` は `DialogRequest` を受け取り、1 つの `Result<DialogAnswer, DialogError>` を報告します。キャンセルでき、ダイアログを表示する前に何を確認するかも指定できます。

`show...` メソッドは次のように報告します。

| メソッド | 成功 | 選ばずに閉じた場合 |
|---|---|---|
| `showDialog` | `DialogResult`: `buttonIndex`（0 から、`buttons` の順）、`buttonTitle`、`suppressionButtonState`、`isSuccess == true` | -（アラートはボタンでしか閉じません） |
| `showFileDialog`、`showMultiFileDialog`、`showFolderDialog`、`showMultiFolderDialog`、`showOpenDialog` | `OpenDialogResult`: `filePaths`、`fileCount`、`directoryURL`（パネルが閉じたときに表示していたディレクトリ）、`isCancelled == false`、`isSuccess == true` | `.success` で、`filePaths == []`、`fileCount == 0`、`directoryURL == ""`、`isCancelled == true` |
| `showSaveFileDialog` | `SaveDialogResult`: `filePath`、`fileCount == 1`、`directoryURL`（`filePath` のフォルダ）、`isCancelled == false`、`isSuccess == true` | `.success` で、`filePath == ""`、`fileCount == 0`、`directoryURL == ""`、`isCancelled == true` |

失敗は `.failure(DialogError)` です。ケースは [Presenter - 表示の前に確認すること](#presenter-what-is-checked-before-showing) を参照してください。

パネルで選ばれたパスは、プロセスが続く間、アプリが読み書きできます。サンドボックス化したアプリでも同じです（オープンパネルにはエンタイトルメント `com.apple.security.files.user-selected.read-only`、保存パネルには `com.apple.security.files.user-selected.read-write` が必要です）。ライブラリは、起動をまたいでアクセスを保持しません。

<!-- id: showdialog-basic-dialog src: 3ecfbdaf -->
### ShowDialog - 基本ダイアログ

- 3 つのボタン、ヘルプボタン、サプレッションチェックボックス、シンボルのアイコンを持つアラートを表示します。
- `buttons` には、少なくとも 1 つのボタンが必要で、既定のボタンは 1 つまでです。結果の `buttonIndex` は、`buttons` の順に 0 から数えます。
- `showsHelp: true` でヘルプボタンを表示します。押すと、アラートのモーダルセッションの中で、メインスレッドで `onHelp` が呼ばれます。アラートは開いたまま `onHelp` が戻るのを待つため、すぐに戻ってください。ヘルプボタンでは完了ハンドラーは呼ばれません。
- `accessoryView` は、メッセージの下に埋め込むビューです。Swift API にだけあります。

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "DialogSampleView")

let buttons = [
    // title: ボタンのテキストです。isDefault: 既定のボタン（Return）です。1 つまでです。
    // keyEquivalent: 1 文字のショートカットです。nil の場合、既定のボタンには Return を使います。
    DialogButton(title: "OK", isDefault: true),
    DialogButton(title: "Cancel", keyEquivalent: "\u{1b}"),
    DialogButton(title: "Delete", keyEquivalent: "d")
]

var options = DialogOptions(
    // アラートのスタイルです。.informational、.warning、.critical のいずれかです。
    alertStyle: .informational,
    // ボタンです。この順に並びます。少なくとも 1 つ必要です。
    buttons: buttons,
    // ヘルプボタンを表示します。既定値は false です。
    showsHelp: true,
    // サプレッションチェックボックスを表示します。既定値は false です。
    showsSuppressionButton: true,
    // チェックボックスのタイトルです。nil の場合はシステムのタイトルを使います。
    suppressionButtonTitle: "Don't show this again",
    // アプリのアイコンの代わりに表示するアイコンです（下の表を参照）。nil の場合はアプリのアイコンのままです。
    icon: IconConfiguration(
        type: .systemSymbol,
        value: "info.square.fill",
        renderingMode: .palette,
        colors: ["white", "systemblue", "systemblue"],
        size: 64,
        weight: .regular,
        scale: .medium
    ),
    // メッセージの下に置くビューです。既定値は nil です。
    accessoryView: nil
)
// ヘルプボタンが押されるたびに、メインスレッドで呼ばれます。アラートは開いたままです。
options.onHelp = {
    logger.debug("[ShowDialog] help pressed")
}

MacDialogManager.shared.showDialog(
    // タイトルです。空にはできません。
    title: "Hello from macOS",
    // タイトルの下のテキストです。nil の場合は表示しません。
    message: "This is a native macOS dialog!",
    options: options
) { result in
    // メインスレッドで 1 回呼ばれます。
    switch result {
    case .success(let dialogResult):
        // dialogResult.buttonIndex: "OK" は 0、"Cancel" は 1、"Delete" は 2 です。
        // dialogResult.buttonTitle: 押されたボタンのタイトルです。
        // dialogResult.suppressionButtonState: チェックボックスがチェックされていたかどうかです。
        logger.debug("[ShowDialog] button: \(dialogResult.buttonIndex, privacy: .public)")
    case .failure(let error):
        // 例えば、空のタイトルでは .invalidConfiguration、または .cancelledBySystem です。
        logger.error("[ShowDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowDialog.webp" alt="Example_MacDialogManager_ShowDialog" width="400" />
</p>

`IconConfiguration` は、アラートのアプリのアイコンを置き換えます。`validateIconConfiguration()` で、使う前に確認できます。ライブラリも確認し、不正な場合は `.invalidConfiguration` で完了します（下の表を参照）。

| `type` | `value` | ほかのフィールド |
|---|---|---|
| `.systemSymbol` | SF Symbols の名前です。例: `"info.square.fill"`。必須です | `renderingMode` は必須です（`.monochrome`、`.hierarchical`、`.palette`、`.multicolor`）。`.palette` は 1〜3 個の `colors` を取り、`.hierarchical` は最初の 1 つを使います。色は `#RRGGBB`、または `"systemblue"` のようなシステムカラーの名前です。`size`（ポイント）、`weight`、`scale` は省略できます。アラートは `size` と `scale` を無視することがあります |
| `.filePath` | 画像ファイルのパスです。必須です | - |
| `.namedImage` | アプリのバンドルにある画像の名前です（`NSImage(named:)`）。必須です | - |
| `.appIcon` | 使いません | - |
| `.systemImage` | システムの画像の名前です。例: `"NSCaution"`。必須です | - |

1.x の Unity ブリッジが使っていた `IconConfiguration.from(json:)` は非推奨です。`IconConfiguration(type:value:renderingMode:colors:size:weight:scale:)` で値を作ってください。

<!-- id: showfiledialog-file-picker-dialog src: 090cb74d -->
### ShowFileDialog - ファイル選択ダイアログ

- 1 つのファイルを選ぶオープンパネルを表示します。
- `allowedContentTypes` には、ドットを除いたファイル名の拡張子を渡します。`nil` の場合は絞り込みません。`directoryURL` は、パネルが最初に表示するフォルダです。`nil` の場合はシステムが選びます。

```swift
MacDialogManager.shared.showFileDialog(
    // パネルのタイトルです。空にはできません。
    title: "Select a file",
    // パネルに表示するテキストです。nil の場合は表示しません。
    message: "Please select a file to open.",
    // 許可するファイル名の拡張子です。nil の場合は絞り込みません。
    allowedContentTypes: ["txt", "png"],
    // 最初に表示するフォルダです。nil の場合はシステムが選びます。
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        if openResult.isCancelled {
            // 選ばずに閉じられました。filePaths は []、fileCount は 0 です。
        } else {
            // openResult.filePaths: 1 つのパスです。ログにはパスではなく個数を出します。
            logger.debug("[ShowFileDialog] files: \(openResult.fileCount, privacy: .public)")
        }
    case .failure(let error):
        logger.error("[ShowFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowFileDialog.webp" alt="Example_MacDialogManager_ShowFileDialog" width="1000" />
</p>

<!-- id: showmultifiledialog-multi-file-picker-dialog src: 34e3d13b -->
### ShowMultiFileDialog - 複数ファイル選択ダイアログ

- 1 つ以上のファイルを選ぶオープンパネルを表示します。

```swift
MacDialogManager.shared.showMultiFileDialog(
    title: "Select files",
    message: "Please select files to open.",
    allowedContentTypes: ["txt", "png"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 選ばれたファイルです。選ばずに閉じられた場合は [] です。
        // openResult.directoryURL: パネルが閉じたときに表示していたディレクトリです。
        logger.debug("[ShowMultiFileDialog] files: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowMultiFileDialog.webp" alt="Example_MacDialogManager_ShowMultiFileDialog" width="1000" />
</p>

<!-- id: showfolderdialog-folder-picker-dialog src: 6907185d -->
### ShowFolderDialog - フォルダ選択ダイアログ

- 1 つのフォルダを選ぶオープンパネルを表示します。タイトルの既定値は `"Select Folder"` です。

```swift
MacDialogManager.shared.showFolderDialog(
    title: "Select a folder",
    message: "Please select a folder to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 1 つのフォルダです。選ばずに閉じられた場合は [] です。
        logger.debug("[ShowFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowFolderDialog.webp" alt="Example_MacDialogManager_ShowFolderDialog" width="1000" />
</p>

<!-- id: showmultifolderdialog-multi-folder-picker-dialog src: f04f2fd3 -->
### ShowMultiFolderDialog - 複数フォルダ選択ダイアログ

- 1 つ以上のフォルダを選ぶオープンパネルを表示します。タイトルの既定値は `"Select Folders"` です。

```swift
MacDialogManager.shared.showMultiFolderDialog(
    title: "Select folders",
    message: "Please select folders to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 選ばれたフォルダです。選ばずに閉じられた場合は [] です。
        logger.debug("[ShowMultiFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowMultiFolderDialog.webp" alt="Example_MacDialogManager_ShowMultiFolderDialog" width="1000" />
</p>

上の 4 つのメソッドが設定しないものは、`showOpenDialog(title:message:options:completion:)` に `OpenDialogOptions` で渡します。`canChooseFiles`、`canChooseDirectories`、`allowsMultipleSelection`、`showsHiddenFiles`、`canCreateDirectories`、`treatsFilePackagesAsDirectories`、`allowsOtherFileTypes`、`prompt`（確定ボタン。既定値は `"Choose"`）などです。

<!-- id: showsavefiledialog-save-file-dialog src: cded7821 -->
### ShowSaveFileDialog - ファイル保存ダイアログ

- 保存パネルを表示します。タイトルの既定値は `"Save File"` です。空のタイトルは `.invalidConfiguration` で失敗します（2.0.0 から）。
- `nameFieldStringValue` は、提案するファイル名です。ライブラリは選ばれたパスを返すだけで、ファイルは書き込みません。

```swift
MacDialogManager.shared.showSaveFileDialog(
    title: "Save File",
    message: "Choose a destination",
    // 提案するファイル名です。nil の場合、欄は空のままです。
    nameFieldStringValue: "default",
    // 許可するファイル名の拡張子です。nil の場合は絞り込みません。
    allowedContentTypes: ["txt"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let saveResult):
        if saveResult.isCancelled {
            // 選ばずに閉じられました。filePath は "" です。
        } else {
            // saveResult.filePath: 書き込む場所です。saveResult.directoryURL: そのフォルダです。
            logger.debug("[ShowSaveFileDialog] chosen")
        }
    case .failure(let error):
        logger.error("[ShowSaveFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="/images/macos/dialog/Example_MacDialogManager_ShowSaveFileDialog.webp" alt="Example_MacDialogManager_ShowSaveFileDialog" width="600" />
</p>

<!-- id: showqueueddialogs-one-request-one-result src: dbdc06a8 -->
### ShowQueuedDialogs - 1 つのリクエストに 1 つの結果

- `show(_:presenter:requestBox:completion:)` は 1 つの `DialogRequest` を表示し、`completion` をメインスレッドでちょうど 1 回、`Result<DialogAnswer, DialogError>` を渡して呼びます。
- 完了ハンドラーのない `show(_:presenter:requestBox:)` は `async throws(DialogError)` で、`DialogAnswer` を返します。`Task` をキャンセルしても、ダイアログはキャンセルされません。`RequestBox` を渡して `cancel(_:)` を呼んでください（[ShowDialogThenCancel - ダイアログをキャンセルする](#showdialogthencancel-canceling-a-dialog) を参照）。
- サンプルは、1 回の操作で 2 つのアラートを要求します。2 つ目はライブラリのキューで待ち、1 つ目が閉じた後に開きます。

| リクエスト（`DialogRequest`） | 応答（`DialogAnswer`） |
|---|---|
| `.alert(title:message:style:buttons:suppression:icon:onHelp:)` | `.button(index:title:suppressionChecked:)`: `buttons` の中のボタンの位置（0 から）、そのタイトル、サプレッションチェックボックスがチェックされていたかどうか |
| `.openPanel(title:message:options:)` | `.openPanel(paths:directory:)`: 選ばずに閉じられた場合、`paths` は `[]`、`directory` は `""` です（失敗ではなく応答です） |
| `.savePanel(title:message:nameFieldStringValue:allowedContentTypes:directoryURL:)` | `.savePanel(path:)`: 選ばずに閉じられた場合、`path` は `nil` です |

- `style` は `DialogStyle`（`.informational`、`.warning`、`.critical`）です。`suppression: DialogSuppression(title:)` でサプレッションチェックボックスを表示し（`title: nil` の場合はシステムのタイトルを使います）、`onHelp` でヘルプボタンを表示します。`accessoryView` は `showDialog` でだけ使えます。
- リクエストの値はただのデータなので、リクエストはどのスレッドでも作れます。
- `DialogAnswer` と `DialogError` には、今後のバージョンでケースが増えることがあります。ライブラリは library evolution を有効にしてビルドしているため、その enum に対する `switch` には、すべてのケースを並べていても `@unknown default` の分岐が必要です。

```swift
import MacLibrary

let request = DialogRequest.alert(
    title: "Queued dialog 1",
    message: "Shown with the 2.0.0 API.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: nil
)

// 1 回の操作で 2 つのリクエスト: 2 つ目は 1 つ目が閉じた後に開きます。
for number in [1, 2] {
    let alert = DialogRequest.alert(title: "Queued dialog \(number)", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)
    MacDialogManager.shared.show(alert) { result in
        switch result {
        case .success(.button(let index, let title, let suppressionChecked)):
            // index: 0（"OK"）です。
            _ = (index, title, suppressionChecked)
        case .success(let answer):
            // ほかの種類のリクエストでは .openPanel または .savePanel です。
            print(answer)
        case .failure(let error):
            // error.errorCode: 1301〜1308 です。
            print(error.errorCode)
        }
    }
}

// async 版です。
Task {
    do {
        let answer = try await MacDialogManager.shared.show(request)
        switch answer {
        case .button(let index, _, _):
            print(index)
        case .openPanel(let paths, _):
            print(paths.count)
        case .savePanel(let path):
            print(path == nil)
        @unknown default:
            break
        }
    } catch {
        // error は DialogError です。
        print(error.errorCode)
    }
}
```

次の場合、リクエストは応答がないまま終わります。

| `DialogError` | `errorCode` | 返る場面 |
|---|---|---|
| `.invalidConfiguration(String)` | 1301 | 空のタイトル、2 つ以上の既定のボタン、または不正な `IconConfiguration`（[ShowDialog](#showdialog-basic-dialog) の表を参照）の場合です。値は問題を英語で説明します |
| `.noButtons` | 1302 | ボタンのないアラートの場合です |
| `.noPresenter` | 1303 | `presenter` が `.keyOrMainWindow` または `.window(_:)` で、ウィンドウが見つからなかった場合です |
| `.notForeground` | 1304 | `presenter` が `.foreground` で、アプリが前面になかった場合です |
| `.cancelled` | 1305 | `cancel(_:)` がリクエストを終わらせた場合です |
| `.cancelledBySystem` | 1306 | アプリまたはシステムが、ボタンも選択もないままダイアログのモーダルセッションを終わらせた場合です（`NSApp.abortModal()`、`NSApp.stopModal()`） |
| `.invalidRequest` | 1307 | 渡した `RequestBox` が、すでに別のリクエストで使われている場合です。最初のリクエストには影響しません |
| `.executionFailed(FailureDetail?)` | 1308 | ダイアログがライブラリの知らない値を返したか、システムが失敗した場合です。システムのエラーがある場合、詳細にそのドメインとコードが入ります |

- `DialogError` の `localizedDescription` は、ログ用の固定の英文です。そのまま利用者に見せないでください。ケースか `errorCode` で分岐してください。

<!-- id: showdialogthencancel-canceling-a-dialog src: 46c72325 -->
### ShowDialogThenCancel - ダイアログをキャンセルする

- `cancel(_:)` は、リクエストの `RequestBox` を受け取ります。完了ハンドラーはすぐに `.failure(.cancelled)` で呼ばれます。リクエストがまだ始まっていない場合も同じで、その後にリクエストの `onHelp` が呼ばれることはありません。すでに完了したリクエストは変わりません。
- `cancel(_:)` はどのスレッドからでも呼び出せ、メインスレッドを待ちません。完了ハンドラーは、メインキューではなくメインランループを通じてメインスレッドに届きます。そのため、アプリがメインキューのブロックの中から自身のモーダルセッションを実行している間も届きます。メインキューが届ける完了ハンドラーとの順序は決まっていません。
- ダイアログは自動的に閉じます（アプリが閉じる必要はありません）。キューで待っているリクエストは表示されず、開いているダイアログはすぐに閉じます。その上にアプリのモーダルセッションが開いている場合、ライブラリのダイアログはそのセッションが閉じるとすぐに閉じます。そのため、完了ハンドラーの後もしばらく見えたままのことがあります。
- ボックスを持っておくには、`RequestBox()` で作成して `requestBox` に渡します。ボックスは 1 つのリクエストのものです。2 つ目のリクエストに渡すと、そのリクエストは `.invalidRequest` で終わります。リクエストの開始前にキャンセルされたボックスを渡すと、リクエストは何も表示せずにすぐ `.cancelled` で終わります。
- サンプルは、ヘルプボタンが押されたときに、バックグラウンドのキューからリクエストをキャンセルします。

```swift
import MacLibrary

let box = RequestBox()
let request = DialogRequest.alert(
    title: "This dialog closes itself",
    message: "Press help to cancel it.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: {
        // ヘルプボタンで、バックグラウンドのキューからリクエストをキャンセルします。
        DispatchQueue.global().async {
            MacDialogManager.shared.cancel(box)
        }
    }
)
MacDialogManager.shared.show(request, requestBox: box) { result in
    // ボタンが押される前に cancel(_:) が呼ばれた場合は .failure(.cancelled)（1305）です。
    print(result)
}
```

<!-- id: showdialogwithtick-the-main-queue-while-a-dialog-is-open src: 7cfabe07 -->
### ShowDialogWithTick - ダイアログの表示中のメインキュー

- このライブラリのダイアログが開いている間も、メインキューに積まれたブロックとメインアクターの処理は動き続けます。サンプルは `DispatchQueue.main.asyncAfter` から 0.1 秒ごとに自分のアラートがモーダルウィンドウかどうかを確かめ、アラートがまだ開いている間に `tick: during the dialog` と報告します。
- ダイアログが閉じるまでメインキューのすべてが待たされる 1.x の動きに頼っていたコードは、そうした処理がダイアログの表示中に動くこと（そして、その間に動くと想定していなかったコードに再入すること）を前提にする必要があります。

```swift
import AppKit
import MacLibrary

let title = "The main queue runs while this is open"
MacDialogManager.shared.show(.alert(title: title, message: "Shown with the 2.0.0 API.", style: .informational,
                                    buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)) { result in
    print(result)
}

// アラートが開いている間に実行されます。NSApp.modalWindow はアラートのウィンドウです。
DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
    print(NSApp.modalWindow != nil)
}
```

<!-- id: showdialogunderhostalert-under-the-apps-own-alert src: 142b5082 -->
### ShowDialogUnderHostAlert - アプリ自身のアラートの下で

- サンプルは、ライブラリのアラートが表示されるのを待ち、その上に自身の `NSAlert` を開きます。0.5 秒後にバックグラウンドのキューからライブラリのリクエストをキャンセルし、自身のアラートは開いてから 5 秒後に、モーダルのランループモードに追加したタイマーで閉じます。
- ライブラリの完了ハンドラー（`.cancelled`）は、アプリのアラートがまだ開いている間、キャンセルの時点で届きます。ライブラリのアラートは、アプリのアラートが閉じるまでその下に残り、その後に閉じます。
- このライブラリのダイアログが、アプリのモーダルセッションを閉じることはありません。終わらせるのは自分のセッションだけです。

```swift
import AppKit
import MacLibrary

let box = RequestBox()
MacDialogManager.shared.show(.alert(title: "This dialog is cancelled under the app's alert", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil),
                             requestBox: box) { result in
    // .failure(.cancelled) です。このとき、アプリ自身のアラートがまだモーダルウィンドウです。
    print(result)
}
runHostAlertWhenShown(cancelling: box)

// ライブラリのアラートは呼び出しが戻った後に表示されます。モーダルウィンドウになるまで待ちます。
@MainActor
func runHostAlertWhenShown(cancelling box: RequestBox) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
        guard NSApp.modalWindow != nil else {
            runHostAlertWhenShown(cancelling: box)
            return
        }
        runHostAlert(cancelling: box)
    }
}

// ライブラリのアラートの上に、アプリ自身のアラートを開きます。ライブラリのリクエストは 0.5 秒後に
// キャンセルされ、アプリのアラートは 5 秒後に、モーダルのランループモードのタイマーで閉じられます。
@MainActor
func runHostAlert(cancelling box: RequestBox) {
    let host = NSAlert()
    host.messageText = "The app's own alert"
    host.addButton(withTitle: "Close")
    DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
        MacDialogManager.shared.cancel(box)
    }
    let closer = Timer(timeInterval: 5, repeats: false) { _ in
        MainActor.assumeIsolated { NSApp.stopModal() }
    }
    RunLoop.main.add(closer, forMode: .modalPanel)
    _ = host.runModal()
    closer.invalidate()
    // ライブラリのアラートは、このアラートが閉じた後に閉じます。
}
```

<!-- id: presenter-what-is-checked-before-showing src: 03c6bbde -->
### Presenter - 表示の前に確認すること

- `presenter` は `PresenterSelection` です。このライブラリのダイアログは、`presenter` が何であってもアプリケーションモーダルです。`presenter` が決めるのは、表示の前に何を確認するかだけです。`show...` メソッドは常に `.applicationModal` を使います。

| `presenter` | 表示の前に確認すること | 失敗したときのエラー |
|---|---|---|
| `.applicationModal`（既定値） | 何も確認しません。ウィンドウのないアプリ（メニューバーのアプリや、すべてのウィンドウを閉じた状態）でもダイアログを表示します | - |
| `.keyOrMainWindow` | アプリに、パネルでもモーダルセッションのウィンドウでもないキーウィンドウ（なければメインウィンドウ）があること | `.noPresenter` |
| `.foreground` | そのウィンドウがあり、アプリがアクティブで、ウィンドウが表示されていて、最小化されておらず、アクティブな Space にあること。C ABI は常にこれを使います | `.notForeground` |
| `.window(_:)` | クロージャーがウィンドウを返すこと。クロージャーはメインスレッドで 1 回呼ばれます | `.noPresenter` |

- 開いているダイアログは、アプリがバックグラウンドに移っても開いたままです。利用者は、アプリに戻った後に応答できます。

```swift
import MacLibrary

// アプリが前面にあるときだけ表示します。
MacDialogManager.shared.show(.savePanel(title: "Save File", message: "Choose a destination",
                                        nameFieldStringValue: "default", allowedContentTypes: ["txt"],
                                        directoryURL: nil),
                             presenter: .foreground) { result in
    if case .failure(.notForeground) = result {
        // アプリが前面にありませんでした。何も表示されていません。
    }
}
```

<!-- id: not-verified src: b02a312b -->
## 確かめていないこと

次のことは、2.0.0 では確かめていません。アプリで試さずに当てにしないでください。

- 複数の画面でのダイアログとパネル、アプリのウィンドウが別の Space にあるときのダイアログとパネル。テストに使った仮想マシンには、画面も Space も 1 つしかありません。
- アラートのアイコンと、抑止のチェックボックスの見た目。人が見る確認が要り、まだ行っていません。
- `allowedContentTypes` に含まれないファイルが、オープンパネルで選べないように灰色になるか。人が見る確認が要り、まだ行っていません。

<!-- id: c-abi src: 1ef55763 -->
## C ABI

- 同じダイアログを、C と、C の関数を呼べる言語（C#、Dart、Rust など）から使うための API です。Swift のアプリは、代わりに `MacDialogManager` を呼び出してください。
- `mac-native-toolkit-capi-{{lib.macos}}.xcframework` と `mac-native-toolkit-{{lib.macos}}.xcframework` を、どちらも **Embed & Sign** で、同じバージョンのものを埋め込みます。C ABI は Swift API を呼び出すためです。`<MacLibraryCApi/NativeToolkitC/Dialog.h>` を include するか、`dist/{{release}}/mac/include` をヘッダー検索パスに加えて `<NativeToolkitC/Dialog.h>` を include します。必要な条件と追加の手順はマニュアルトップの [対応プラットフォーム: macOS](index.md#supported-platform-macos-arm64-x86-64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.md#c-abi) にあります。
- ヘッダーは素の C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。文字列は NUL 終端の UTF-8 で、厳密に検査されます。不正な UTF-8 は拒否されます。メッセージが `NULL` の場合は表示されません。タイトルが `NULL` の場合は空として渡され、空のタイトルは `NTK_DIALOG_ERROR_INVALID_PARAMETER` で完了します。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値で、`reserved` フィールドは 0 のままにする必要があります。タイトルを入れ、ほかのフィールドを 0 で埋めたオープンパネルのリクエストは、1 つのファイルを選びます。すべて 0 で埋めたリクエストはタイトルが空のため、`NTK_DIALOG_ERROR_INVALID_PARAMETER` で完了します。フラグは `uint8_t` で、0 が偽、それ以外の値が真です。
- C ABI は非同期のみです。どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。戻り値は、リクエストが受け付けられたかどうかだけを示します。呼び出しの時点で拒否された場合、コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。
- 受け付けられたリクエストはメインスレッドでちょうど 1 回完了し、その後に `release` がちょうど 1 回呼ばれます。どちらも、リクエストを開始した呼び出しの中では実行されません。メインスレッド以外から呼び出した場合は、その呼び出しが戻る前に完了が届くことがあるため、完了とリクエストは `user_data` で対応付けてください。`*out_request_id` は、関数が戻る前に書き込まれます。
- C ABI がダイアログを表示するのは、アプリが前面にある間だけです（Swift API の `.foreground`）。つまり、アプリがアクティブで、そのキーウィンドウ（なければメインウィンドウ）が表示されていて、最小化されておらず、アクティブな Space にある場合です。それ以外の場合、リクエストは `NTK_DIALOG_ERROR_NOT_FOREGROUND` で完了します。ウィンドウのないアプリ（メニューバーのアプリ）は、C ABI ではダイアログを表示できません。Swift API の既定値の `.applicationModal` なら表示できます。
- Swift API と同じく、ダイアログはアプリケーションモーダルで、ライブラリのキューで待ちます。ダイアログが開いている間も、ほかのリクエストの完了、イベント、`release` はメインスレッドに届き続けます。コールバックから別のダイアログを開始することもでき、そのダイアログはこのダイアログが閉じた後に開きます。
- アラートのヘルプボタンは、同じリクエストの完了より前に、メインスレッドで `help`（`NULL` でない場合）を 0 回以上呼びます。アラートは開いたままです。完了の後に呼ばれることはありません。
- コールバックに渡される `ntk_dialog_result` は受け取った側が所有し、コールバックの中またはその後に、どのスレッドからでも `ntk_dialog_result_free` で解放します。エラーが `NTK_DIALOG_ERROR_NONE` でない場合は `NULL` です。結果を読む関数は結果の中を指すポインターを返し、それは結果を解放するまで有効です。`out_size` は `NULL` で構いません。`ntk_dialog_result_free(NULL)` は何もしません。macOS では、`system_code` と `ntk_last_system_code()` は常に 0 です。
- リクエスト ID は `uint64_t` で、再利用されません。`ntk_dialog_cancel` はどのスレッドからでも ID を受け取り、待たずに `NTK_DIALOG_ERROR_NONE` を返します。不明な ID やすでに完了したリクエストは無視します。キャンセルされたリクエストは、メインキューではなくメインランループを通じて、メインスレッドですぐに `NTK_DIALOG_ERROR_CANCELED` で完了します。アプリのモーダルセッションが開いている間も同じです。ダイアログ自体は Swift API と同じように閉じます。その上にアプリのモーダルセッションが開いている場合、ダイアログはそのセッションが閉じるまで画面に残ります。
- アプリの `NSApp.abortModal()` または `NSApp.stopModal()` で閉じられたダイアログは、`NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` で完了します。ダイアログのウィンドウを閉じても、ダイアログは終わりません。
- コールバックでメインスレッドを長くブロックしたり、例外（C++、Objective-C、Rust の panic、C# の例外）を外に漏らしたりしないでください。
- パネルで選ばれたパスは、サンドボックスの有無にかかわらず、プロセスが続く間読み書きできます（エンタイトルメントは [MacDialogManager](#macdialogmanager) を参照）。

<!-- id: alerts src: aa77db09 -->
### アラート

アラートでは、`ntk_dialog_result_answer_kind` は `NTK_DIALOG_ANSWER_BUTTON` です。`ntk_dialog_result_button_index` は、押されたボタンの `buttons` の中の位置（0 から）です。応答の種類は今後のバージョンで増えることがあるため、`default` の分岐を書いてください。

```c
static void NTK_CALL on_alert_help(void* user_data, uint64_t request_id)
{
    /* ヘルプボタンが押されるたびに、メインスレッドで呼ばれます。アラートは開いたままです。 */
    (void)user_data; (void)request_id;
}

static void NTK_CALL on_alert_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    /* メインスレッドで、受け付けたリクエストごとに 1 回呼ばれます。macOS では system_code は常に 0 です。 */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result は NULL です。ntk_dialog_cancel の後は CANCELED、アプリがモーダルセッションを
           終わらせた場合は CANCELED_BY_SYSTEM、アプリが前面になかった場合は NOT_FOREGROUND、
           空のタイトルや 2 つ以上の既定のボタンでは INVALID_PARAMETER です。 */
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_BUTTON: {
        int32_t index = ntk_dialog_result_button_index(result);              /* "OK" では 0 */
        size_t size = 0;
        const char* title = ntk_dialog_result_button_title(result, &size);   /* "OK" */
        int32_t suppressed = ntk_dialog_result_suppression_checked(result);  /* チェックされていた場合は 1 */
        (void)index; (void)title; (void)suppressed;
        break;
    }
    default:
        break;
    }
    /* 結果は受け取った側のものです。ここで解放するか、後でどのスレッドからでも解放します。 */
    ntk_dialog_result_free(result);
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* ちょうど 1 回呼ばれます。完了の後にメインスレッドで呼ばれるか、呼び出しが拒否された
       場合は、その呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。 */
    (void)user_data;
}

ntk_dialog_alert_button buttons[3];
memset(buttons, 0, sizeof(buttons));
buttons[0].struct_size = (uint32_t)sizeof(buttons[0]);
buttons[0].title = "OK";
buttons[0].is_default = 1;                        /* 既定のボタン（Return） */
buttons[1].struct_size = (uint32_t)sizeof(buttons[1]);
buttons[1].title = "Cancel";
buttons[1].key_equivalent = "\x1b";               /* Escape */
buttons[2].struct_size = (uint32_t)sizeof(buttons[2]);
buttons[2].title = "Delete";
buttons[2].key_equivalent = "d";

const char* const colors[] = { "white", "systemblue", "systemblue" };
ntk_dialog_icon icon;
memset(&icon, 0, sizeof(icon));
icon.struct_size = (uint32_t)sizeof(icon);
icon.kind = NTK_DIALOG_ICON_SYSTEM_SYMBOL;
icon.value = "info.square.fill";
icon.rendering_mode = NTK_DIALOG_ICON_RENDERING_PALETTE;  /* シンボルにはレンダリングモードが必要です */
icon.colors = colors;
icon.color_count = 3;                             /* PALETTE では 1〜3 */
icon.point_size = 64.0;                           /* 0 の場合: 既定値 */
icon.weight = NTK_DIALOG_ICON_WEIGHT_REGULAR;     /* 0 の場合: 既定値 */
icon.scale = NTK_DIALOG_ICON_SCALE_MEDIUM;        /* 0 の場合: 既定値 */

ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from macOS";                 /* 空にはできません */
alert.message = "This is a native macOS dialog!"; /* NULL の場合: メッセージなし */
alert.style = NTK_DIALOG_STYLE_INFORMATIONAL;
alert.buttons = buttons;
alert.button_count = 3;                           /* 1 以上 */
alert.icon = &icon;                               /* NULL の場合: アプリのアイコン */
alert.show_suppression = 1;
alert.suppression_title = "Don't show this again"; /* NULL の場合: システムのタイトル */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_alert_help, &on_alert_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* 拒否されました。コールバックは呼ばれず、release_user_data はすでに実行されています。 */
    return;
}

/* 後で、どのスレッドからでも: リクエストは NTK_DIALOG_ERROR_CANCELED で完了し、アラートが
   閉じます。完了済みの ID や不明な ID では何も起きません。 */
ntk_dialog_cancel(request_id);
```

<!-- id: open-and-save-panels src: 1e749498 -->
### オープンパネルと保存パネル

選ばずに閉じられたパネルはエラーではありません。リクエストは `NTK_DIALOG_ERROR_NONE` で完了し、オープンパネルでは `ntk_dialog_result_path_count` が 0、保存パネルでは `ntk_dialog_result_save_path` が `NULL` です。`ntk_dialog_result_directory` は、オープンパネルではパネルが閉じたときに表示していたディレクトリ、保存パネルでは選ばれたパスのフォルダです。選ばずに閉じられたパネルでは `""` で、`NULL` になるのはアラートだけです。`allowed_types` には、ドットを除いたファイル名の拡張子を入れます。`NULL` と 0 では絞り込みません。`directory` が `NULL` の場合は、最初のフォルダをシステムが選びます。`""` は拒否されます。

```c
static void NTK_CALL on_panel_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_OPEN_PANEL: {
        size_t count = ntk_dialog_result_path_count(result);   /* 0 の場合: 選ばずに閉じられました */
        for (size_t i = 0; i < count; ++i) {
            size_t size = 0;
            const char* path = ntk_dialog_result_path_at(result, i, &size);   /* UTF-8 */
            (void)path;
        }
        const char* directory = ntk_dialog_result_directory(result, NULL);
        (void)directory;
        break;
    }
    case NTK_DIALOG_ANSWER_SAVE_PANEL: {
        const char* path = ntk_dialog_result_save_path(result, NULL);   /* NULL の場合: 選ばずに閉じられました */
        (void)path;
        break;
    }
    default:
        break;
    }
    ntk_dialog_result_free(result);
}

/* --- オープンパネル: ファイル ----------------------------------------- */
const char* const types[] = { "txt", "png" };

ntk_dialog_open_panel_request open;
memset(&open, 0, sizeof(open));
open.struct_size = (uint32_t)sizeof(open);
open.title = "Select files";
open.message = "Please select files to open.";
open.choose = NTK_DIALOG_CHOOSE_FILES;            /* 0 の場合: ファイル */
open.allows_multiple = 1;                         /* 0 の場合: 1 つのファイル */
open.allowed_types = types;
open.allowed_type_count = 2;
open.directory = NULL;                            /* NULL の場合: システムが選びます */

ntk_dialog_error error = ntk_dialog_show_open_panel_async(&open, &on_panel_result, NULL, NULL, NULL);

/* --- オープンパネル: 1 つのフォルダ ----------------------------------- */
ntk_dialog_open_panel_request folder;
memset(&folder, 0, sizeof(folder));
folder.struct_size = (uint32_t)sizeof(folder);
folder.title = "Select a folder";
folder.message = "Please select a folder to open.";
folder.choose = NTK_DIALOG_CHOOSE_DIRECTORIES;

error = ntk_dialog_show_open_panel_async(&folder, &on_panel_result, NULL, NULL, NULL);

/* --- 保存パネル ------------------------------------------------------- */
const char* const save_types[] = { "txt" };

ntk_dialog_save_panel_request save;
memset(&save, 0, sizeof(save));
save.struct_size = (uint32_t)sizeof(save);
save.title = "Save File";
save.message = "Choose a destination";
save.name_field = "default";                      /* NULL の場合: 空の名前 */
save.allowed_types = save_types;
save.allowed_type_count = 1;

/* out_request_id は NULL で構いません。その場合、リクエストはキャンセルできません。 */
error = ntk_dialog_show_save_panel_async(&save, &on_panel_result, NULL, NULL, NULL);
```

| エラー | 返り値 / 完了 | 意味 |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | 両方 | 受け付けた、または応答があった（選ばずに閉じられたパネルも含みます） |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 返り値 | `NULL` のリクエストやコールバック、不正な UTF-8、2.0.0 のサイズ未満の `struct_size`、0 でない予約フィールド、ボタンがない、またはタイトルのないボタン、範囲外のスタイル・アイコンの種類（0 を含む）・レンダリングモード・ウェイト・スケール・`choose`、負または有限でない `point_size`、個数が 0 でないのに `NULL` の配列、`show_suppression` が 0 なのに指定した `suppression_title`、または `""` の `directory` です |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 完了 | 空のタイトル（`NULL` のタイトルを含む）、2 つ以上の既定のボタン、または不正なアイコン（レンダリングモードのないシンボルや、1〜3 個の色を持たないパレットなど）です（`DialogError.invalidConfiguration`） |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | 返り値 | このライブラリが知らない 0 以外のフィールドを持つ、新しい `struct_size` です |
| `NTK_DIALOG_ERROR_CANCELED` | 完了 | `ntk_dialog_cancel`（`DialogError.cancelled`） |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | 完了 | アプリがダイアログのモーダルセッションを終わらせました（`DialogError.cancelledBySystem`） |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | 完了 | ダイアログを表示しようとしたときに、アプリが前面にありませんでした（`DialogError.notForeground`） |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | 完了 | ダイアログがライブラリの知らない値を返したか、システムが失敗しました（`DialogError.executionFailed`） |

`NTK_DIALOG_ERROR_NOT_INITIALIZED`、`NTK_DIALOG_ERROR_UNKNOWN`、`NTK_DIALOG_ERROR_OUT_OF_MEMORY`、`NTK_DIALOG_ERROR_HOST_START_FAILED` は宣言されていますが、macOS では返りません。

| Swift API | C ABI |
|---|---|
| `show(.alert(...), presenter: .foreground)`、`showDialog` | `ntk_dialog_show_alert_async` |
| `show(.openPanel(...), presenter: .foreground)`、`showFileDialog`、`showMultiFileDialog`、`showFolderDialog`、`showMultiFolderDialog` | `ntk_dialog_show_open_panel_async`（`choose`、`allows_multiple`） |
| `show(.savePanel(...), presenter: .foreground)`、`showSaveFileDialog` | `ntk_dialog_show_save_panel_async` |
| `cancel(_:)` | `ntk_dialog_cancel` |
| `onHelp` | `ntk_dialog_show_alert_async` の `help` コールバック |
| `DialogAnswer` | `ntk_dialog_result_answer_kind` |
| `DialogAnswer.button(index:title:suppressionChecked:)` | `ntk_dialog_result_button_index`、`ntk_dialog_result_button_title`、`ntk_dialog_result_suppression_checked` |
| `DialogAnswer.openPanel(paths:directory:)` | `ntk_dialog_result_path_count`、`ntk_dialog_result_path_at`、`ntk_dialog_result_directory` |
| `DialogAnswer.savePanel(path:)` | `ntk_dialog_result_save_path` |
| - | `ntk_dialog_result_free` |

Swift API には、C ABI にないものがあります。`accessoryView`、C のオープンパネルのリクエストにない `OpenDialogOptions`（C のリクエストにあるのは、何を選ぶか、`allows_multiple`、`allowed_types`、`directory` です。`showsHiddenFiles`、`canCreateDirectories`、`canSelectHiddenExtension`、`treatsFilePackagesAsDirectories`、`allowsOtherFileTypes`、`resolvesAliases`、`isExtensionHidden`、`prompt` は Swift にだけあります）、前面にウィンドウがないアプリでのダイアログ（`.applicationModal`）、そして確認するウィンドウの指定（`.keyOrMainWindow`、`.window(_:)`）です。
