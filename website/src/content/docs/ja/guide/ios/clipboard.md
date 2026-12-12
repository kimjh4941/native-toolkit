---
title: "Clipboard 機能 (iOS)"
sidebar:
  label: "Clipboard 機能"
  order: 10
translation:
  intro: "186e6a61"
---

iOS 18.0 以降のシステムペーストボード（`UIPasteboard`）です。iOS ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | 成果物 |
|---|---|---|---|
| Swift API | `IosClipboardManager` | `import IosLibrary` | `ios-native-toolkit-{{lib.ios}}.xcframework` |
| C ABI | `ntk_clipboard_*` | `<IosLibraryCApi/NativeToolkitC/Clipboard.h>` | `ios-native-toolkit-capi-{{lib.ios}}.xcframework`（`ios-native-toolkit-{{lib.ios}}.xcframework` と組み合わせて使います） |

- 最小デプロイメントターゲット: iOS 18.0
- Xcode: Swift API を使ってビルドするには 26.3 以降
- 対応範囲: コピーと追記、同期読み取り、メタデータのスナップショット、名前付き・ユニークペーストボード、リクエストごとにキャンセルできる `NSItemProvider` による非同期ロード、パターン検出、変更監視、配置するだけで使える `UIPasteControl` ペーストボタン（Swift API のみ）です。

iOS ライブラリの 2.0.0 でも、モジュール名は `IosLibrary` のままで、1.x のクリップボードの宣言も変わっていません。`RequestBox` を使って任意のスレッドからキャンセルできるロードが加わりました（[1 件のロードをキャンセル（RequestBox）](#cancel-one-load-requestbox)を参照）。ほかの機能とアプリ全体で変わる点は、[iOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md)にまとめています。

<!-- id: iosclipboardmanager src: b3288c6e -->
## IosClipboardManager

`IosClipboardManager` はクリップボードの入口です。通常の用途では `IosClipboardManager.shared` のインスタンスを使います。

```swift
import IosLibrary

let manager = IosClipboardManager.shared
```

<!-- id: threading src: a563265b -->
### スレッド

| メンバー | スレッド |
|---|---|
| `shared` とすべての操作 | メインアクターです。SwiftUI と UIKit のコードは既にメインアクター上で動いています。ほかのコンテキストからは `await MainActor.run { ... }` を使います。ペーストボード自体はメインスレッドで使われます |
| `cancelLoad(_:)` | 任意のスレッドです。メインスレッドを待つことはありません。`shared` を読めない場所（メインアクターの外）では、静的な形式の `IosClipboardManager.cancelLoad(box)` を呼びます |
| コールバック形式の完了ハンドラー | メインアクターで 1 回だけ呼ばれます |
| `startObserving` の `onEvent` | メインスレッドで呼ばれます |
| `init(timeouts:limits:)` で作成したマネージャーの解放 | 任意のスレッドです。後片付け（オブザーバーの削除とロードのキャンセル）は、メインアクターで 1 回だけ実行されます |

`read` と `readData` は、iOS がユーザーにペーストの許可を求めている間、メインスレッドを止めることがあります。[読み取り](#read)を参照してください。

<!-- id: two-calling-styles src: 42d7e4fe -->
### 2 つの呼び出し方式

値を扱うすべての操作に、次の 2 つの形式があります。

- `async throws`（Swift 呼び出し元に推奨）: 型付きの値を返し、失敗時は `ClipboardError` を throw します。
- コールバック: `(isSuccess, value?, errorCode?, errorMessage?)`。戻り値のない操作は `(isSuccess, errorCode?, errorMessage?)` です。

```swift
// async throws（Swift 呼び出し元に推奨）
Task {
    do {
        try await IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample"))
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}

// コールバック（同等）
IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample")) { isSuccess, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil", errorMessage ?? "nil")
}
```

`cancelAllLoads`、`cancelLoad(_:)`、`startObserving`、`stopObserving`、`checkForegroundChange`、`makePasteControl` は同期的に完了するため、同期形式のみを提供します。

以降の例は、サンプルアプリと同じく `async throws` 形式を使用します。SwiftUI の `Button` アクションは同期のため、各呼び出しを `Task { ... }` で包んでいます。

<!-- id: defaults src: ad62e7f7 -->
### 既定値

| 設定 | 既定値 |
|---|---|
| コピーの最大サイズ | 64 MiB |
| ロードの最大サイズ | 64 MiB |
| 画像の最大ピクセル数 | 100,000,000 |
| 検出のタイムアウト | 5 秒 |
| プロバイダロードのタイムアウト | 15 秒 |
| 画像エンコードのタイムアウト | 10 秒 |

`IosClipboardManager(timeouts:limits:)` は、`ClipboardTimeouts` と `ClipboardLimits` から、別の値を持つインスタンスを生成します。どちらのイニシャライザーも、すべての値が 0 より大きくない限り（タイムアウトはさらに有限でない限り）`nil` を返します。そのようなインスタンスは、ロード、監視、変更回数の基準値をそれぞれ独自に持ちます。通常の用途では `shared` を使用してください。C ABI は常に `shared` を使います。

<!-- id: setup src: c913a30f -->
## セットアップ

1. `ios-native-toolkit-{{lib.ios}}.xcframework` を Xcode プロジェクトに追加します。プロジェクトにドラッグし、ターゲットの Frameworks, Libraries, and Embedded Content で "Embed & Sign" に設定します。
2. クリップボードを使用するファイルでライブラリをインポートします。

```swift
import IosLibrary
```

クリップボードには、初期化も `Info.plist` への記載も不要です。フレームワークは独自のプライバシーマニフェスト（`PrivacyInfo.xcprivacy`）を同梱しています。

<!-- id: scope src: 0c86ca1f -->
## スコープ

すべての操作は `scope: PasteboardScope` パラメータを受け取り、既定値は `.general` です。一般ペーストボードはすべてのアプリと共有され、起動をまたいで保持されます。名前付き・ユニークペーストボードは、起動中のアプリ同士でデータを受け渡すためのものです。

```swift
public enum PasteboardScope {
    case general
    case named(String)   // 同一 Team ID のアプリと共有
    case unique(String)  // withUniqueName() で作成。名前は出力値
}
```

<!-- id: use-general src: 3e1bd1b9 -->
### 一般ペーストボードを使う

`.general` は既定値のため、省略もできます。

```swift
let scope: PasteboardScope = .general
```

<!-- id: create-named-pasteboard src: b90fa2a2 -->
### 名前付きペーストボードを作成

`createPasteboard(.named(_:))` は、その名前のペーストボードが存在すれば解決し、なければ作成します。戻り値の `PasteboardScope` を以降の呼び出しに渡してください。空の名前は `CLIPBOARD_INVALID_NAME` で失敗します。

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(
        .named("com.jonghyunkim.nativetoolkit.example.sample")
    )
    // scope == .named("com.jonghyunkim.nativetoolkit.example.sample")
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CreateNamedPasteboard.webp" alt="Example_IosClipboardManager_CreateNamedPasteboard" width="400" />
</p>

<!-- id: use-fixed-named-scope-no-create src: 8dda5012 -->
### 名前付きスコープを参照（作成しない）

作成せずに名前を参照することもできますが、何かが作成するまでは、その名前に対する操作はすべて `CLIPBOARD_UNAVAILABLE` で失敗します。

```swift
let scope = PasteboardScope.named("com.jonghyunkim.nativetoolkit.example.sample")
```

<!-- id: create-unique-pasteboard src: 36595c0e -->
### ユニークペーストボードを作成

`.unique` は名前の生成をシステムに任せます。生成された名前は戻り値のスコープに含まれるため、そのペーストボードを再度使う場合は保持しておいてください。

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(.unique)
    // scope == .unique("<システムが生成した名前>")
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CreateUniquePasteboard.webp" alt="Example_IosClipboardManager_CreateUniquePasteboard" width="400" />
</p>

<!-- id: remove-active-pasteboard src: 9b500ab0 -->
### アクティブなペーストボードを削除

```swift
Task {
    try await IosClipboardManager.shared.removePasteboard(scope)
}
```

`.general` を削除しようとすると `ClipboardError.cannotRemoveGeneralPasteboard` を throw します。存在しない名前の削除は成功します。削除後は、そのスコープに対する操作はすべて `CLIPBOARD_UNAVAILABLE` で失敗します（サンプルアプリの "Probe Last Removed Scope" ボタンは、削除したスコープを読み取ってこれを示します）。

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_RemovePasteboard.webp" alt="Example_IosClipboardManager_RemovePasteboard" width="400" />
</p>

<!-- id: named-and-unique-pasteboards-are-not-a-persistent-store src: ac19dfc6 -->
### 名前付き / ユニークペーストボードは永続ストアではありません

`createPasteboard(.named(_:))` や `.unique` で作成したペーストボードは永続化を意図したものではありませんが、**作成したアプリの終了時に内容が破棄される保証もありません**。iOS 18.7.2 での実測では、アプリを強制終了して再起動した後も、終了前に書き込んだ名前付きペーストボードを読み取れました。システムは、そうしたペーストボードがいつ回収されるかを規定していません。

これらのスコープは起動中のアプリ同士でデータを受け渡す用途にのみ使用し、**機微データは `removePasteboard(_:)` で明示的に削除してください**。アプリの終了に破棄を期待しないでください。強制終了では `deinit` が実行されないため、ライブラリが終了時にクリーンアップを行っても、この状況には対処できません。

設計上、作成元アプリより長く存続させる必要がある共有には、App Group の共有コンテナを使用してください。これは本ライブラリの対応範囲外です。

<!-- id: copy src: da3d07a7 -->
## コピー

`copy` はペーストボードの内容を置き換えます。`ClipboardContent` が、対応するすべての形式を表します。

<!-- id: copy-plain-text src: fa571126 -->
### プレーンテキストをコピー

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("Hello from IosLibraryExample"),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyPlainText.webp" alt="Example_IosClipboardManager_CopyPlainText" width="400" />
</p>

<!-- id: copy-plain-text-empty src: 1977758d -->
### プレーンテキストをコピー（空文字）

空文字も許容され、throw しません。

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText(""), scope: scope)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyPlainTextEmpty.webp" alt="Example_IosClipboardManager_CopyPlainTextEmpty" width="400" />
</p>

<!-- id: copy-html-text src: 31b76201 -->
### HTML テキストをコピー

2 つの表現を持つ 1 つのアイテムとして書き込まれるため、HTML を扱えないアプリでもプレーンテキストのフォールバックを取得できます。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .htmlText(plain: "plain body", html: "<b>html body</b>"),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyHtmlText.webp" alt="Example_IosClipboardManager_CopyHtmlText" width="400" />
</p>

<!-- id: copy-url src: 6350c6fe -->
### URL をコピー

URL は文字列として渡し、ライブラリ内で検証します。`http` / `https` / `file` スキームのみを受け付け、それ以外は `ClipboardError.invalidURL` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(.url("https://www.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyURL.webp" alt="Example_IosClipboardManager_CopyURL" width="400" />
</p>

<!-- id: copy-image-file src: 717f2c41 -->
### 画像ファイルをコピー

ファイルパスから画像を読み込みます。パスが存在しない場合は `ClipboardError.fileNotFound`、画像としてデコードできない場合は `ClipboardError.imageLoadFailed` を throw します。画像のデコードとエンコードは、ペーストボードに書き込む前にメインアクターの外で行います。

```swift
Task {
    guard let path = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png")?.path else { return }
    try await IosClipboardManager.shared.copy(.imageFile(path: path), scope: scope)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyImageFile.webp" alt="Example_IosClipboardManager_CopyImageFile" width="400" />
</p>

<!-- id: copy-image-data src: 40f1a6c7 -->
### 画像データをコピー

画像のバイト列を、既知の画像 UTI を明示して書き込みます。画像としてデコードできないデータは `ClipboardError.invalidImageData` を throw します。

```swift
Task {
    guard let url = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png"),
          let data = try? Data(contentsOf: url) else { return }
    try await IosClipboardManager.shared.copy(
        .imageData(data, utType: "public.png"),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyImageData.webp" alt="Example_IosClipboardManager_CopyImageData" width="400" />
</p>

<!-- id: copy-color src: bdc6a741 -->
### 色をコピー

RGBA の各成分は有限値かつ `0.0...1.0` の範囲である必要があります。範囲外の場合は `ClipboardError.invalidColor` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .color(red: 0.2, green: 0.4, blue: 0.8, alpha: 1.0),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyColor.webp" alt="Example_IosClipboardManager_CopyColor" width="400" />
</p>

<!-- id: copy-custom-data src: f888f5cf -->
### カスタムデータをコピー

アプリ定義の UTI で任意のバイト列を書き込みます。UTI は構文が検証され、不正な場合は `ClipboardError.invalidTypeIdentifier` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .customData(Data([0xCA, 0xFE]), utType: "com.jonghyunkim.nativetoolkit.example.custom"),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyCustomData.webp" alt="Example_IosClipboardManager_CopyCustomData" width="400" />
</p>

アプリの `Info.plist` に宣言していないカスタム UTI は `public.data` に適合しないため、`public.data` としてのファイルロードでは見つかりません。汎用ファイルとしてロードさせたい場合は、`public.data` 自体を指定してください。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .customData(Data(repeating: 0x41, count: 64), utType: "public.data"),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyFileFixture.webp" alt="Example_IosClipboardManager_CopyFileFixture" width="400" />
</p>

<!-- id: copy-multiple-text src: 05d2ea63 -->
### 複数テキストをコピー

同じ形式のプレーンテキストを複数書き込みます。空配列は `ClipboardError.emptyItemList` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .multipleText(["first", "second", "third"]),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyMultipleText.webp" alt="Example_IosClipboardManager_CopyMultipleText" width="400" />
</p>

<!-- id: copy-multi-representation src: f9bdd930 -->
### 複数表現をコピー

1 つのアイテムに複数の表現を UTI をキーとして持たせます。受け取る側のアプリが解釈できる表現を選びます。空の辞書は `ClipboardError.emptyItemList` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .multiRepresentation([
            "public.plain-text": Data("multi representation".utf8),
            "public.utf8-plain-text": Data("multi representation".utf8)
        ]),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyMultiRepresentation.webp" alt="Example_IosClipboardManager_CopyMultiRepresentation" width="400" />
</p>

<!-- id: copy-options src: 36ecc674 -->
## コピーオプション

`ClipboardCopyOptions` は `copy` のプライバシー設定を表します。既定値は `localOnly: true`、有効期限なしです。

```swift
public struct ClipboardCopyOptions {
    public let localOnly: Bool       // 近くのデバイスへ転送しない（ユニバーサルクリップボード）
    public let expirationDate: Date? // この時刻を過ぎるとシステムがアイテムを破棄する
    public static let `default` = ClipboardCopyOptions(localOnly: true, expirationDate: nil)
}
```

<!-- id: copy-with-localonly src: d4ba5ed2 -->
### localOnly を指定してコピー

`localOnly: true` は、ユニバーサルクリップボードで近くのデバイスへアイテムを渡さないようシステムに要求します。デバイス間の転送を意図する場合にのみ `false` を指定してください。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("LOCALONLY-BODY"),
        options: ClipboardCopyOptions(localOnly: true, expirationDate: nil),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyLocalOnly.webp" alt="Example_IosClipboardManager_CopyLocalOnly" width="400" />
</p>

<!-- id: copy-with-expirationdate src: 92b4067b -->
### expirationDate を指定してコピー

指定する日時は未来である必要があります。過去の日時は `ClipboardError.invalidExpirationDate` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("expiring body"),
        options: ClipboardCopyOptions(
            localOnly: true,
            expirationDate: Date().addingTimeInterval(30)
        ),
        scope: scope
    )
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_CopyExpiring.webp" alt="Example_IosClipboardManager_CopyExpiring" width="400" />
</p>

<!-- id: append src: 117ab202 -->
## 追記

`append` は、既にペーストボードにあるアイテムを置き換えずに、その後ろにアイテムを追加します。

<!-- id: append-plain-text src: eb6607ee -->
### プレーンテキストを追記

```swift
Task {
    try await IosClipboardManager.shared.append(.plainText("appended item"), scope: scope)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_AppendPlainText.webp" alt="Example_IosClipboardManager_AppendPlainText" width="400" />
</p>

<!-- id: append-url src: c253a726 -->
### URL を追記

```swift
Task {
    try await IosClipboardManager.shared.append(.url("https://developer.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_AppendURL.webp" alt="Example_IosClipboardManager_AppendURL" width="400" />
</p>

<!-- id: append-does-not-carry-privacy-options src: 051f4afb -->
### 追記はプライバシーオプションを引き継ぎません

`append` は `ClipboardCopyOptions` を受け取れず、直前の `copy` で指定した `localOnly` / `expirationDate` が追記したアイテムに適用される保証もありません。**機微データには必ず `copy(_:options:)` を使用してください。**

<!-- id: read-inspect src: cbaa9c6c -->
## 読み取り / 確認

<!-- id: read src: 14315bb4 -->
### 読み取り

ペーストボードを同期的に読み取ります。読み取るのは、各アイテムの型識別子、テキスト、URL です。大きなペイロード（画像のバイト列）は結果に含まれず、UTI のみが報告されます。空のペーストボードはエラーではなく**正常な状態**で、`numberOfItems` が `0` になります。

```swift
Task {
    let result = try await IosClipboardManager.shared.read(scope: scope)
    print(result.numberOfItems)
    for item in result.items {
        // item.typeIdentifiers, item.text, item.urlString, item.imageDataUTType
    }
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_Read.webp" alt="Example_IosClipboardManager_Read" width="400" />
</p>

**`read` はメインスレッドを止めることがあります。** ほかのアプリが書き込んだ内容の場合、iOS はユーザーにペーストの許可を求め、`read` はその回答をメインスレッドで待ちます。ユーザーが答えるまで、アプリは応答しません。実機（iOS 18.7.2）での測定では、ユーザーが答えるまでの 44 秒間メインスレッドが止まり、システムはアプリを終了しませんでした。iOS 26.2 のシミュレーターでは、アプリがバックグラウンドにある間にも確認ダイアログが表示されました。自分のアプリが書き込んだ内容は、確認ダイアログなしで読み取れます。

- `read` と `readData` は、メインスレッドが待ってもよい場所でだけ呼んでください。たとえば、ペーストを求めるタップへの応答です。
- メインスレッドを止めずに読み取るには、[`loadItem`](#load-async) を使います。回答を待つ間は、リクエストボックスを使って任意のスレッドからキャンセルできます（[1 件のロードをキャンセル（RequestBox）](#cancel-one-load-requestbox)を参照）。
- 拒否されたペーストはエラーではありません。`read` は型識別子もテキストも持たない 1 つのアイテムを返し、`readData` は `nil` を返します。

<!-- id: read-data src: 88c5c295 -->
### データを読み取り

指定した UTI で登録されたバイト列を返します。一致するアイテムがない場合は `nil` を返します。`read` と同じく、ユーザーがペーストを許可するのをメインスレッドで待つことがあります。

```swift
Task {
    let data = try await IosClipboardManager.shared.readData(utType: "public.png", scope: scope)
    print(data?.count ?? 0)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_ReadData.webp" alt="Example_IosClipboardManager_ReadData" width="400" />
</p>

<!-- id: snapshot src: beb50d98 -->
### スナップショット

本文に触れず、メタデータのみを読み取ります。事前確認にはこちらを使用してください。iOS 16 以降の許可ダイアログと iOS 14 以降のアクセス通知のいずれも発生させないと Apple が明記している API のみで構成しています。`typeIdentifiers` は最初のアイテムの型を、`allTypeIdentifiers` はすべてのアイテムの型をペーストボード上の順に保持します。

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(scope: scope)
    // snapshot.hasStrings, snapshot.hasURLs, snapshot.hasImages, snapshot.hasColors
    // snapshot.numberOfItems, snapshot.typeIdentifiers, snapshot.allTypeIdentifiers
    if snapshot.hasStrings {
        // ペースト用の UI を表示する
    }
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_Snapshot.webp" alt="Example_IosClipboardManager_Snapshot" width="400" />
</p>

`hasStrings` では、特定の型としてのペーストが成功するかどうかは判断できません。たとえば `public.vcard` は `public.plain-text` のサブタイプではなく兄弟型のため、`hasStrings` を満たしていてもプレーンテキストとしてはロードできません。受け付ける型は明示的に宣言してください（[ペーストコントロール](#paste-control)を参照）。

<!-- id: snapshot-matching-types src: 12997410 -->
### スナップショット（型を指定）

`matchingTypes` を渡すと、指定した型を持つアイテムのインデックスも取得できます。`matchingTypes` を指定しなかった場合、`matchingItemIndexes` は `nil` になります。

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(
        matchingTypes: ["public.plain-text"],
        scope: scope
    )
    print(snapshot.matchingItemIndexes ?? [])
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_SnapshotMatching.webp" alt="Example_IosClipboardManager_SnapshotMatching" width="400" />
</p>

<!-- id: privacy-prompts-and-notifications src: b30fb392 -->
### プライバシー: 確認ダイアログと通知

`read` / `readData` / `loadItem` / `detectValues` はペーストボードからデータを取得するため、システムの判断により iOS 16 以降の許可ダイアログや iOS 14 以降のアクセス通知が表示されることがあります。事前確認には `snapshot` と `detectPatterns` を使用してください。

| 操作 | ユーザーにペーストの許可を求めるとき |
|---|---|
| `read`、`readData` | 回答をメインスレッドで待ちます。拒否されたペーストは空のアイテム / `nil` を返します |
| `loadItem` | メインスレッドを止めません。15 秒のタイムアウトには回答までの時間も含まれます（`CLIPBOARD_TIMED_OUT`。その後の回答では何も届きません）。拒否されたペーストは `CLIPBOARD_LOAD_FAILED` です |
| `detectValues` | メインスレッドを止めません。5 秒のタイムアウトには回答までの時間も含まれます（`CLIPBOARD_TIMED_OUT`）。拒否されたペーストは `CLIPBOARD_DETECTION_FAILED` です |

`UIPasteControl`（`makePasteControl` 経由）は iOS 16 以降の許可ダイアログを回避しますが、iOS 14 以降のアクセス通知も回避すると Apple は明記していません。いずれかが表示されないことを前提にする場合は、対象 OS バージョンの実機で確認してください。

<!-- id: load-async src: 8d10422f -->
## 非同期ロード

`loadItem` は、最初に一致したアイテムを `NSItemProvider` 経由で解決します。表現の変換や、メインスレッド外での画像デコードが可能です。`read` だけでは足りない場合や、メインスレッドにペーストの確認ダイアログを待たせたくない場合に使用してください（[プライバシー: 確認ダイアログと通知](#privacy-prompts-and-notifications)を参照）。

<!-- id: load-text src: c6d448d9 -->
### テキストをロード

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.text, scope: scope)
    if case .text(let value) = item {
        print(value.count)
    }
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_LoadText.webp" alt="Example_IosClipboardManager_LoadText" width="400" />
</p>

<!-- id: load-url src: 6fe0402f -->
### URL をロード

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.url, scope: scope)
    if case .url(let value) = item {
        print(value)
    }
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_LoadURL.webp" alt="Example_IosClipboardManager_LoadURL" width="400" />
</p>

<!-- id: load-image src: 32459aee -->
### 画像をロード

画像はバックグラウンドの executor 上で PNG に再エンコードされるため、戻り値の UTI は常に `public.png` になります。

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.image, scope: scope)
    if case .imageData(let data, let utType) = item {
        print(data.count, utType)
    }
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_LoadImage.webp" alt="Example_IosClipboardManager_LoadImage" width="400" />
</p>

<!-- id: load-file src: bdc22d7c -->
### ファイルをロード

アイテムを一時ファイルにコピーし、その URL を引き渡します。**戻り値の URL とその親ディレクトリの所有権は呼び出し元に移る**ため、使い終わったら削除してください。引き渡されなかったファイル（失敗・キャンセル・タイムアウト）は、ライブラリ内部でクリーンアップします。

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(
        .file(utType: "public.data"),
        scope: scope
    )
    if case .file(let url) = item {
        let size = (try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? -1
        print(size)
        // ファイル単体ではなく、ライブラリが引き渡したディレクトリを削除します。
        try? FileManager.default.removeItem(at: url.deletingLastPathComponent())
    }
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_LoadFile.webp" alt="Example_IosClipboardManager_LoadFile" width="400" />
</p>

`ClipboardLoadedItem` をはじめ、ライブラリの列挙型は frozen ではありません。サンプルアプリと同じく、列挙型に対する `switch` には `@unknown default` の分岐が必要です。

<!-- id: cancel-all-loads src: 379fc5a5 -->
### すべてのロードをキャンセル

キャンセルされたロードは、`async throws` 形式では `ClipboardError.cancelled`（`CLIPBOARD_CANCELLED`）を throw し、コールバック形式では同じコードとともに `isSuccess == false` を報告します。呼び出し元は、これを無視してよい正常な結果として扱えます。キャンセルの方法は 4 つあります。

| 方法 | キャンセルするもの | スレッド |
|---|---|---|
| `cancelAllLoads()` | このマネージャーの保留中のロードすべて（`loadItem` の 3 つの形式のすべて）。後から開始したロードはキャンセルされません | メインアクター |
| コールバック形式が返す `ClipboardLoadToken` の `cancel()` | そのロード | メインアクター |
| `async` 形式を待っているタスクのキャンセル | そのロード | 任意 |
| `loadItem(_:scope:requestBox:completion:)` の `RequestBox` を渡した `cancelLoad(_:)` | そのロード。開始前でもキャンセルできます | 任意 |

```swift
IosClipboardManager.shared.cancelAllLoads()
```

コールバック形式は `ClipboardLoadToken` を返すため、個別のロードだけをキャンセルすることもできます。

```swift
let token = IosClipboardManager.shared.loadItem(.image, scope: scope) { isSuccess, item, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil")
}
token.cancel()
```

ほかのスレッドから、またはロードの開始前にキャンセルするには、リクエストボックスを使います。[1 件のロードをキャンセル（RequestBox）](#cancel-one-load-requestbox)を参照してください。

<!-- id: detect src: e148240a -->
## 検出

データ検出は、ペーストボードが何を*含むか*を報告します。`detectPatterns` は、本文を読み取らずに（したがって許可ダイアログを出さずに）これを行います。

```swift
public enum ClipboardDetectionPattern: String, CaseIterable {
    case probableWebURL, probableWebSearch, number, link, emailAddress, phoneNumber
    case postalAddress, calendarEvent, flightNumber, moneyAmount, shipmentTrackingNumber
}
```

サンプルアプリの Detect セクションの先頭には、値を単独でコピーする 2 つのボタン（"Copy Number Fixture (42 only)"、"Copy Search Fixture (phrase only)"）があります。[number と probableWebSearch はクリップボード全体を分類します](#number-and-probablewebsearch-classify-the-whole-clipboard)を参照してください。

<!-- id: detect-patterns src: 64ddc56f -->
### パターンを検出

要求したパターンのうち、検出されたものを返します。空のパターン集合を渡すと `ClipboardError.emptyDetectionPatterns` を throw します。

```swift
Task {
    let patterns = try await IosClipboardManager.shared.detectPatterns(
        Set(ClipboardDetectionPattern.allCases),
        scope: scope
    )
    print(patterns.map(\.rawValue).sorted())
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_DetectPatterns.webp" alt="Example_IosClipboardManager_DetectPatterns" width="400" />
</p>

<!-- id: detect-values src: 498b1ac3 -->
### 値を検出

検出された値そのものを返します。この操作は内容を読み取るため、iOS がユーザーにペーストの許可を求めることがあります（[プライバシー: 確認ダイアログと通知](#privacy-prompts-and-notifications)を参照）。メインスレッドは止めません。

```swift
Task {
    let values = try await IosClipboardManager.shared.detectValues(
        Set(ClipboardDetectionPattern.allCases),
        scope: scope
    )
    print(values.detectedPatterns.count)
    // values.links, values.emailAddresses, values.phoneNumbers, values.postalAddresses,
    // values.calendarEvents, values.flightNumbers, values.moneyAmounts,
    // values.shipmentTrackingNumbers, values.number, values.probableWebURL, values.probableWebSearch
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_DetectValues.webp" alt="Example_IosClipboardManager_DetectValues" width="400" />
</p>

<!-- id: number-and-probablewebsearch-classify-the-whole-clipboard src: 039f1b7f -->
### number と probableWebSearch はクリップボード全体を分類します

`number` と `probableWebSearch` は、内容から出現箇所を抽出するのではなく、クリップボード**全体**を分類します。数値に言及しているだけの文章は、数値でも検索語句でもありません。そのため、混在した内容ではこの 2 つのパターンは検出されません。これらを確認する場合は、値だけを単独でコピーしてください。

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText("42"), scope: scope)                 // number
}
// または
Task {
    try await IosClipboardManager.shared.copy(.plainText("swift concurrency"), scope: scope)  // probableWebSearch
}
```

<!-- id: detection-has-no-cancellation-token src: df524e5a -->
### 検出にキャンセルトークンはありません

`detectPatterns` / `detectValues` は `UIPasteboard` の `async` 検出 API をラップしていますが、この API はキャンセルに対応していません。Task のキャンセルや内部の 5 秒タイムアウトは直ちに呼び出し元へ制御を返しますが、その裏でシステム呼び出しが動き続ける可能性があります。その結果は破棄されます。

<!-- id: observe src: 91b715cf -->
## 変更監視

<!-- id: start-observing src: 80f4af8b -->
### 監視を開始

1 つのスコープについて変更の監視を開始します。2 回目の呼び出し（同じスコープでも別のスコープでも）は、まず直前の監視を停止するため、1 つのマネージャーで同時に有効な購読は常に 1 つだけです。新しいスコープを解決できない場合、`startObserving` は `pasteboardUnavailable` を throw します。このとき、直前の監視は既に停止しています。

イベントはメインスレッド上で配信されます。

```swift
do {
    try IosClipboardManager.shared.startObserving(scope: scope) { event in
        switch event.kind {
        case .changed(let typesAdded, let typesRemoved):
            print(typesAdded, typesRemoved)
        case .removed:
            // 名前付きペーストボード自体が削除された
            break
        case .changedDetectedOnForeground:
            // 2.0.0 では配信されません。checkForegroundChange を使用します
            break
        @unknown default:
            break
        }
    }
} catch let error as ClipboardError {
    // pasteboardUnavailable: スコープを解決できず、監視は開始されていません
    print(error.errorCode)
} catch {
    // startObserving は `throws` と宣言されているため、catch を網羅する必要があります。ライブラリが throw するのは ClipboardError だけです
    print(error.localizedDescription)
}
```

`UIPasteboard.changedNotification` は、**このアプリがフォアグラウンドにある間にこのアプリが行った変更**に対してのみ通知されます。他のアプリによる変更や、バックグラウンド中の変更では通知が発生しません。その場合は `checkForegroundChange` を使用してください。

`IosClipboardManager.shared` の監視は、C ABI が開始・停止する監視と同じものです。両方を使うアプリでは、どちらの側から開始しても、もう一方の監視が置き換わります。

<!-- id: stop-observing src: 4fee1f49 -->
### 監視を停止

監視を停止します。この呼び出しの後は、既にキューに入っているものも含めて、イベントは配信されません。監視していない場合は何もしません。

```swift
IosClipboardManager.shared.stopObserving()
```

サンプルアプリと同じく、監視を行っている画面を破棄するときに呼び出してください。

```swift
.onDisappear {
    IosClipboardManager.shared.stopObserving()
}
```

<!-- id: check-foreground-change src: dccc4a5e -->
### フォアグラウンド復帰時の変更確認

ペーストボードの `changeCount` を、このマネージャーが最後に記録した値と比較し、変化したかどうかを返します。内容は読み取りません。通知が発生しない変更を拾うため、アプリがフォアグラウンドへ復帰したときに呼び出してください。

```swift
let changed = IosClipboardManager.shared.checkForegroundChange(scope: scope)
```

あるスコープに対する最初の呼び出しは基準値を確立するため、必ず `false` を返します。基準値は `startObserving` や変更通知の受信によっても更新されます。戻り値の `Bool` では「解決できて変化がない」と「解決できない」を区別できません。その違いが必要な場合は `snapshot` を使用してください。

<!-- id: paste-control src: 5da13822 -->
## ペーストコントロール

`UIPasteControl` はシステムのペーストボタンです。ユーザーのタップ自体が同意にあたるため、iOS 16 以降の許可ダイアログを回避できます。ペーストコントロールに C ABI はありません。

<!-- id: make-paste-control src: 2a490a87 -->
### ペーストコントロールを作成

`makePasteControl` は、配置するだけで使える 1 つのビュー（`ClipboardPasteControlContainerView`）を返します。内部のレシーバーは自動的にレスポンダチェーンへ加わるため、返されたビューをそのままビュー階層に追加してください。その `control` プロパティが `UIPasteControl` そのものです。

`acceptedTypes` は空にできず（`ClipboardError.invalidRequest`）、各要素は有効な UTI である必要があります（`ClipboardError.invalidTypeIdentifier`）。

```swift
let pasteView = try IosClipboardManager.shared.makePasteControl(
    acceptedTypes: ["public.plain-text", "public.url", "public.image"],
    onPaste: { items in
        print(items.count)
    },
    onPartialFailure: { errors in
        // ペーストされたアイテムの一部をロードできなかった場合
        print(errors.map(\.errorCode))
    },
    onPasteFailure: { error in
        // ペースト自体が失敗した場合
        print(error.errorCode)
    }
)
```

`displayMode` の既定値は `.iconAndLabel` です。ボタンの見た目を変える場合は `.iconOnly` / `.labelOnly` / `.arrowAndLabel` を指定します。ペーストの動作はどのモードでも同じです。

SwiftUI では、サンプルアプリと同じく、独自の `UIViewRepresentable` でラップします。

```swift
struct ClipboardPasteControlView: UIViewRepresentable {
    let acceptedTypes: [String]
    let onPaste: ([ClipboardLoadedItem]) -> Void
    let onPartialFailure: ([ClipboardError]) -> Void
    let onPasteFailure: (ClipboardError) -> Void
    let onCreationFailure: (ClipboardError) -> Void

    func makeUIView(context: Context) -> UIView {
        do {
            let container = try IosClipboardManager.shared.makePasteControl(
                acceptedTypes: acceptedTypes,
                onPaste: onPaste,
                onPartialFailure: onPartialFailure,
                onPasteFailure: onPasteFailure
            )
            return container
        } catch let error as ClipboardError {
            // makeUIView 内で同期的に報告すると "Modifying state during view update" が発生する
            // ため、次のメインアクターのターンへ遅延させます。
            Task { @MainActor in onCreationFailure(error) }
            return UIView()
        } catch {
            Task { @MainActor in onCreationFailure(.unknown(ClipboardFailureDetail(systemError: error))) }
            return UIView()
        }
    }

    func updateUIView(_ uiView: UIView, context: Context) {}
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_PasteControl.webp" alt="Example_IosClipboardManager_PasteControl" width="400" />
</p>

ペーストボタンは、他の箇所で使用している `scope` とは無関係に、常にシステムの一般ペーストボードを対象とします。

保留中のペーストがキャンセルされた場合（新しいペーストが発生した場合や、ビューが破棄された場合）、`onPaste` / `onPartialFailure` / `onPasteFailure` は**呼び出されません**。キャンセルは呼び出し元が起点であり、ペースト結果としては通知しません。

ボタンとレシーバーを個別に配置する必要がある高度なケースには `PasteControlFactory.makeComponents` を使用できます。その場合、レシーバーの保持と配置は**呼び出し元の責任**になります。

<!-- id: clear src: 45124192 -->
## クリア

スコープからすべてのアイテムを削除します。ペーストボード自体は残ります。

```swift
Task {
    try await IosClipboardManager.shared.clear(scope: scope)
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_Clear.webp" alt="Example_IosClipboardManager_Clear" width="400" />
</p>

<!-- id: error-handling src: 37d0994a -->
## エラー処理

`async throws` 形式は `ClipboardError` を throw します。コールバック形式は同じ失敗を `errorCode` / `errorMessage` で報告し、成功時はいずれも `nil` になります。

`errorMessage` はケースごとに固定の英語文字列で、**入力値を埋め込みません**。そのままログに出力しても安全です。`diagnosticDetail` はドメインと数値のコードを持ち、`ClipboardFailureDetail` を保持するケースでのみ設定されます。

| `errorCode` | ケース | 原因 | エラーメッセージ |
|---|---|---|---|
| `CLIPBOARD_EMPTY_CONTENT` | `emptyContent` | テキストも HTML も含まない内容 | `"Clipboard content is empty. Please provide text or HTML."` |
| `CLIPBOARD_EMPTY_ITEMS` | `emptyItemList` | `.multipleText([])` または `.multiRepresentation([:])` | `"No items provided for clipboard copy."` |
| `CLIPBOARD_EMPTY_PATTERNS` | `emptyDetectionPatterns` | 空のパターン集合で検出を呼び出した | `"No detection patterns were specified."` |
| `CLIPBOARD_INVALID_URL` | `invalidURL` | URL が空、またはスキームが `http` / `https` / `file` 以外 | `"The URL is invalid."` |
| `CLIPBOARD_INVALID_TYPE` | `invalidTypeIdentifier` | UTI の構文が不正 | `"The uniform type identifier is invalid."` |
| `CLIPBOARD_INVALID_NAME` | `invalidPasteboardName` | ペーストボード名が空、または使用できない | `"The pasteboard name is invalid."` |
| `CLIPBOARD_INVALID_COLOR` | `invalidColor` | RGBA の成分が有限値でない、または `0.0...1.0` の範囲外 | `"Color components must be finite and within 0.0...1.0."` |
| `CLIPBOARD_INVALID_IMAGE_DATA` | `invalidImageData` | 渡されたバイト列を画像としてデコードできない | `"The provided image data could not be decoded."` |
| `CLIPBOARD_INVALID_EXPIRATION` | `invalidExpirationDate` | `expirationDate` が未来ではない | `"expirationDate must be in the future."` |
| `CLIPBOARD_INVALID_REQUEST` | `invalidRequest` | リクエストが不正（`acceptedTypes` が空、またはほかのリクエストが既に使っている `RequestBox`） | `"The request is invalid."` |
| `CLIPBOARD_CONTENT_TOO_LARGE` | `contentTooLarge` | ペイロードが上限（既定 64 MiB）を超えた | `"The clipboard content exceeds the configured size limit."` |
| `CLIPBOARD_FILE_NOT_FOUND` | `fileNotFound` | `.imageFile(path:)` のパスが存在しない | `"The requested file was not found."` |
| `CLIPBOARD_IMAGE_LOAD_FAILED` | `imageLoadFailed` | ファイルは存在するが画像としてデコードできない | `"Failed to load the image."` |
| `CLIPBOARD_IMAGE_ENCODE_FAILED` | `imageEncodingFailed` | ペーストされた画像を PNG に再エンコードできない | `"Failed to encode the pasted image."` |
| `CLIPBOARD_UNAVAILABLE` | `pasteboardUnavailable` | 名前付き / ユニークペーストボードを解決できない | `"The requested pasteboard is unavailable."` |
| `CLIPBOARD_CANNOT_REMOVE_GENERAL` | `cannotRemoveGeneralPasteboard` | `removePasteboard(.general)` を呼び出した | `"The general pasteboard cannot be removed."` |
| `CLIPBOARD_NO_MATCHING_ITEM` | `noMatchingItem` | 要求した型を持つアイテムがない | `"No clipboard item matches the requested type."` |
| `CLIPBOARD_LOAD_FAILED` | `providerLoadFailed` | `NSItemProvider` がアイテムのロードに失敗した、またはユーザーがペーストを拒否した | `"Failed to load the clipboard item."` |
| `CLIPBOARD_UNEXPECTED_TYPE` | `unexpectedType` | アイテムを要求した型へ変換できない | `"The clipboard item could not be converted to the requested type."` |
| `CLIPBOARD_FILE_COPY_FAILED` | `fileCopyFailed` | ペーストされたファイルの一時領域へのコピーに失敗した | `"Failed to copy the pasted file."` |
| `CLIPBOARD_CANCELLED` | `cancelled` | 呼び出し元がロードをキャンセルした | `"The clipboard load was cancelled."` |
| `CLIPBOARD_TIMED_OUT` | `timedOut` | 操作がタイムアウトした（ユーザーがペーストの確認ダイアログに答えるまでの時間も含みます） | `"The clipboard operation timed out."` |
| `CLIPBOARD_DETECTION_FAILED` | `detectionFailed` | データ検出システムが失敗を報告した、または `detectValues` でユーザーがペーストを拒否した | `"Pattern detection failed."` |
| `CLIPBOARD_UNKNOWN` | `unknown` | 分類できないシステムエラー | `"An unknown error occurred."` |

空のクリップボードは、これらのエラーには**該当しません**。`read` は `numberOfItems == 0` を返し、`readData` は `nil` を返します。いずれも正常な状態です。

```swift
Task {
    do {
        try await IosClipboardManager.shared.copy(.url("example.com"), scope: scope)
    } catch ClipboardError.invalidURL {
        // スキームがない
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}
```

サンプルアプリの Error Cases セクションは、`CLIPBOARD_EMPTY_ITEMS`、`CLIPBOARD_FILE_NOT_FOUND`、`CLIPBOARD_INVALID_TYPE`、`CLIPBOARD_INVALID_URL`、`CLIPBOARD_INVALID_COLOR`、`CLIPBOARD_CANNOT_REMOVE_GENERAL`、`CLIPBOARD_UNAVAILABLE`（存在しない名前付きペーストボードの監視）、`CLIPBOARD_EMPTY_PATTERNS`、`CLIPBOARD_INVALID_REQUEST`（受け付ける型のないペーストコントロール）を発生させます。

<!-- id: cancel-one-load-requestbox src: 3a941d59 -->
## 1 件のロードをキャンセル（RequestBox）

`loadItem(_:scope:requestBox:completion:)` は、コールバック形式と同じロードを、呼び出しの前に作成した `RequestBox` のリクエストとして行います。`cancelLoad(_:)` は、そのリクエストを任意のスレッドからキャンセルします。ロードの開始前でもキャンセルでき、メインスレッドを待つことはありません。完了ハンドラーはメインスレッドで必ず 1 回だけ呼ばれ、呼び出しの中で呼ばれることはありません。

| 完了ハンドラー | 条件 |
|---|---|
| `(true, item, nil, nil)` | アイテムをロードできた |
| `(false, nil, "CLIPBOARD_CANCELLED", <固定の文字列>)` | 結果より先に `cancelLoad(_:)` がボックスを閉じた。ロード中の場合と、呼び出しの前の場合（このときは何も読み取りません）があります。`cancelAllLoads()` でも同じです |
| `(false, nil, "CLIPBOARD_INVALID_REQUEST", <固定の文字列>)` | ほかのリクエストが既にそのボックスを使っている（ボックスは 1 回だけ使えます）。そのリクエストには影響せず、何も読み取りません |
| `(false, nil, <errorCode>, <固定の文字列>)` | ほかの形式と同じく、ロードが失敗した |

結果とキャンセルのうち先に来たほうがボックスを閉じ、そちらだけが報告されます。キャンセルの後に届いた結果は破棄され、そうして破棄された `.file` のアイテムは削除されます。結果の後のキャンセルは何も変えません。`box.isClosed` はリクエストが終わったかどうかを示します。これが `true` になった時点で、完了ハンドラーがまだメインスレッドへ向かっている途中のことがあります。

`cancelLoad(_:)` は、渡されたボックスを何であれ閉じます。渡すのは Clipboard のロードのボックスだけにしてください（Dialog のリクエストが使っているボックスを渡すと、そのリクエストが終了します）。

<!-- id: load-text-then-cancel-at-once src: 9611e313 -->
### テキストをロードしてすぐにキャンセル

```swift
let manager = IosClipboardManager.shared
let box = RequestBox()
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    if isSuccess, case .text(let value)? = item {
        print(value.count)
    } else if errorCode == "CLIPBOARD_CANCELLED" {
        // キャンセル: 正常な結果です
    } else {
        print(errorCode ?? "nil", errorMessage ?? "nil")
    }
}
manager.cancelLoad(box)
// ここで box.isClosed は true です。完了ハンドラーは後でメインスレッドで 1 回だけ CLIPBOARD_CANCELLED を報告します。
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_LoadTextThenCancel.webp" alt="Example_IosClipboardManager_LoadTextThenCancel" width="400" />
</p>

`shared` を読めないスレッドからは、ボックスを保持しておき、静的な形式を呼びます。

```swift
IosClipboardManager.cancelLoad(box)
```

<!-- id: load-text-with-a-box-cancelled-before src: c76204eb -->
### キャンセル済みのボックスでテキストをロード

呼び出しの前にキャンセルしたボックスは閉じたままです。ロードは何も読み取らず、`CLIPBOARD_CANCELLED` を報告します。

```swift
let box = RequestBox()
manager.cancelLoad(box)
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    // isSuccess == false、errorCode == "CLIPBOARD_CANCELLED"
}
```

<p align="center">
    <img src="/images/ios/clipboard/Example_IosClipboardManager_LoadTextWithCancelledBox.webp" alt="Example_IosClipboardManager_LoadTextWithCancelledBox" width="400" />
</p>

<!-- id: c-abi src: 7670a3dc -->
## C ABI

- C から、そして C の関数を呼べる言語（C#、Dart、Rust など）から同じクリップボードを使うための API です。Swift のアプリは、代わりに `IosClipboardManager` を直接呼びます。C ABI は、既定のタイムアウトと上限を持つ `IosClipboardManager.shared` を呼び出します。
- どの関数も任意のスレッドから呼べ、メインスレッドを**待ちません**。ペーストボードはメインスレッドで使われるため、操作はすべて非同期（`_async`）です。関数は引数を確認し、リクエストをメインキューに入れて戻ります。`NTK_CLIPBOARD_ERROR_NONE` は受け付けたという意味で、その後コールバックが**メインスレッドで必ず 1 回だけ**呼ばれます。`ntk_clipboard_cancel_load`、`ntk_clipboard_add_change_listener`、`ntk_clipboard_listener_remove`、読み取り用の関数、`_free` の関数は、呼び出したスレッドで実行します。
- メインスレッドで呼んだ場合、コールバックは関数が戻った後に呼ばれます。ほかのスレッドで呼んだ場合は、関数が戻る前、つまりリクエスト ID などの出力が見える前に呼ばれることがあります。結果の対応付けには `user_data` を使ってください。
- それ以外の戻り値は拒否されたという意味です。コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出したスレッドで既に呼ばれています。`NULL` のコールバックは拒否されます。受け付けられた呼び出しでは、`release` はコールバックの後にメインスレッドで 1 回呼ばれます。`user_data` はそこで解放します。変更リスナーには 1 回きりのコールバックがありません。その `release` は `ntk_clipboard_listener_remove` の後にメインスレッドで 1 回呼ばれ、リスナーの登録中に呼ばれることはありません。そのため、`user_data` は remove が戻ったときではなく、そこで解放します。
- 入力（文字列、配列、構造体と、その中のポインター）は、呼び出しの間だけ有効であれば十分です。ライブラリは、必要なものを関数が戻る前にコピーします。
- コールバックが受け取るハンドル（`ntk_clipboard_read_result`、`ntk_clipboard_snapshot`、`ntk_clipboard_loaded_item`、`ntk_clipboard_change`、`ntk_string`、`ntk_bytes`）は受け取った側のもので、それぞれ対応する `_free` で解放します。エラーが `NTK_CLIPBOARD_ERROR_NONE` でない限り `NULL` です。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。`_free(NULL)` は何もしません。
- 文字列は NUL 終端の UTF-8 です。引数の不正な UTF-8 は `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。返ってくるテキストでは、不正なサロゲートと U+0000 は U+FFFD になります。真偽値は `int32_t` です。構造体は 0 で埋め、`struct_size` を設定してから、必要なフィールドを設定します。どのフィールドも 0 が既定値で、予約フィールドは 0 のままにしておく必要があります。
- すべてのコールバックの `system_code` と `ntk_last_system_code()` は、iOS では常に 0 です。
- コールバックはメインスレッドで実行されます。メインスレッドを長くブロックしないでください。また、コールバックから例外（C++、Objective-C、C#）を外に出さないでください。
- クリップボードはフォアグラウンドのシーンを必要とせず、関数もそれを確認しません。ほかのアプリが書き込んだ内容を読み取ると、Swift API と同じくペーストの確認ダイアログが表示されることがあります（[プライバシー: 確認ダイアログと通知](#privacy-prompts-and-notifications)を参照）。
- C ABI にないもの: ペーストコントロール、`cancelAllLoads`（リクエストごとに ID でキャンセルします）、独自のタイムアウトと上限です。`.changedDetectedOnForeground` のイベントにも対応する C の値はありませんが、失うものはありません。2.0.0 の Swift API はこれを配信しないためです（Swift のコードが `checkForegroundChange` を使うのと同じく、`ntk_clipboard_check_foreground_change_async` を使います）。

<!-- id: building src: 835fbfdc -->
### ビルド

両方の xcframework をアプリのターゲットに追加し、両方を "Embed & Sign" に設定します。`IosLibraryCApi.framework` は `IosLibrary.framework` に依存しており、この 2 つは同じバージョンの 1 組です。アプリ自身に Swift のコードは必要ありません。C だけのアプリは Xcode 26 のどのバージョンでもビルドできます。最小デプロイメントターゲットは iOS 18.0 です。関数は、App Extension からではなく、アプリのプロセス（UIKit アプリ）から呼びます。

`<IosLibraryCApi/NativeToolkitC/Clipboard.h>` をインクルードします。このヘッダーが `Common.h` をインクルードします。ヘッダーは C99 で ASCII だけで書かれており、インクルードするのは `<stddef.h>` と `<stdint.h>` だけです。バインディング生成ツール（ClangSharp、bindgen、ffigen）向けに、同じヘッダーが `dist/{{release}}/ios/include/NativeToolkitC/` にもあります。クリップボードに初期化の関数はありません。以降の例では `#include` の行を省略しています。

```c
/* ライブラリとヘッダーは同じバージョンである必要があります。 */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0 なら 0x020000 */
if (version != NTK_VERSION) {
    /* 埋め込んだフレームワークが、このヘッダーの記述するものではありません。 */
}

/* すべてのコールバックの system_code と同じく、iOS では常に 0 です。 */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h` は、Windows の C ABI が返すリストのハンドル `ntk_string_list` も宣言しています（`Common.h` はどの OS でも同じです）。2.0.0 の iOS にこれを返す関数はありません。OS 間で共有するコードは、同じ方法でこれを読み取ります。

```c
/* 文字列のリストを読み取って解放します（2.0.0 の iOS の関数はこれを返しません）。 */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* NULL なら 0 */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* NULL に対しては何もしません */
}
```

<!-- id: pasteboards src: 83986de3 -->
### ペーストボード

スコープの `NULL` は一般ペーストボードです。名前付きペーストボードとユニークペーストボードは `ntk_clipboard_scope` で指定し、その `name` は必須です。

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_string* name)
{
    /* メインスレッドで呼ばれます。error が NONE でない限り name は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope に設定する名前 */
        size_t length = ntk_string_size(name);      /* 終端文字を除いたバイト数 */
        /* 後で必要ならコピーしてください。ntk_string_free まで有効です。 */
        (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL に対しては何もしません */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 一般ペーストボードなら CANNOT_REMOVE_GENERAL です。存在しない名前はエラーなしで削除されます。 */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 1 回だけ呼ばれます。コールバックの後にメインスレッドで、または拒否された呼び出しが戻る前に
       呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

/* 名前付きペーストボードです。作成するか、存在すれば開きます。NULL や空の名前は INVALID_PARAMETER です。 */
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(
    NTK_CLIPBOARD_SCOPE_NAMED, "com.jonghyunkim.nativetoolkit.example.sample",
    &on_pasteboard_created, NULL, &release_request);

/* ユニークペーストボードです。名前はシステムが作り、コールバックが受け取ります。name は読み取りません。 */
error = ntk_clipboard_create_pasteboard_async(NTK_CLIPBOARD_SCOPE_UNIQUE, NULL,
                                              &on_pasteboard_created, NULL, &release_request);

/* 以降の呼び出しでは、スコープでペーストボードを指定します。 */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* または UNIQUE。名前はコールバックが渡したもの */
scope.name = "com.jonghyunkim.nativetoolkit.example.sample";

/* 削除にはスコープを渡します。NULL は渡せません。 */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);
```

<!-- id: copying src: 450561a0 -->
### コピーする

`ntk_clipboard_write_content` は 1 つの内容を保持します。`kind` によって読み取るフィールドが決まり、それ以外のフィールドは読み取りません。内容そのものの確認（URL のスキーム、色の範囲、ファイル、型識別子）はライブラリが行い、結果はコールバックで届きます。

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* メインスレッドで呼ばれます。INVALID_URI、INVALID_COLOR、FILE_NOT_FOUND、IMAGE_LOAD_FAILED、
       INVALID_IMAGE_DATA、INVALID_TYPE、EMPTY_CONTENT、CONTENT_TOO_LARGE、UNAVAILABLE はここに届きます。 */
}

static void reset_content(ntk_clipboard_write_content* content, ntk_clipboard_content_kind kind)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->kind = kind;
}

/* path: アプリのバンドルまたはコンテナ内のファイル。NULL や "" は INVALID_PARAMETER です。 */
static void copy_image_file(const char* path)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_FILE);
    content.path = path;
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* png, png_size: PNG 画像のバイト列。 */
static void copy_image_data(const uint8_t* png, size_t png_size)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_DATA);
    content.data = png;
    content.data_size = png_size;      /* 0 は EMPTY_CONTENT */
    content.ut_type = "public.png";
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* 一般ペーストボード（スコープは NULL）へのプレーンテキストです。空文字列も有効です。
   NULL のオプションは、このデバイスのみ・有効期限なし、です。release は NULL でも構いません。 */
ntk_clipboard_write_content content;
reset_content(&content, NTK_CLIPBOARD_CONTENT_PLAIN_TEXT);
content.text = "Hello from IosLibraryExample";
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* HTML とそのプレーンテキストを 1 つのアイテムにします。空の html は EMPTY_CONTENT、NULL の text は "" です。 */
reset_content(&content, NTK_CLIPBOARD_CONTENT_HTML);
content.text = "plain body";
content.html = "<b>html body</b>";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* URL です。http、https、file のいずれかで、それ以外は INVALID_URI です。 */
reset_content(&content, NTK_CLIPBOARD_CONTENT_URL);
content.url = "https://www.apple.com";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 色です。各成分は 0.0 から 1.0 です。alpha は必須で、0 で埋めた構造体は透明になります。 */
reset_content(&content, NTK_CLIPBOARD_CONTENT_COLOR);
content.red = 0.2;
content.green = 0.4;
content.blue = 0.8;
content.alpha = 1.0;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 独自の型のバイト列です。 */
const uint8_t custom[2] = {0xCA, 0xFE};
reset_content(&content, NTK_CLIPBOARD_CONTENT_CUSTOM_DATA);
content.data = custom;
content.data_size = sizeof(custom);
content.ut_type = "com.jonghyunkim.nativetoolkit.example.custom";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 複数のプレーンテキストのアイテムです。count が 0 なら EMPTY_ITEMS で、すぐに返ります。 */
const char* const texts[3] = {"first", "second", "third"};
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTIPLE_TEXT);
content.texts = texts;
content.text_count = 3;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 複数の表現を持つ 1 つのアイテムです。どの要素も struct_size は同じです。同じ ut_type が 2 回あると
   INVALID_PARAMETER です。 */
const char* body = "multi representation";
ntk_clipboard_representation representations[2];
memset(representations, 0, sizeof(representations));
representations[0].struct_size = (uint32_t)sizeof(representations[0]);
representations[0].ut_type = "public.plain-text";
representations[0].data = (const uint8_t*)body;
representations[0].data_size = strlen(body);
representations[1] = representations[0];
representations[1].ut_type = "public.utf8-plain-text";
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTI_REPRESENTATION);
content.representations = representations;
content.representation_count = 2;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
```

<!-- id: copy-options-appending-and-clearing src: d5ca945f -->
### コピーオプション、追記、クリア

`ntk_clipboard_copy_options` は `ClipboardCopyOptions` の C 版です。`NULL` または 0 で埋めた構造体が既定値で、このデバイスのみ・有効期限なし、です。フィールドは `not_local_only` なので、0 のままなら既定値が保たれます。

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* INVALID_EXPIRATION: 有効期限が未来ではありません。 */
}

/* now_unix_seconds: 現在時刻。たとえば time(NULL) から取得します。 */
static void copy_expiring(const ntk_clipboard_scope* scope, double now_unix_seconds)
{
    ntk_clipboard_write_content content;
    memset(&content, 0, sizeof(content));
    content.struct_size = (uint32_t)sizeof(content);
    content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
    content.text = "expiring body";

    ntk_clipboard_copy_options options;
    memset(&options, 0, sizeof(options));
    options.struct_size = (uint32_t)sizeof(options);
    options.has_expiration = 1;                                 /* expiration_unix_seconds を読み取ります */
    options.expiration_unix_seconds = now_unix_seconds + 30.0;  /* 有限でなければ INVALID_PARAMETER */
    (void)ntk_clipboard_copy_async(&content, &options, scope, &on_written, NULL, NULL);
}

ntk_clipboard_write_content content;
memset(&content, 0, sizeof(content));
content.struct_size = (uint32_t)sizeof(content);
content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
content.text = "LOCALONLY-BODY";

/* Handoff がアイテムをユーザーのほかのデバイスに運ぶことを許可します。 */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* 追記: 既存のアイテムの後ろに新しいアイテムを加えます。オプションは受け取らないため、機微データには copy を使います。 */
content.text = "appended item";
error = ntk_clipboard_append_async(&content, NULL, &on_written, NULL, NULL);

/* すべてのアイテムを削除します。ペーストボード自体は残ります。 */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

<!-- id: reading src: 122003ba -->
### 読み取る

**`ntk_clipboard_read_async` と `ntk_clipboard_read_data_async` は、どのスレッドから呼んでも、ほかのアプリが書き込んだ内容のペーストの許可を iOS がユーザーに求めている間、メインスレッドを止めます**（[読み取り](#read)を参照）。拒否されたペーストは失敗ではありません。読み取りは型もテキストも持たない 1 つのアイテムを返し、データの読み取りは `NULL` を返します。この待ちを避けるには [`ntk_clipboard_load_item_async`](#loading-and-cancelling) を使います。`ntk_clipboard_get_snapshot_async` はメタデータだけを読み取ります。

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result は NULL です */
    }
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 空。エラーではありません */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            (void)type;
        }
        size_t text_size = 0;
        /* アイテムがそれを持たない場合は、それぞれ NULL です。画像のバイト列は読み取らず、型だけを返します。 */
        const char* text = ntk_clipboard_read_result_item_text_at(result, item, &text_size);
        const char* url = ntk_clipboard_read_result_item_url_at(result, item, NULL);
        const char* image_type = ntk_clipboard_read_result_item_image_type_at(result, item, NULL);
        (void)text; (void)url; (void)image_type;
    }
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* その型を持つアイテムがない場合と、ユーザーがペーストを拒否した場合、data は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* ハンドルなら NULL にはなりません。0 バイトでも同じです */
        size_t size = ntk_bytes_size(data);
        (void)bytes; (void)size;
    }
    ntk_bytes_free(data);
}

static void NTK_CALL on_snapshot(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_snapshot* snapshot)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;
    }
    int32_t has_strings = ntk_clipboard_snapshot_has_strings(snapshot);
    int32_t has_urls = ntk_clipboard_snapshot_has_urls(snapshot);
    int32_t has_images = ntk_clipboard_snapshot_has_images(snapshot);
    int32_t has_colors = ntk_clipboard_snapshot_has_colors(snapshot);
    size_t number_of_items = ntk_clipboard_snapshot_number_of_items(snapshot);
    /* 最初のアイテムの型です。 */
    size_t type_count = ntk_clipboard_snapshot_type_count(snapshot);
    const char* first_type = ntk_clipboard_snapshot_type_at(snapshot, 0, NULL);   /* 範囲外なら NULL */
    /* 各アイテムの型です。 */
    size_t item_type_count = ntk_clipboard_snapshot_item_type_count(snapshot, 0);
    const char* item_type = ntk_clipboard_snapshot_item_type_at(snapshot, 0, 0, NULL);
    if (ntk_clipboard_snapshot_has_matching(snapshot)) {
        size_t count = ntk_clipboard_snapshot_matching_count(snapshot);
        size_t i;
        for (i = 0; i < count; ++i) {
            int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 範囲外なら -1 */
            (void)matching_item;
        }
    }
    (void)has_strings; (void)has_urls; (void)has_images; (void)has_colors; (void)number_of_items;
    (void)type_count; (void)first_type; (void)item_type_count; (void)item_type;
    ntk_clipboard_snapshot_free(snapshot);
}

/* メインスレッドが待ってもよい場所で呼びます。たとえば、ユーザーがペーストを求めた後です。 */
ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.png", NULL, &on_read_data, NULL, NULL);

/* メタデータだけです。型を指定しない場合、matching_types は NULL でもよく、has_matching は 0 です。 */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);
```

<!-- id: loading-and-cancelling src: 4dca9bbb -->
### ロードとキャンセル

`ntk_clipboard_load_item_async` はメインスレッドを止めません。15 秒のタイムアウトには、ユーザーがペーストの確認ダイアログに答えるまでの時間も含まれます（`NTK_CLIPBOARD_ERROR_TIMED_OUT`。その後の回答では何も届きません）。拒否されたペーストは `NTK_CLIPBOARD_ERROR_LOAD_FAILED` です。この関数が書き込むリクエスト ID を `ntk_clipboard_cancel_load` に渡すと、任意のスレッドからロードをキャンセルできます。ロードは `NTK_CLIPBOARD_ERROR_CANCELED` で終わります。ロードの開始前にキャンセルした場合は何も読み取りません。開始と同時にキャンセルした場合は、ペーストの確認ダイアログが表示されることがあります。

```c
static void NTK_CALL on_loaded(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_clipboard_loaded_item* item)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* キャンセル: 正常な結果です */
    }
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                     /* TIMED_OUT、LOAD_FAILED、NO_MATCHING_ITEM など。item は NULL です */
    }
    size_t size = 0;
    switch (ntk_clipboard_loaded_item_kind(item)) {
    case NTK_CLIPBOARD_ITEM_TEXT: {
        const char* text = ntk_clipboard_loaded_item_text(item, &size);
        (void)text;
        break;
    }
    case NTK_CLIPBOARD_ITEM_URL: {
        const char* url = ntk_clipboard_loaded_item_url(item, &size);
        (void)url;
        break;
    }
    case NTK_CLIPBOARD_ITEM_IMAGE: {
        const uint8_t* png = ntk_clipboard_loaded_item_image_data(item, &size);
        const char* type = ntk_clipboard_loaded_item_image_type(item, NULL);   /* 常に "public.png" */
        (void)png; (void)type;
        break;
    }
    case NTK_CLIPBOARD_ITEM_FILE: {
        /* ファイルとその親ディレクトリは呼び出し側のものです。使い終わったら両方を削除します。_free は削除しません。 */
        const char* path = ntk_clipboard_loaded_item_file_path(item, NULL);
        (void)path;
        break;
    }
    default:
        break;                      /* 後のバージョンの種類 */
    }
    ntk_clipboard_loaded_item_free(item);
}

uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_TEXT, NULL, NULL,
                                                          &on_loaded, NULL, NULL, &request_id);
/* どのスレッドからでも、いつでも呼べます。不明な request_id や終了した request_id には何もせず、NONE を返します。 */
error = ntk_clipboard_cancel_load(request_id);

/* 1 つの型のファイルです。ut_type は FILE では必須で、ほかの種類では読み取りません。
   out_request_id は NULL でも構いません。その場合、ロードはキャンセルできません。 */
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_FILE, "public.data", NULL,
                                      &on_loaded, NULL, NULL, NULL);
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_IMAGE, NULL, NULL, &on_loaded, NULL, NULL, NULL);
```

<!-- id: detecting src: f1ceaad7 -->
### 検出する

パターンは `NTK_CLIPBOARD_PATTERN_*` のビットの集合です。0 は `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`、不明なビットは `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、どちらもすぐに返ります。`ntk_clipboard_detect_values_async` は内容を読み取ります。5 秒のタイムアウトにはペーストの確認ダイアログに答えるまでの時間も含まれ、拒否されたペーストは `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` です。値は UTF-8 の JSON オブジェクトで届きます。この形式は ABI の一部です。要求したパターンや見つかったパターンにかかわらず、以下のキーは常にすべて存在します。後のバージョンでキーが増えることはあっても、これらが変わることはありません。見つからなかった値は、最後の列のとおり `null` または `[]` です。

| キー | 型 | 見つからない場合 |
|---|---|---|
| `detectedPatterns` | 文字列の配列。`ClipboardDetectionPattern` の `rawValue`（`"probableWebURL"`、`"emailAddress"` など）で、順序は保証されません | `[]` |
| `probableWebURL`、`probableWebSearch` | 文字列 | `null` |
| `number` | 数値。有限でない値は `null` | `null` |
| `links` | 文字列の配列 | `[]` |
| `emailAddresses`、`phoneNumbers` | オブジェクト `{"value": string, "label": string or null}` の配列 | `[]` |
| `postalAddresses` | オブジェクト `{"street", "city", "state", "postalCode", "country"}` の配列。それぞれ文字列または `null` | `[]` |
| `calendarEvents` | オブジェクトの配列。`"startDate"` と `"endDate"`（小数秒付き UTC の ISO 8601、たとえば `"2027-03-03T10:00:00.000Z"`、または `null`）、`"startTimeZone"` と `"endTimeZone"`（タイムゾーンの識別子または `null`）、`"isAllDay"`（`true` または `false`） | `[]` |
| `flightNumbers` | オブジェクト `{"airline": string, "flightNumber": string}` の配列 | `[]` |
| `moneyAmounts` | オブジェクト `{"amount": number, "currency": string}` の配列。`amount` は有限でない場合 `null` | `[]` |
| `shipmentTrackingNumbers` | オブジェクト `{"carrier": string, "trackingNumber": string}` の配列 | `[]` |

ほかの返されるテキストと同じく、文字列中の U+0000 は U+FFFD になります。

```c
static void NTK_CALL on_patterns(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL) != 0) {
        /* ペーストボードは Web の URL を持っている可能性が高いです。 */
    }
}

static void NTK_CALL on_values(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                               ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON ライブラリで解析します */
        (void)json;
    }
    ntk_string_free(values_json);
}

ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;
/* 内容を読み取りません。ペーストの確認ダイアログは表示されません。 */
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(all, NULL, &on_patterns, NULL, NULL);
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL);
```

<!-- id: change-events src: 7073ceb3 -->
### 変更イベント

リスナーの登録と監視は別のものです。リスナーを追加しただけでは監視は始まらず、削除しても監視は止まりません。監視はそれぞれ専用の関数で開始・停止します。一度に監視するペーストボードは 1 つだけで、開始すると直前の監視が置き換わります。`NTK_CLIPBOARD_ERROR_UNAVAILABLE` で失敗した場合も、直前の監視は既に停止しています。`ntk_clipboard_stop_observing_async` は、ほかのコンポーネント（または `IosClipboardManager.shared` を使う Swift のコード）が開始した監視であっても、プロセス内のすべての利用者に対して監視を止めます。後から登録したリスナーのために、イベントが保持されることはありません。

Swift API と同じく、iOS が通知するのは、このアプリがフォアグラウンドにある間に行った変更だけです。`ntk_clipboard_check_foreground_change_async` は、変更回数を前回の確認と比較します（フォアグラウンドかどうかは自身では確認しません）。ペーストボードに対する最初の確認は 0 を返し、解決できないペーストボードも 0 を返します。

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* メインスレッドで呼ばれます。change は受け取った側のものです。 */
    if (ntk_clipboard_change_kind(change) == NTK_CLIPBOARD_CHANGE_CHANGED) {
        size_t added = ntk_clipboard_change_types_added_count(change);
        size_t removed = ntk_clipboard_change_types_removed_count(change);
        size_t i;
        for (i = 0; i < added; ++i) {
            const char* type = ntk_clipboard_change_types_added_at(change, i, NULL);
            (void)type;
        }
        for (i = 0; i < removed; ++i) {
            const char* type = ntk_clipboard_change_types_removed_at(change, i, NULL);
            (void)type;
        }
    } else if (ntk_clipboard_change_kind(change) == NTK_CLIPBOARD_CHANGE_REMOVED) {
        /* 監視していた名前付きペーストボードが削除されました。 */
    }
    ntk_clipboard_scope_kind scope_kind = ntk_clipboard_change_scope_kind(change);
    const char* scope_name = ntk_clipboard_change_scope_name(change, NULL);   /* 一般ペーストボードなら NULL */
    (void)scope_kind; (void)scope_name;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 1 回だけ呼ばれます。リスナーを削除した後にメインスレッドで、または追加に失敗したときに
       呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

static void NTK_CALL on_observing(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 開始: スコープを解決できない場合は UNAVAILABLE です。停止: 常に NONE です。 */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 前回の確認以降にペーストボードが変わった場合、changed は 0 以外です。 */
}

void* state = NULL;   /* 独自の状態です。user_data として渡し返されます */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(&on_clipboard_changed, state,
                                                              &release_listener_state, &listener);
error = ntk_clipboard_start_observing_async(NULL, &on_observing, NULL, NULL);

/* アプリがフォアグラウンドに戻ったときに呼びます。 */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);

/* 後で。remove の後はハンドルが無効になります。NULL には何もしません。メインスレッドで削除した場合、
   リスナーにそれ以降のイベントは届きません。別のスレッドから削除した場合は、release が実行されるまでイベントが届くことがあります。 */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing_async(&on_observing, NULL, NULL);
```

<!-- id: error-values src: 0bf6905f -->
### エラー値

`ntk_clipboard_error` は、上の関数のうち、読み取り用の関数、`_free` の関数、`ntk_clipboard_listener_remove` を除くすべての戻り値であり、すべてのコールバックの `error` です。値はどちらからも来ることがあります。戻り値は呼び出しが受け付けられたかどうかを示し、コールバックは受け付けられた操作がどう終わったかを示します。値は増えることがあるため、`default` の分岐を書いてください。

| 値 | 名前 | 返る場所 | 条件 | Swift の `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 両方 | 受け付けた / 成功した | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 戻り値 | `NULL` のコールバックや必須の引数、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 以外の予約フィールド、範囲外の種類やパターンのビット、`NULL` または空のペーストボード名や画像のパス、表現の中で 2 回現れる同じ `ut_type`、有限でない有効期限、作成に渡した `GENERAL`、削除に渡した `NULL` のスコープ、`NULL` の `out_listener` | `CLIPBOARD_INVALID_REQUEST` は C からは発生しません |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | - | iOS では返りません | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 戻り値 | このバージョンが知らない構造体の部分に 0 以外の値がある | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | コールバック | 分類できない失敗 | `CLIPBOARD_UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | - | iOS では返りません | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | コールバック | 空の `html`、または 0 バイトの画像データ、カスタムデータ、表現 | `CLIPBOARD_EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 戻り値 | `text_count` または `representation_count` が 0 | `CLIPBOARD_EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | コールバック | 空の URL、または `http`、`https`、`file` 以外のスキーム | `CLIPBOARD_INVALID_URL` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | コールバック | 名前付き / ユニークペーストボードを解決できない | `CLIPBOARD_UNAVAILABLE` |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 戻り値 | `patterns` が 0 | `CLIPBOARD_EMPTY_PATTERNS` |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | コールバック | 有効でない UTI | `CLIPBOARD_INVALID_TYPE` |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | コールバック | ペーストボード名が空、またはそのほかの理由で使用できない | `CLIPBOARD_INVALID_NAME` |
| 15 | `NTK_CLIPBOARD_ERROR_INVALID_COLOR` | コールバック | 色の成分が 0.0 から 1.0 の範囲外、または有限でない | `CLIPBOARD_INVALID_COLOR` |
| 16 | `NTK_CLIPBOARD_ERROR_INVALID_IMAGE_DATA` | コールバック | デコードできない画像データ | `CLIPBOARD_INVALID_IMAGE_DATA` |
| 17 | `NTK_CLIPBOARD_ERROR_INVALID_EXPIRATION` | コールバック | 未来ではない有効期限 | `CLIPBOARD_INVALID_EXPIRATION` |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | コールバック | 64 MiB を超えた | `CLIPBOARD_CONTENT_TOO_LARGE` |
| 19 | `NTK_CLIPBOARD_ERROR_FILE_NOT_FOUND` | コールバック | 画像ファイルが存在しない | `CLIPBOARD_FILE_NOT_FOUND` |
| 20 | `NTK_CLIPBOARD_ERROR_IMAGE_LOAD_FAILED` | コールバック | 画像ファイルを画像として読み取れない | `CLIPBOARD_IMAGE_LOAD_FAILED` |
| 21 | `NTK_CLIPBOARD_ERROR_IMAGE_ENCODE_FAILED` | コールバック | ロードした画像を PNG に再エンコードできなかった | `CLIPBOARD_IMAGE_ENCODE_FAILED` |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | コールバック | 一般ペーストボードの削除を指定した | `CLIPBOARD_CANNOT_REMOVE_GENERAL` |
| 23 | `NTK_CLIPBOARD_ERROR_NO_MATCHING_ITEM` | コールバック | 要求した種類や型を持つアイテムがない（`FILE` で `ut_type` が空の場合も含みます） | `CLIPBOARD_NO_MATCHING_ITEM` |
| 24 | `NTK_CLIPBOARD_ERROR_LOAD_FAILED` | コールバック | ロードが失敗した。ユーザーがペーストを拒否した場合も含みます | `CLIPBOARD_LOAD_FAILED` |
| 25 | `NTK_CLIPBOARD_ERROR_UNEXPECTED_TYPE` | コールバック | アイテムを要求した種類へ変換できなかった | `CLIPBOARD_UNEXPECTED_TYPE` |
| 26 | `NTK_CLIPBOARD_ERROR_FILE_COPY_FAILED` | コールバック | ロードしたファイルを一時領域にコピーできなかった | `CLIPBOARD_FILE_COPY_FAILED` |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | コールバック | `ntk_clipboard_cancel_load` | `CLIPBOARD_CANCELLED`（C の名前は L が 1 つです） |
| 28 | `NTK_CLIPBOARD_ERROR_TIMED_OUT` | コールバック | 検出（5 秒）またはロード（15 秒）に時間がかかりすぎた。ペーストの確認ダイアログに答えるまでの時間も含みます | `CLIPBOARD_TIMED_OUT` |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | コールバック | 検出が失敗した。`ntk_clipboard_detect_values_async` でユーザーがペーストを拒否した場合も含みます | `CLIPBOARD_DETECTION_FAILED` |

10 と 11 は iOS では使われません（Android の `READ_NOT_ALLOWED` と `SECURITY` です）。同じ名前の値は、Android でも同じ番号です。

| Swift API | C ABI |
|---|---|
| `IosClipboardManager.shared` | なし（関数はグローバルで、`shared` を使います） |
| `PasteboardScope` | `ntk_clipboard_scope`（`NULL` は `.general`） |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async`（名前は `ntk_string` で届きます） / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async` |
| `ClipboardContent` | `ntk_clipboard_write_content`（`kind` とそのフィールド）と `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_copy_options`（`not_local_only`、`has_expiration`、`expiration_unix_seconds`） |
| `read` と `ClipboardReadResult` | `ntk_clipboard_read_async` と `ntk_clipboard_read_result_item_count` / `_item_type_count` / `_item_type_at` / `_item_text_at` / `_item_url_at` / `_item_image_type_at` / `_free` |
| `readData` | `ntk_clipboard_read_data_async` と `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot` と `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async` と `ntk_clipboard_snapshot_*`（`typeIdentifiers`: `_type_count` / `_type_at`、`allTypeIdentifiers`: `_item_type_count` / `_item_type_at`、`matchingItemIndexes`: `_has_matching` / `_matching_count` / `_matching_at`） |
| `loadItem(_:scope:requestBox:completion:)` / `cancelLoad(_:)` | `ntk_clipboard_load_item_async`（リクエスト ID） / `ntk_clipboard_cancel_load` |
| `ClipboardLoadedItem` | `ntk_clipboard_loaded_item_kind` / `_text` / `_url` / `_image_data` / `_image_type` / `_file_path` / `_free` |
| `cancelAllLoads` | なし（リクエストごとにキャンセルします） |
| `detectPatterns` | `ntk_clipboard_detect_patterns_async` と `NTK_CLIPBOARD_PATTERN_*` のビット |
| `detectValues` と `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async` と JSON オブジェクト |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing_async` / `_stop_observing_async` |
| `onEvent` と `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove` と `ntk_clipboard_change_kind` / `_scope_kind` / `_scope_name` / `_types_added_count` / `_types_added_at` / `_types_removed_count` / `_types_removed_at` / `_free` |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteControl`、`PasteControlFactory` | なし |
| `init(timeouts:limits:)` | なし（`shared` の既定値です） |
| `ClipboardError.errorCode` | `ntk_clipboard_error`（上の表） |
