---
title: "Clipboard 機能 (macOS)"
sidebar:
  label: "Clipboard 機能"
  order: 10
translation:
  intro: "c97a063b"
---

macOS 15.0 以降のシステムペーストボード（`NSPasteboard`）です。macOS ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift API | `MacClipboardManager` | `import MacLibrary` | `mac-native-toolkit-{{lib.macos}}.xcframework` |
| C ABI | `ntk_clipboard_*` | `<MacLibraryCApi/NativeToolkitC/Clipboard.h>` | `mac-native-toolkit-capi-{{lib.macos}}.xcframework`（`mac-native-toolkit-{{lib.macos}}.xcframework` と組み合わせて使います） |

- 最小デプロイメントターゲット: macOS 15.0
- Xcode: Swift API を使ってビルドするには 26.3 以降
- 対応範囲: コピーと追記、読み取りとスナップショット、名前付き・ユニークペーストボード、任意のスレッドから `RequestBox` でキャンセルできるパターン検出（macOS 15.4 以降）、複数の受け手を持てる変更監視、配置するだけで使えるペーストボタン（Swift API のみ）です。
- ほかの機能とアプリ全体で変わる点: [macOS ライブラリを 2.0.0 へ移行する](migrate-2-0.md)

<!-- id: changes-from-1x src: 8bb50559 -->
## 1.x からの変更点

モジュール名は `MacLibrary` のままで、1.x のクリップボードの操作は名前も引数も変わっていません。変わる点は次のとおりです。

| 1.x | 2.0.0 |
|---|---|
| バージョン 1.3.0 のライブラリの XCFramework | `mac-native-toolkit-{{lib.macos}}.xcframework`。Swift 6 の言語モードでビルドしています |
| `ClipboardCallbackResult`、`ClipboardVoidCallback`、`startObserving` の `onEvent`、`makePasteButton` の `onPaste` | 同じものが `@Sendable` になりました。Swift 6 の言語モードでは、`Sendable` でない値をキャプチャするクロージャはコンパイルできなくなります |
| `ClipboardLog` と `Log` | 削除しました。ライブラリは `os.Logger` でログを出します |
| 別の XCFramework だった Unity ブリッジ | 配布しません。C、C++、Objective-C、その他の言語は [C ABI](#c-abi) を使います |
| `startObserving(scope:interval:onEvent:)` が変更の唯一の受け手でした | 新しい `changes` ハブの 1 つの登録を管理します。`changes.add` でさらに登録できます（[複数の受け手（changes）](#several-receivers-changes) を参照） |
| 検出はキャンセルできませんでした | `detectPatterns`、`detectValues`、`detectMetadata` は `RequestBox` を受け取り、`cancelLoad(_:)` で任意のスレッドから 1 件をキャンセルできます（[検出のキャンセル（RequestBox）](#cancel-a-detection-requestbox) を参照） |

<!-- id: macclipboardmanager src: 94cdb3e3 -->
## MacClipboardManager

`MacClipboardManager` はクリップボードの入口です。通常の用途では `MacClipboardManager.shared` のインスタンスを使います。以下の例は、サンプルアプリと同じく `os.Logger` でログを出します。

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ClipboardSampleView")

let manager = MacClipboardManager.shared
```

<p align="center">
    <img src="/images/macos/clipboard/Example_MacClipboardManager_Overview.webp" alt="Example_MacClipboardManager_Overview" width="400" />
</p>

本節のスクリーンショットは `MacLibraryExample` のものです。同アプリの Clipboard 画面は、以下の節と同じ順序で操作をまとめています。

<!-- id: threading src: 6c76ef16 -->
### スレッド

| メンバー | スレッド |
|---|---|
| `shared` とすべての操作 | メインアクターです。SwiftUI と AppKit のコードは既にメインアクター上で動いています。ほかのコンテキストからは `await MainActor.run { ... }` を使います |
| `cancelLoad(_:)` | 任意のスレッドから呼べ、メインスレッドを待つことはありません。メインアクター上で一度 `shared` を読み、その参照を保持しておけば、ほかの場所から呼べます |
| コールバック形式の完了 | メインアクターで、ちょうど 1 回 |
| `startObserving` の `onEvent`、`changes` のハンドラー、ペーストボタンの `onPaste` | メインアクター |
| ペーストボタンのビューの解放 | メインスレッド。解放した後は `onPaste` は呼ばれません |

アプリがペーストしてよいかを macOS がユーザーに確認している間も、メインスレッドは動き続けます。ほかの完了は届き、確認を求めた操作はユーザーが答えた時点で完了します。

<!-- id: two-calling-styles src: aa1836df -->
### 2 つの呼び出し形式

ペーストボードに到達する操作には、すべて 2 つの形式があります。

- `async throws`（Swift の呼び出し側に推奨）: 型付きの値を返し、失敗すると `ClipboardError` を throw します。
- コールバック `onResult`: 同じ値または `ClipboardError` を持つ、型付きの `Result` を 1 つ報告します。早い段階の失敗でも、メインアクター上でちょうど 1 回だけ実行されます。実行されるのは呼び出しが戻る前です。ただし検出（`detectPatterns`、`detectValues`、`detectMetadata`）のコールバック形式は `RequestBox` を受け取り、後から報告します。呼び出しの中で報告することはありません。

`(isSuccess, value?, errorCode, errorMessage?)` を報告する 1.x のコールバック形式（`completion`）は、2.1.0 で非推奨になりました。引き続き動作しますが、今後のメジャーバージョンで削除されます。

```swift
// async throws（Swift の呼び出し側に推奨）
Task {
    do {
        let ownership = try await MacClipboardManager.shared.copy(content, scope: scope)
        logger.info("changeCount=\(ownership.changeCount)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}

// コールバック（同等）
MacClipboardManager.shared.copy(content, scope: scope) { result in
    switch result {
    case .success(let ownership):
        logger.info("changeCount=\(ownership.changeCount)")
    case .failure(let error):
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

`accessBehavior`、`startObserving`、`stopObserving`、`checkForegroundChange`、`makePasteButton`、`cancelLoad`、`changes` ハブはすぐに完了するため、同期の形式 1 つだけを持ちます。

以下の例は、サンプルアプリと同じく `async throws` 形式を使います。SwiftUI の `Button` のアクションは同期のため、各呼び出しを `Task { ... }` で包んでいます。`scope` は、サンプル画面で選択しているペーストボードです（[スコープ](#scope) を参照）。

<!-- id: content-is-a-dictionary-of-type-identifiers-and-bytes src: cafd25fa -->
### コンテンツは型識別子とバイト列の辞書です

`ClipboardContent` はアイテムの順序付きリストを持ち、各アイテムは uniform type identifier からバイト列への辞書を持ちます。`.plainText` のような便宜的なケースはありません。書いたものがそのままペーストボードに載ります。

```swift
let content = ClipboardContent(items: [
    ClipboardItemData(representations: [
        "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
    ])
])
```

型識別子は、システムが宣言しているかどうかではなく、形式で確認します。`com.mycompany.myformat` も書き込み、読み取れます。ペーストボタンは例外です（[ペーストコントロール](#paste-control) を参照）。

<!-- id: defaults src: 40528873 -->
### 既定値

| 設定 | 既定値 |
|---|---|
| `scope` | `.general`。システムのペーストボードです |
| `copy` の `options` | `ClipboardCopyOptions.default`。`localOnly: true` です |
| 監視の `interval` | `MacClipboardManager.defaultObservationInterval`（0.5 秒）。0 より大きく 60 以下である必要があります |
| ペーストボタンの `timeout` | 15 秒 |
| サイズの上限（`ClipboardLimits.default`） | 10 MiB を超える表現はログに記録します。100 MiB を超える表現、または合計 200 MiB を超える内容は 1506 で失敗します。ほかの上限は `MacClipboardManager(limits:)` に渡します |

サイズの上限は暫定の値です。実機では計測していません。

<!-- id: privacy-what-macos-may-ask src: 68b84751 -->
### プライバシー: macOS が確認すること

macOS 15.4 以降では、ほかのアプリが一般ペーストボードに置いた内容を読み取ると、macOS がペーストを許可するかどうかをユーザーに確認することがあります。各操作の動作は次のとおりです。

| 操作 | 内容を読み取るか | ユーザーに確認することがあるか | ユーザーが拒否した場合 | キャンセル |
|---|---|---|---|---|
| `detectPatterns` | いいえ | いいえ | - | できます（`RequestBox`） |
| `detectMetadata` | いいえ | いいえ | -（確認なしで 1514 で失敗することがあります。[メタデータの検出](#detect-metadata) を参照） | できます（`RequestBox`） |
| `detectValues` | はい | はい | `detectionDenied`（1514）を throw します | できます（`RequestBox`） |
| `read`、`readData` | はい | はい | エラーにはなりません。ペーストボードは空として読み取られます | できません |
| `snapshot` | いいえ。提示されている型を列挙するだけで、データは取得しません | 未計測（それでも macOS がアクセスをユーザーに知らせることがあります） | 未計測 | できません |
| `accessBehavior` | いいえ | いいえ | - | - |
| `copy`、`append`、`clear` | - | いいえ | - | - |

- 内容を読み取らないことは、ユーザーに知らされないことの約束ではありません。macOS はどの読み取りもユーザーに知らせることがあります。
- 拒否された `read` や `readData` は、空のペーストボードと区別できません。
- 名前付きペーストボードとユニークペーストボードで確認が表示されるかどうかは計測していません。

<!-- id: setup src: 96339f4c -->
## セットアップ

1. `mac-native-toolkit-{{lib.macos}}.xcframework` をアプリのターゲットに **Embed & Sign** で追加します（手順は [対応プラットフォーム: macOS](index.md#supported-platform-macos-arm64-x86-64) にあります）。
2. クリップボードを使用するファイルでライブラリをインポートします。

```swift
import MacLibrary
```

初期化もエンタイトルメントも必要ありません。

<!-- id: scope src: 5dddfa3f -->
## スコープ

スコープは `.general`、`.named(String)`、`.unique(String)` のいずれかです。一般ペーストボードは常に存在します。名前付き・ユニークペーストボードは作成が必要で、**アプリを終了しても解放されません**。ペーストボードサーバーの中に残ります。`removePasteboard(_:)` で解放してください。また、機密データを名前付きペーストボードに置かないでください。

<!-- id: create-named-pasteboard src: 457c94f2 -->
### 名前付きペーストボードの作成

`createPasteboard` はペーストボードを作成しますが、**同じ名前が既にある場合はそれを取得します**。そのため同じ名前で 2 回呼んでも、内容を保ったまま同じペーストボードが返ります。

```swift
Task {
    let scope = try await MacClipboardManager.shared.createPasteboard(.named("nt-sample"))
}
```

<!-- id: create-unique-pasteboard src: cc63a820 -->
### ユニークペーストボードの作成

ユニークペーストボードには毎回新しいシステム名が割り当てられます。`createPasteboard` が返すスコープは、削除するまでそのペーストボードを指します。別のものを作成しても、最初のものは変わりません。サンプルアプリは一度に 1 つのスコープだけを保持するため、別のものを作成する前に前のペーストボードを削除します。不要になったペーストボードは削除してください。

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(previous)
    let scope = try await MacClipboardManager.shared.createPasteboard(.unique)
}
```

<!-- id: remove-current-pasteboard src: 6a2be9bb -->
### 現在のペーストボードの削除

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(scope)
}
```

<!-- id: remove-general-error-1508 src: e4c6fec0 -->
### 一般ペーストボードの削除（エラー 1508）

一般ペーストボードとそのほかの標準ペーストボードは解放できません。

```swift
Task {
    do {
        try await MacClipboardManager.shared.removePasteboard(.general)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1508
    }
}
```

<!-- id: create-empty-named-pasteboard-error-1505 src: f97cbe51 -->
### 空の名前でのペーストボード作成（エラー 1505）

空の名前は拒否されます。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.createPasteboard(.named(""))
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1505
    }
}
```

<!-- id: copy src: 5ef9595c -->
## コピー

`copy` はペーストボードの所有権を取得して内容を置き換え、後で `append` が必要とする `PasteboardOwnership`（スコープと、書き込み後の変更回数）を返します。

<!-- id: copy-text src: 022303cc -->
### テキストのコピー

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        scope: scope
    )
    logger.info("changeCount=\(ownership.changeCount)")
}
```

<!-- id: copy-url src: 465daebb -->
### URL のコピー

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.url": Data("https://www.apple.com".utf8)
            ])
        ]),
        scope: scope
    )
}
```

<!-- id: copy-image src: b136d78f -->
### 画像のコピー

`pngData` は PNG 画像のバイト列を持ちます。サンプルアプリは 8 x 8 の色見本を描画します。

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.png": pngData])
        ]),
        scope: scope
    )
}
```

<!-- id: copy-multiple-items src: e6ad5fe3 -->
### 複数アイテムのコピー

すべてのアイテムがペーストボードに載ります。**そのうちどれを使うかは、受け取る側のアプリが決めます。** 例えば TextEdit はすべてを貼り付けます。

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)]),
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)]),
        ]),
        scope: scope
    )
}
```

<!-- id: copy-multiple-representations src: cbf1f7b5 -->
### 複数表現のコピー

1 つのアイテムが同じ内容を 2 つの形式で持ちます。片方の形式を読めないアプリでも、もう片方を見つけられます。

```swift
Task {
    let text = "Copied from MacLibraryExample."
    let rtf = "{\\rtf1\\ansi \(text)}"
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data(text.utf8),
                "public.rtf": Data(rtf.utf8),
            ])
        ]),
        scope: scope
    )
}
```

<!-- id: copy-partial-paste-content src: c69df7fe -->
### 一部だけ貼り付けられる内容のコピー

2 つのアイテムのうち 1 つは、サンプルのペーストボタンが受け入れない型です。[ペーストコントロール](#paste-control) のためにペーストボードを準備します。ボタンが受け取るのは 1 つのアイテムで、部分的な失敗にはなりません。

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)]),
            ClipboardItemData(representations: ["com.example.unaccepted": Data("opaque".utf8)]),
        ]),
        scope: scope
    )
}
```

<!-- id: copy-empty-error-1501 src: 7154e17d -->
### 空のコピー（エラー 1501）

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(ClipboardContent(items: []), scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1501
    }
}
```

<!-- id: copy-empty-representations-error-1502 src: f3f37b36 -->
### 表現が空のアイテムのコピー（エラー 1502）

表現を持たないアイテムは拒否されます。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(
            ClipboardContent(items: [ClipboardItemData(representations: [:])]),
            scope: scope
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1502
    }
}
```

<!-- id: copy-options src: 8a24b1f9 -->
## コピーオプション

`ClipboardCopyOptions(localOnly:)` は、内容を Universal Clipboard でほかのデバイスへ提供するかどうかを決めます。

<!-- id: localonly-defaults-to-true src: 11a992d9 -->
### localOnly の既定値は true です

**明示的に指定しない限り、コピーした内容はほかのデバイスへ提供されません。** `ClipboardCopyOptions.default` は `localOnly: true` で、オプションを渡さない `copy` はこれを使います。内容をほかのデバイスへ渡したい場合は、`localOnly: false` を渡してください。サンプルアプリでは、トグルでこの値を設定します。

```swift
Task {
    let options = ClipboardCopyOptions(localOnly: false)   // 他のデバイスへ提供する
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        options: options,
        scope: scope
    )
    logger.info("localOnly=\(options.localOnly), changeCount=\(ownership.changeCount)")
}
```

2026-09-03 に macOS 26.3 と iOS 18.7.2 の間で Handoff 経由で計測しました。`localOnly: false` では約 1 秒で相手のデバイスに到達し、`localOnly: true` では到達せず、相手のデバイスは自身のクリップボードを保持し続けました。これは 1 組のデバイスでの計測であるため、すべてのデバイスと OS での保証ではなく、その組み合わせでの根拠として扱ってください。

<!-- id: append src: 96bf785a -->
## 追記

`append` は **ownership が指すペーストボード**にアイテムを追加します。`append` 自体はスコープを受け取りません。ownership がスコープを運びます。

<!-- id: copy-then-append src: e5ab88a0 -->
### コピーしてから追記する

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)])
        ]),
        scope: scope
    )
    let appended = try await MacClipboardManager.shared.append(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("appended".utf8)])
        ]),
        ownership: ownership
    )
    logger.info("changeCount=\(appended.changeCount)")
}
```

`append` も ownership を返します。サンプルアプリの AppendWithLastOwnership ボタンと同じく、それを次の `append` に渡してください。

<!-- id: append-keeps-the-privacy-of-what-it-appends-to src: 27bfdc18 -->
### append は追記先のプライバシー設定を引き継ぎます

`append` はオプションを受け取りません。`localOnly: true` でコピーした内容に追記しても、ペーストボードが再公開されることはありません。元の内容も追記したアイテムも、ほかのデバイスには届きません。上記と同じデバイスの組み合わせで 2026-09-03 に計測しました。

<!-- id: append-with-lost-ownership-error-1511 src: 4fbb5947 -->
### 所有権を失った状態での追記（エラー 1511）

自分のアプリやほかのアプリケーションを含め、何かがペーストボードに書き込んだ時点で所有権は失われます。`append` は先に変更回数を照合し、書き込まずに throw します。サンプルアプリは 2 回コピーし、最初の ownership で追記します。

```swift
Task {
    let stale = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)])]),
        scope: scope
    )
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)])]),
        scope: scope
    )
    do {
        _ = try await MacClipboardManager.shared.append(
            ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("late".utf8)])]),
            ownership: stale
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1511
    }
}
```

自分のアプリが所有権を奪った場合も、ほかのアプリケーションが奪った場合も、エラーは同じです。ライブラリは「所有権がもう成立しない」ことを報告するのであって、誰が奪ったかは報告しません。ほかのアプリが書き込んだ後に `append` が黙って成功することはありません。

<!-- id: read-inspect src: cbaa9c6c -->
## 読み取り / 検査

<!-- id: read src: 9ac9fa51 -->
### Read

`read` は、すべてのアイテムをその全表現とともに返し、変更回数も返します。

```swift
Task {
    let result = try await MacClipboardManager.shared.read(scope: scope)
    for (index, item) in result.items.enumerated() {
        logger.info("item \(index): \(item.totalBytes) bytes, \(item.representations.count) types")
    }
}
```

返ってくる内容について、コードを書く前に知っておくべきことが 2 つあります。

**アイテムは、書いた側が指定した数より多くの表現を持ちます。** AppKit が変換できる型を追加するためです。TextEdit からリッチテキストをコピーすると、`public.rtf`、`public.utf8-plain-text`、`public.utf16-external-plain-text` が同時に載ります。必要な型を照合してください。型の集合を完全一致で比較しないでください。

**`totalBytes` はそのアイテムの全表現の合計であり、コピーした対象の大きさではありません。** Finder でテキストファイルを 1 つコピーすると約 850 KB になりました。ペーストボードがファイルのアイコンを `com.apple.icns` として一緒に運ぶためです。

<!-- id: read-data-for-one-type src: 243992ba -->
### 特定の型の読み取り

`readData` は、その型を持つ最初のアイテムから 1 つの型のバイト列を返し、ペーストボードにその型が無い場合は `nil` を返します。**型が無いことは通常の結果であり、エラーではありません。**

```swift
Task {
    let data = try await MacClipboardManager.shared.readData(
        utType: "public.utf8-plain-text",
        scope: scope
    )
    logger.info("bytes=\(data?.count ?? -1)")   // -1: プレーンテキストがない
}
```

Finder でコピーしたファイルは `public.utf8-plain-text` を持っており、そのバイト列は一般にファイルの完全パスです。読み取った内容は、ユーザーが渡すつもりでなかった情報を含みうるものとして扱ってください。サンプルアプリはサイズだけを表示します。

<!-- id: snapshot src: 374b042d -->
### Snapshot

`snapshot` は、各アイテムの型と変更回数を報告します。

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(scope: scope)
    logger.info("items=\(snapshot.itemTypes.count), changeCount=\(snapshot.changeCount)")
}
```

<!-- id: snapshot-with-a-type-filter src: a1361bf0 -->
### 型フィルタ付きの Snapshot

`matchingItemIndexes` は、指定した型のいずれかを持つアイテムを列挙します。

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(
        matchingTypes: ["public.utf8-plain-text"],
        scope: scope
    )
    logger.info("matching=\(snapshot.matchingItemIndexes.count) of \(snapshot.itemTypes.count)")
}
```

<!-- id: snapshot-with-an-empty-filter-error-1512 src: ffedfe08 -->
### 空フィルタでの Snapshot（エラー 1512）

空のフィルタは何にも一致しません。それは呼び出し側から見ると「ペーストボードが空」と区別がつかないため、代わりに拒否されます。絞り込まない場合は `nil`（既定値）を渡してください。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.snapshot(matchingTypes: [], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1512
    }
}
```

<!-- id: access-behavior src: 42c4ed22 -->
### Access Behavior

同期メソッドです。このアプリによる一般ペーストボードの読み取りに対するユーザーの設定を報告します。値は `.default`、`.ask`、`.alwaysAllow`、`.alwaysDeny` のいずれかで、macOS 15.4 未満では `.unavailable` です。

```swift
let behavior = try MacClipboardManager.shared.accessBehavior(scope: scope)
logger.info("behavior=\(behavior.rawValue, privacy: .public)")
```

テストした macOS 15 と macOS 26 のマシンでは値が異なっていたため、読み取りで確認が表示されるかどうかを、この値だけで判断しないでください。

<!-- id: detect src: 1832803c -->
## 検出

検出には **macOS 15.4 以降**が必要です。それ未満では、何も読み取らずに `detectionUnavailable`（1513）を throw します。パターンは `ClipboardDetectionPattern` の値で、`.probableWebURL`、`.probableWebSearch`、`.number`、`.links`、`.phoneNumbers`、`.emailAddresses`、`.postalAddresses`、`.calendarEvents`、`.shipmentTrackingNumbers`、`.flightNumbers`、`.moneyAmounts` があります。

サンプルアプリは、各検出の対象を固定するため、最初に `See https://www.apple.com or write to support@example.com.` を選択中のペーストボードにコピーします。

<!-- id: detect-patterns src: a1bcbdc0 -->
### パターンの検出

内容を読まずに、内容がどのパターンを持つかを報告します。サンプルアプリは `RequestBox` を渡しているため、画面を離れると、まだ待っている検出はキャンセルされます。それ以外の場合、結果は同じです。

```swift
let box = RequestBox()
Task {
    let found = try await MacClipboardManager.shared.detectPatterns(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope,
        requestBox: box
    )
    logger.info("found=\(found.map(\.rawValue).sorted().joined(separator: ", "), privacy: .public)")
}
```

<!-- id: detect-values src: a53bf628 -->
### 値の検出

一致した値（`ClipboardDetectedValues`）を返します。**この操作は内容を読み取り、macOS が先にユーザーに確認することがあります。** そのため、ユーザーの操作を起点に呼び出してください。拒否された場合は `detectionDenied`（1514）を throw します。

```swift
Task {
    let values = try await MacClipboardManager.shared.detectValues(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope
    )
    // 件数だけを記録します。値はユーザーの内容です。
    logger.info("links=\(values.links.count), emails=\(values.emailAddresses.count)")
}
```

<!-- id: detect-metadata src: 3782cb13 -->
### メタデータの検出

内容を読まずに macOS が提供するメタデータ（`ClipboardDetectedMetadata`: `metadataTypes` と `contentTypeIdentifier`）を報告します。**記述できない内容（プレーンテキストを含みます）に対しては、ユーザーに確認することなく失敗します。** サンプルアプリは先にプレーンテキストをコピーし、この失敗を想定しています。

```swift
Task {
    do {
        let metadata = try await MacClipboardManager.shared.detectMetadata(scope: scope)
        logger.info("types=\(metadata.metadataTypes.count)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // プレーンテキスト: 1514 または 1515
    }
}
```

macOS 15 と 26 でのライブラリの計測では、プレーンテキストに対して `detectionDenied`（1514）になりました。一方、サンプルアプリは `detectionFailed`（1515）を想定しています。どちらも「メタデータなし」として扱ってください。「報告するものがない」と「報告できなかった」は区別できません。

<!-- id: detect-with-no-patterns-error-1503 src: 477f5849 -->
### パターンを指定しない検出（エラー 1503）

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.detectPatterns([], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1503
    }
}
```

<!-- id: cancel-a-detection-requestbox src: 0d521c0b -->
### 検出のキャンセル（RequestBox）

各検出には、どちらの呼び出し形式にも `requestBox:` を受け取る形式があります。`cancelLoad(_:)` はボックスの検出を終わらせます。その完了は、検出がまだ始まっていない場合も含めて、すぐに `cancelled`（1524）で届き、システムの回答は届いた時点で破棄されます。検出が既に完了している場合は何も起きません。サンプルアプリは、画面が閉じられるときにキャンセルします。

```swift
// メインアクター上で: MacClipboardManager.shared は @MainActor なので、マネージャーはそこで取得します。
let manager = MacClipboardManager.shared

// 画面が閉じられるとき。cancelLoad(_:) は nonisolated なので、どのスレッドからでも呼べます。
// pendingDetection: まだ待っている可能性がある検出のボックス。
if let box = pendingDetection {
    manager.cancelLoad(box)
}
```

- ボックスは 1 つのリクエストに属します。既に使ったボックスを渡すと `invalidConfiguration`（1523）で失敗します。
- `detectValues` のペーストの確認に対するユーザーの回答を待つのをやめるには、キャンセルします。`read`、`readData`、`snapshot` はキャンセルできません。
- `RequestBox` は `Sendable` です。任意のスレッドで読み取れる `isClosed` は、リクエストが終了した時点、またはキャンセルされた時点で `true` になります。その時点で、完了がまだメインスレッドへ向かっている途中のことがあります。

<!-- id: observe src: 91b715cf -->
## 監視

<!-- id: start-observing src: 5e689ff7 -->
### 監視の開始

同期メソッドです。`onEvent` は、ペーストボードが変化するたびに、スコープと新しい変更回数とともにメインアクター上で実行されます。もう一度呼ぶと、失敗せずに前の監視を置き換えます。

```swift
try MacClipboardManager.shared.startObserving(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}
```

アプリが非アクティブの間、監視は停止し、復帰時に追いつきます。**バックグラウンドの間に 3 回変化があっても、届くイベントは 1 回です。** ペーストボードは過去に保持していた内容の履歴を持たないためです。停止するのは、アプリが非アクティブになったときです。すでに非アクティブな状態で始めた監視は、アプリが一度アクティブになり、もう一度非アクティブになるまで動き続けます。解決できないスコープを渡すと throw し、動作中の監視はそのまま残ります。

<!-- id: invalid-interval-error-1523 src: 9d37b129 -->
### 不正な間隔（エラー 1523）

間隔は 0 より大きく、60 秒以下である必要があります。

```swift
do {
    try MacClipboardManager.shared.startObserving(scope: scope, interval: 0) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1523
}
```

<!-- id: stop-observing src: 3d880d89 -->
### 監視の停止

冪等で、throw しません。画面が閉じられるときに呼び出してください。マネージャーは共有されているため、呼ばないとポーリングが続きます。

```swift
MacClipboardManager.shared.stopObserving()
```

<!-- id: several-receivers-changes src: 8294fbad -->
### 複数の受け手（changes）

`startObserving` は `MacClipboardManager.shared.changes` の 1 つの登録を管理します。`changes` は必要なだけ登録を受け付けるハブで、登録ごとに独自のスコープと間隔を持ちます。スコープは、そのスコープの登録の中で最も短い間隔でポーリングされます。`stopObserving` が削除するのは `startObserving` の登録だけです。ほかの登録は引き続き受け取り、両方を使うコンポーネントには 1 つの変化が 2 回届きます。

```swift
let observation = try MacClipboardManager.shared.changes.add(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}

// 後で
MacClipboardManager.shared.changes.remove(observation)
```

`add` は `startObserving` と同じく throw します（間隔は 1523）。既に削除した監視を削除しても何も起きません。

<!-- id: check-foreground-change src: 0282cc9d -->
### 前面復帰時の変更確認

同期メソッドです。このアプリが最後に見た時点からペーストボードが変化したかを報告し、そのスコープでの初回呼び出しでは `true` を返します。

```swift
let changed = try MacClipboardManager.shared.checkForegroundChange(scope: scope)
logger.info("changed=\(changed)")
```

**監視と併用せず、監視の代わりに使用してください。** 両者は同じ目印を動かすため、監視が動作している間は、この呼び出しはほぼ常に `false` を返します。ポーリングが既に変化を検出し、報告済みだからです。比較するのは変更回数だけで、アプリがフォアグラウンドにあるかどうかは見ません。

<!-- id: paste-control src: 1f1164a2 -->
## ペーストコントロール

`makePasteButton` は、システムのペーストボタンを `NSView` として返します。同期メソッドです。ビューの生成は即座に完了するファクトリ操作であり、押下時に始まるロードは、押下ごとに 1 回、アイテムと失敗をまとめて `onPaste` で報告します。前の押下のロード中に新しく押すと、新しい押下が前のものに取って代わります。前の押下の結果は破棄され、新しい押下だけが報告します。

```swift
let button = try MacClipboardManager.shared.makePasteButton(
    acceptedTypes: ["public.utf8-plain-text", "public.png"],
    timeout: 5
) { result in
    logger.info("items=\(result.items.count), failures=\(result.failures.count), partial=\(result.isPartial)")
}
```

SwiftUI では `NSViewRepresentable` でホストし、**生成は 1 回だけ**にしてください。呼び出すたびにローダーが登録されます。

```swift
struct PasteButtonHost: NSViewRepresentable {
    let view: NSView

    func makeNSView(context: Context) -> NSView { view }
    func updateNSView(_ nsView: NSView, context: Context) {}
}
```

<p align="center">
    <img src="/images/macos/clipboard/Example_MacClipboardManager_PasteControl.webp" alt="Example_MacClipboardManager_PasteControl" width="400" />
</p>

システムのコントロールの挙動から、次のことが導かれます。

- **`acceptedTypes` は優先順です。** アイテムが提供できる最初の型がロードされるため、同じペーストボードからは常に同じ表現が得られます。
- **このボタンは一般スコープ専用です。** ほかの呼び出しがどのスコープを使っていても、システムのペーストボードから貼り付けます。
- **システムは `acceptedTypes` に一致するものだけをローダーに渡します。** 受け入れていない型のアイテムは届きません。[一部だけ貼り付けられる内容のコピー](#copy-partial-paste-content) の内容を貼り付けても、結果はアイテム 1 件であり、部分的な失敗にはなりません。
- **ボタンはペーストボードの変化に追従しません。** 受け入れる型がペーストボードになくても無効化されません。ただし、一般ペーストボードが空のときに作ったボタンは無効で、その後に何かをコピーしても無効のままです（macOS 15.8.3 で確認）。ペーストボードに何かあるときにビューを作ってください。
- **`timeout` はロード全体にかかります。** 期限を過ぎてもロード中のアイテムは `pasteLoadTimedOut`（1522）の失敗になり、ロードできないアイテムは `pasteLoadFailed`（1521）になります。
- **ビューはメインスレッドで解放してください。** 解放した後は `onPaste` は呼ばれず、進行中のロードはキャンセルされます。メインスレッドで結果を配信している最中に、最後の参照が別のスレッドで解放された場合は、その 1 件の結果が届くことがあります。

<!-- id: invalid-type-identifier-error-1504 src: a91a6d49 -->
### 不正な型識別子（エラー 1504）

形式が正しくない型識別子や、システムが宣言していない型識別子は、押下時ではなくボタンの生成時に拒否されます。`copy` と異なり、ボタンには宣言済みの型が必要です。`com.mycompany.myformat` はここでは拒否されます。

```swift
do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["not a uti"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}

do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["com.mycompany.myformat"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}
```

<!-- id: clear src: e2ed3937 -->
## クリア

`clear` はペーストボードを空にし、**ペーストボードの新しい変更回数**を返します。これは `clearContents()` が返す値であり、削除したアイテムの数ではありません。

```swift
Task {
    let changeCount = try await MacClipboardManager.shared.clear(scope: scope)
    logger.info("changeCount=\(changeCount)")
}
```

<!-- id: error-handling src: b318c00c -->
## エラー処理

失敗しうる操作は、どれも `ClipboardError` を throw します。このエラーは `errorCode` と `errorMessage` を持ち、`LocalizedError` です。メッセージではなく、ケースかコードで分岐してください。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(content, scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

| コード | ケース | 発生条件 |
|---|---|---|
| 1501 | `emptyContent` | アイテムが 0 件の `copy` / `append` |
| 1502 | `emptyRepresentations(itemIndex:)` | 表現を持たないアイテム |
| 1503 | `emptyDetectionPatterns` | パターン集合が空の検出 |
| 1504 | `invalidTypeIdentifier` | 形式が正しくない型識別子。ペーストボタンでは、システムが宣言していない型識別子も含みます |
| 1505 | `invalidPasteboardName` | 空、または使用できないペーストボード名 |
| 1506 | `contentTooLarge(bytes:limit:)` | 内容がサイズの上限を超えた |
| 1507 | `pasteboardUnavailable(name:)` | 名前付き / ユニークペーストボードを解決できない |
| 1508 | `cannotReleaseStandardPasteboard(name:)` | 一般ペーストボードやそのほかの標準ペーストボードへの `removePasteboard` |
| 1509 | `writeRejected` | ペーストボードが書き込みを拒否した |
| 1510 | `appendRejected` | 所有権は成立しているが、ペーストボードが追記を拒否した |
| 1511 | `ownershipLost(expected:actual:)` | コピー以降にほかの何かがペーストボードに書き込んだ |
| 1512 | `emptyTypeFilter` | フィルタが空の `snapshot` |
| 1513 | `detectionUnavailable(minimumOS:)` | macOS 15.4 未満での検出 |
| 1514 | `detectionDenied` | 検出中にシステムがアプリの読み取りを許可しなかった（後述） |
| 1515 | `detectionFailed` | それ以外の理由で検出が失敗した |
| 1521 | `pasteLoadFailed` | ペーストボタンの押下後にアイテムをロードできなかった |
| 1522 | `pasteLoadTimedOut(seconds:)` | 貼り付けのロードが `timeout` を超えた |
| 1523 | `invalidConfiguration` | 0〜60 秒の範囲外の監視間隔、不正な `ClipboardLimits`、または 2 回使われた `RequestBox` |
| 1524 | `cancelled` | `cancelLoad(_:)` でキャンセルされた検出 |
| 1599 | `unknown` | それ以外 |

<!-- id: about-1514-and-1515 src: 9512adec -->
### 1514 と 1515 について

1514 は、`detectValues` の確認をユーザーが拒否したときに届きます。また、`detectMetadata` が内容を記述できないとき（プレーンテキストなど）にも、確認なしで届きます。**1514 だけで分岐しないでください。** 1514 と 1515 を同じように、「内容を検出できなかった」として扱ってください。

<!-- id: error-codes-you-will-not-see-from-ordinary-use src: 85506663 -->
### 通常の利用では発生しないエラーコード

1506、1507、1509、1510 は、API が報告しうるものの、アプリケーションから意図的に発生させることが難しい条件を表します。受け取ったコードを調べられるように一覧に載せているだけであり、それぞれに分岐を書く必要はありません。誰も作っていないペーストボード名は、これに当たりません。`read` は空のペーストボードとして読み、エラーを報告しません。

<!-- id: c-abi src: 6233650c -->
## C ABI

- C から、そして C の関数を呼べる言語（C#、Dart、Rust など）から同じクリップボードを使うための API です。Swift のアプリは、代わりに `MacClipboardManager` を直接呼びます。C ABI は、既定の上限を持つ `MacClipboardManager.shared` を呼び出します。
- どの関数も任意のスレッドから呼べ、メインスレッドを**待ちません**。ペーストボードはメインスレッドで使われるため、操作はすべて非同期（`_async`）です。関数は引数を確認し、リクエストをメインキューに入れて戻ります。`NTK_CLIPBOARD_ERROR_NONE` は受け付けたという意味で、その後コールバックが**メインスレッドで必ず 1 回だけ**呼ばれます。変更リスナー（`ntk_clipboard_add_change_listener_async`）は異なります。その `done` は 1 回だけ呼ばれて登録が始まったかどうかを伝え、その後、リスナーを削除するまで `callback` が 0 回以上の変更イベントを受け取ります。その `release` は `ntk_clipboard_listener_remove` の後にだけ呼ばれるため、それまで `user_data` を保持してください。`ntk_clipboard_cancel_detection`、`ntk_clipboard_listener_remove`、読み取り用の関数、`_free` の関数は、呼び出したスレッドで実行します。
- メインスレッドで呼んだ場合、コールバックは関数が戻った後に呼ばれます。ほかのスレッドで呼んだ場合は、関数が戻る前、つまりリクエスト ID などの出力が見える前に呼ばれることがあります。結果の対応付けには `user_data` を使ってください。
- それ以外の戻り値は拒否されたという意味です。コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出したスレッドで既に呼ばれています。`NULL` のコールバックは拒否されます。受け付けられた呼び出しでは、`release` はコールバックの後にメインスレッドで 1 回呼ばれます。`user_data` はそこで解放します。
- 入力（文字列、配列、構造体と、その中のポインター）は、呼び出しの間だけ有効であれば十分です。ライブラリは、必要なものを関数が戻る前にコピーします。
- コールバックが受け取るハンドル（`ntk_clipboard_read_result`、`ntk_clipboard_snapshot`、`ntk_clipboard_change`、`ntk_string`、`ntk_bytes`）は受け取った側のもので、それぞれ対応する `_free` で解放します。エラーが `NTK_CLIPBOARD_ERROR_NONE` でない限り `NULL` です。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。`_free(NULL)` は何もしません。`NULL` を渡した読み取り用の関数は `NULL`、0、または -1 を返します。
- 文字列は NUL 終端の UTF-8 で、厳密な UTF-8 でないテキストは `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。返ってくるテキストでは、U+0000 は U+FFFD になります。真偽値は整数です（0 以外が真）。構造体は 0 で埋め、`struct_size` を設定してから、必要なフィールドを設定します。どのフィールドも 0 が既定値で、予約フィールドは 0 のままにしておく必要があります。2.0.0 のサイズ未満または 4096 を超える `struct_size` は `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、このバージョンが知っている部分より後ろに 0 以外のバイトがあると `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` です。
- すべてのコールバックの `system_code` と `ntk_last_system_code()` は、macOS では常に 0 です。
- コールバックはメインスレッドで実行されます。メインスレッドを長くブロックしないでください。また、コールバックから例外（C++、Objective-C、C#）を外に出さないでください。列挙型の値は増えることがあるため、`default` の分岐を書いてください。
- Swift API と同じく、一般ペーストボードを読み取ると、macOS がユーザーに確認することがあります（macOS 15.4 以降。[プライバシー: macOS が確認すること](#privacy-what-macos-may-ask) を参照）。macOS が確認している間も、メインスレッドは動き続けます。拒否された読み取りはエラーにならず、空として読み取られます。拒否された `ntk_clipboard_detect_values_async` は `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` です。
- C ABI にないもの: ペーストボタン、独自の上限、`startObserving` / `stopObserving`（`changes.add` と同じく、変更リスナーはそれぞれが独立した登録です）。エラーは、Swift のケースの関連値を持たない値です。

<!-- id: building src: 4103f632 -->
### ビルド

両方の xcframework をアプリのターゲットに追加し、両方を "Embed & Sign" に設定します。`MacLibraryCApi.framework` は `MacLibrary.framework` に依存しており、この 2 つは同じバージョンの 1 組です。アプリ自身に Swift のコードは必要ありません。最小デプロイメントターゲットは macOS 15.0 です。手順は [対応プラットフォーム: macOS](index.md#supported-platform-macos-arm64-x86-64) を、すべての機能に共通する規則は [C ABI](index.md#c-abi) を参照してください。完了はメインキューを通じて届くため、AppKit アプリと同じく、アプリのメインスレッドはランループを回している必要があります。

`<MacLibraryCApi/NativeToolkitC/Clipboard.h>` をインクルードします。このヘッダーが `Common.h` をインクルードします。代わりに `<NativeToolkitC/Clipboard.h>` をインクルードするには、`dist/{{release}}/mac/include` をヘッダー検索パスに加えます。バインディング生成ツール（ClangSharp、bindgen、ffigen）向けに、同じヘッダーがそこにあります。モジュールを有効にした Objective-C では `@import MacLibraryCApi;` と書けます。ヘッダーは C99 で ASCII だけで書かれており、インクルードするのは `<stddef.h>` と `<stdint.h>` だけです。クリップボードに初期化の関数はありません。以降の例では `#include` の行を省略しています。

```c
/* ライブラリとヘッダーは同じバージョンである必要があります。 */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0 なら 0x020000 */
if (version != NTK_VERSION) {
    /* 埋め込んだフレームワークが、このヘッダーの記述するものではありません。 */
}

/* すべてのコールバックの system_code と同じく、macOS では常に 0 です。 */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h` は、Windows の C ABI が返すリストのハンドル `ntk_string_list` も宣言しています。2.0.0 の macOS にこれを返す関数はありません。OS 間で共有するコードは、同じ方法でこれを読み取ります。

```c
/* 文字列のリストを読み取って解放します（2.0.0 の macOS の関数はこれを返しません）。 */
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

<!-- id: pasteboards src: bde5c007 -->
### ペーストボード

スコープの `NULL` は一般ペーストボードで、0 で埋めた `ntk_clipboard_scope` も同じです。名前付きペーストボードとユニークペーストボードは、種類と名前を持つ `ntk_clipboard_scope` で指定します。`GENERAL` は名前を受け取りません。名前を設定すると `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。

`ntk_clipboard_create_pasteboard_async` は `ntk_clipboard_create_request` を受け取ります。名前を付けた `NAMED`、または名前のない `UNIQUE`（名前はシステムが作ります）です。コールバックは、以降の呼び出しのスコープに設定する種類と名前を受け取ります。`NULL` や空の名前は、すぐに `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` が返ります（Swift API は空の名前を 1505 として報告します）。Swift と同じく、名前付き・ユニークペーストボードはアプリより長く残るため、使い終わったら削除してください。

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_clipboard_scope_kind kind, ntk_string* name)
{
    /* メインスレッドで呼ばれます。error が NONE でない限り name は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope に設定する名前 */
        size_t length = ntk_string_size(name);      /* 終端文字を除いたバイト数 */
        /* 後で必要ならコピーしてください。ntk_string_free まで有効です。 */
        (void)kind; (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL に対しては何もしません */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 一般ペーストボードなら CANNOT_REMOVE_GENERAL です。 */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 1 回だけ呼ばれます。コールバックの後にメインスレッドで、または拒否された呼び出しが戻る前に
       呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

/* 名前付きペーストボードです。作成するか、存在すれば開きます。 */
ntk_clipboard_create_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.kind = NTK_CLIPBOARD_SCOPE_NAMED;
request.name = "nt-sample";
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL,
                                                                  &release_request);

/* ユニークペーストボードです。name は NULL のままにし、システムが作った名前をコールバックが受け取ります。 */
request.kind = NTK_CLIPBOARD_SCOPE_UNIQUE;
request.name = NULL;
error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL, &release_request);

/* 以降の呼び出しでは、スコープでペーストボードを指定します。 */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* または UNIQUE。名前はコールバックが渡したもの */
scope.name = "nt-sample";

/* 削除にはスコープを渡します。NULL は渡せません。 */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);

/* 一般ペーストボードは削除できません。コールバックは CANNOT_REMOVE_GENERAL を受け取ります。 */
ntk_clipboard_scope general;
memset(&general, 0, sizeof(general));
general.struct_size = (uint32_t)sizeof(general);
general.kind = NTK_CLIPBOARD_SCOPE_GENERAL;
error = ntk_clipboard_remove_pasteboard_async(&general, &on_pasteboard_removed, NULL, NULL);
```

<!-- id: copying src: bc10ba73 -->
### コピーする

`ntk_clipboard_write_content` は `ClipboardContent` の C 版です。アイテム（`ntk_clipboard_item`）を持ち、各アイテムは表現（`ntk_clipboard_representation`: 型とそのバイト列）を持ちます。1 つの配列の要素は、どれも同じ `struct_size` です。アイテムが 0 個なら `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT`、表現が 0 個のアイテムは `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS`、1 つのアイテムに同じ型が 2 回あると `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、いずれもすぐに返ります。型の形式が正しいかどうかと、内容が上限に収まるかどうかは、コールバックで届きます。

コピーのコールバックは、書き込み後のペーストボードの変更回数を受け取ります（失敗した場合は -1）。後で追記するために保持しておきます。

```c
static void NTK_CALL on_copied(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* メインスレッドで呼ばれます。INVALID_TYPE、CONTENT_TOO_LARGE、UNAVAILABLE、WRITE_REJECTED はここに届きます。 */
}

static void set_representation(ntk_clipboard_representation* representation, const char* type,
                               const uint8_t* data, size_t size)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = type;
    representation->data = data;      /* size が 0 なら NULL でも構いません */
    representation->size = size;
}

static void set_item(ntk_clipboard_item* item, const ntk_clipboard_representation* representations, size_t count)
{
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representations;
    item->representation_count = count;
}

static void set_content(ntk_clipboard_write_content* content, const ntk_clipboard_item* items, size_t count)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = items;
    content->item_count = count;
}

/* png, png_size: PNG 画像のバイト列。 */
static void copy_png(const uint8_t* png, size_t png_size, const ntk_clipboard_scope* scope)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_representation(&representation, "public.png", png, png_size);
    set_item(&item, &representation, 1);
    set_content(&content, &item, 1);
    (void)ntk_clipboard_copy_async(&content, NULL, scope, &on_copied, NULL, NULL);
}

/* 一般ペーストボード（スコープは NULL）へのテキストです。NULL のオプションでは、内容はこの Mac の中だけに置かれます。release は NULL でも構いません。 */
const char* text = "Copied from MacLibraryExample.";
ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_representation(&representation, "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_item(&item, &representation, 1);
set_content(&content, &item, 1);
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* URL は public.url のバイト列です。 */
const char* url = "https://www.apple.com";
set_representation(&representation, "public.url", (const uint8_t*)url, strlen(url));
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 2 つのアイテムです。 */
ntk_clipboard_representation first;
ntk_clipboard_representation second;
set_representation(&first, "public.utf8-plain-text", (const uint8_t*)"first", 5);
set_representation(&second, "public.utf8-plain-text", (const uint8_t*)"second", 6);
ntk_clipboard_item items[2];
set_item(&items[0], &first, 1);
set_item(&items[1], &second, 1);
set_content(&content, items, 2);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 同じテキストの 2 つの表現を持つ 1 つのアイテムです。 */
const char* rtf = "{\\rtf1\\ansi Copied from MacLibraryExample.}";
ntk_clipboard_representation both[2];
set_representation(&both[0], "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_representation(&both[1], "public.rtf", (const uint8_t*)rtf, strlen(rtf));
set_item(&item, both, 2);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* コールバックなしで、すぐに拒否されます。アイテムが 0 個なら EMPTY_CONTENT、表現が 0 個のアイテムは EMPTY_ITEMS です。 */
set_content(&content, &item, 0);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
set_item(&item, both, 0);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
```

<!-- id: copy-options-appending-and-clearing src: ef7ea15c -->
### コピーオプション、追記、クリア

`ntk_clipboard_write_options` は `ClipboardCopyOptions` の C 版です。`NULL` または 0 で埋めた構造体が既定値で、内容はこの Mac の中だけに置かれます。フィールドは `not_local_only` なので、0 のままなら既定値が保たれます。

`ntk_clipboard_append_async` は `ntk_clipboard_ownership` を受け取ります。コピーに渡したスコープ（一般ペーストボードなら `NULL`）と、そのコールバックが受け取った変更回数です。そのコピーの後にほかの何かがペーストボードに書き込んだ場合、コールバックは `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` を受け取り、何も書き込まれません。追記はオプションを受け取りません。

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* change_count: コピーや追記の後は、次の追記に使う値です。クリアの後は、ペーストボードの新しい
       変更回数です（削除したアイテムの数ではありません）。失敗した場合は -1 です。 */
}

static void set_text(ntk_clipboard_representation* representation, ntk_clipboard_item* item,
                     ntk_clipboard_write_content* content, const char* text)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = "public.utf8-plain-text";
    representation->data = (const uint8_t*)text;
    representation->size = strlen(text);
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representation;
    item->representation_count = 1;
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = item;
    content->item_count = 1;
}

/* scope へのコピーのコールバックが受け取った変更回数を渡して呼びます。 */
static void append_text(const ntk_clipboard_scope* scope, int64_t change_count)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_text(&representation, &item, &content, "appended");

    ntk_clipboard_ownership ownership;
    memset(&ownership, 0, sizeof(ownership));
    ownership.struct_size = (uint32_t)sizeof(ownership);
    ownership.scope = scope;                  /* NULL: 一般ペーストボード */
    ownership.change_count = change_count;
    /* コピーの後にほかの何かが書き込んだ場合、コールバックは OWNERSHIP_LOST を受け取ります。 */
    (void)ntk_clipboard_append_async(&content, &ownership, &on_written, NULL, NULL);
}

ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_text(&representation, &item, &content, "Copied from MacLibraryExample.");

/* Universal Clipboard を通じて、ユーザーのほかのデバイスに内容を提供します。 */
ntk_clipboard_write_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* すべてのアイテムを削除します。ペーストボード自体は残ります。 */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

<!-- id: reading src: 6dae16bf -->
### 読み取る

`ntk_clipboard_read_async` は、すべてのアイテムを、そのすべての型とバイト列とともに読み取ります。`ntk_clipboard_read_data_async` は、その型を持つ最初のアイテムから 1 つの型のバイト列を読み取り、その型を持つアイテムがない場合は `NTK_CLIPBOARD_ERROR_NONE` とともに `NULL` を返します。`ntk_clipboard_get_snapshot_async` は、データを取得せずに、各アイテムの型と、渡した型のいずれかに適合する型を持つアイテム（`public.text` は `public.utf8-plain-text` に一致します）を返します。どれもキャンセルできません。ユーザーがペーストを拒否した場合、2 つの読み取りはエラーなしで空のペーストボードを読み取ります（[プライバシー: macOS が確認すること](#privacy-what-macos-may-ask) を参照）。

型の名前は、読み取り用の関数が返すとおりに届きます。ペーストボードが持つ名前の中の U+0000 は U+FFFD になり、2 つの名前が同じになった場合は両方が列挙されます。列挙された名前を `ntk_clipboard_read_result_data` に渡すと、その名前を本来の名前として持つ型のデータを見つけます。そうでなければ、ペーストボードが持つ名前を並べ替えた順で、該当するもののうち最初の型のデータを見つけます。本来の名前に U+0000 を含む型は、C の文字列では表せないため、`ntk_clipboard_read_data_async` で名前を指定して読み取ることはできません。`ntk_clipboard_read_async` で読み取ってください。

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result は NULL です */
    }
    int64_t change_count = ntk_clipboard_read_result_change_count(result);
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 空。エラーではありません */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            size_t size = 0;
            const uint8_t* data = ntk_clipboard_read_result_data(result, item, type, &size);
            (void)data;
        }
    }
    (void)change_count;
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* その型を持つアイテムがない場合、data は NULL です。 */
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
    int64_t change_count = ntk_clipboard_snapshot_change_count(snapshot);
    size_t item_count = ntk_clipboard_snapshot_item_count(snapshot);
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_snapshot_item_type_count(snapshot, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_snapshot_item_type_at(snapshot, item, index, NULL);
            (void)type;
        }
    }
    /* 型のフィルタがなければ、すべてのアイテムが一致します。件数はアイテムの数です。 */
    size_t matching_count = ntk_clipboard_snapshot_matching_count(snapshot);
    size_t i;
    for (i = 0; i < matching_count; ++i) {
        int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 範囲外なら -1 */
        (void)matching_item;
    }
    (void)change_count;
    ntk_clipboard_snapshot_free(snapshot);
}

static void NTK_CALL on_access_behavior(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                        ntk_clipboard_access_behavior behavior)
{
    switch (behavior) {
    case NTK_CLIPBOARD_ACCESS_DEFAULT:
    case NTK_CLIPBOARD_ACCESS_ASK:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_DENY:
        break;
    case NTK_CLIPBOARD_ACCESS_UNAVAILABLE:   /* macOS 15.4 未満 */
        break;
    default:
        break;                               /* 後のバージョンの値 */
    }
}

ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.utf8-plain-text", NULL, &on_read_data, NULL, NULL);

/* 型を指定しない場合は NULL と 0 です。NULL でない配列と 0 の件数は INVALID_PARAMETER です。 */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.utf8-plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);

/* 一般ペーストボードの読み取りに対するユーザーの設定です。これだけで判断しないでください。 */
error = ntk_clipboard_get_access_behavior_async(NULL, &on_access_behavior, NULL, NULL);
```

<!-- id: detecting src: 7c0fdea8 -->
### 検出する

パターンは `NTK_CLIPBOARD_PATTERN_*` のビットの集合です。0 は `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`、不明なビットは `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、どちらもすぐに返ります。macOS 15.4 未満では、コールバックは `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` を受け取ります。

検出の各関数は、戻る前にリクエスト ID を `out_request_id`（`NULL` でも構いません）に書き込みます。その ID を渡して任意のスレッドから `ntk_clipboard_cancel_detection` を呼ぶと、コールバックはすぐに `NTK_CLIPBOARD_ERROR_CANCELED` で届き、システムの回答は届いた時点で破棄されます。不明な ID や、コールバックが既に届いた ID では、`NTK_CLIPBOARD_ERROR_NONE` を返して何もしません。

`ntk_clipboard_detect_values_async` は内容を読み取り、macOS が先にユーザーに確認することがあります。拒否された場合は `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` です。`ntk_clipboard_detect_metadata_async` は内容を読み取らず、確認もしませんが、プレーンテキストのように記述できない内容に対しては失敗します（`READ_NOT_ALLOWED` または `DETECTION_FAILED`。どちらも「メタデータなし」として扱ってください）。

値は、1.x の Unity ブリッジが返していたものと同じ、UTF-8 の JSON オブジェクトで届きます。この形式は ABI の一部です。要求したパターンや見つかったパターンにかかわらず、以下のキーは常にすべて存在し、キーは並べ替えられています。後のバージョンでキーが増えることはあっても、これらが変わることはありません。配列の中のオブジェクトは、どれも一致したテキストである `matchedString` も持ちます。ほかの返されるテキストと同じく、文字列中の U+0000 は U+FFFD になります。

| キー | 型 | 見つからない場合 |
|---|---|---|
| `patterns` | 文字列の配列。`ClipboardDetectionPattern` の `rawValue`（`"links"`、`"emailAddresses"` など）で、並べ替えられています | `[]` |
| `probableWebURL`、`probableWebSearch` | 文字列 | `null` |
| `number` | 数値。有限でない値は `null` | `null` |
| `links` | オブジェクト `{"matchedString", "url"}` の配列 | `[]` |
| `phoneNumbers` | オブジェクト `{"label", "matchedString", "phoneNumber"}` の配列。`label` は文字列または `null` | `[]` |
| `emailAddresses` | オブジェクト `{"emailAddress", "label", "matchedString"}` の配列。`label` は文字列または `null` | `[]` |
| `postalAddresses` | オブジェクト `{"city", "country", "matchedString", "postalCode", "state", "street"}` の配列。`matchedString` 以外はそれぞれ文字列または `null` | `[]` |
| `calendarEvents` | オブジェクトの配列。`"startDate"` と `"endDate"`（UTC の ISO 8601、たとえば `"2027-03-03T10:00:00Z"`、または `null`）、`"startTimeZoneIdentifier"` と `"endTimeZoneIdentifier"`（タイムゾーンの識別子または `null`）、`"isAllDay"`（`true` または `false`）、`"matchedString"` | `[]` |
| `flightNumbers` | オブジェクト `{"airline", "flightNumber", "matchedString"}` の配列 | `[]` |
| `moneyAmounts` | オブジェクト `{"amount", "currencyCode", "matchedString"}` の配列。`amount` は数値で、有限でない場合は `null` | `[]` |
| `shipmentTrackingNumbers` | オブジェクト `{"carrier", "matchedString", "trackingNumber"}` の配列 | `[]` |

```c
static void NTK_CALL on_patterns(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* ntk_clipboard_cancel_detection: 正常な結果です */
    }
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_LINK) != 0) {
        /* ペーストボードはリンクを持っています。 */
    }
}

static void NTK_CALL on_values(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON ライブラリで解析します */
        (void)json;
    } else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
        /* ユーザーがペーストを拒否しました。 */
    }
    ntk_string_free(values_json);
}

static void NTK_CALL on_metadata(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_metadata_types types, ntk_string* content_type)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (types & NTK_CLIPBOARD_METADATA_CONTENT_TYPE) != 0) {
        const char* type = ntk_string_data(content_type);   /* uniform type identifier */
        (void)type;
    }
    /* プレーンテキストでは READ_NOT_ALLOWED または DETECTION_FAILED です。メタデータはありません。 */
    ntk_string_free(content_type);                          /* CONTENT_TYPE がなければ NULL */
}

ntk_clipboard_patterns patterns = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_LINK |
                                  NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS;
ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;

/* 内容を読み取りません。確認ダイアログは表示されません。 */
uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(patterns, NULL, &on_patterns, NULL, NULL,
                                                                &request_id);

/* 内容を読み取ります。macOS がユーザーに確認することがあります。回答を待つのをやめるにはキャンセルします。 */
uint64_t values_request = 0;
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL, &values_request);
/* どのスレッドからでも、いつでも呼べます。 */
error = ntk_clipboard_cancel_detection(values_request);

/* out_request_id が NULL の場合、検出はキャンセルできません。 */
error = ntk_clipboard_detect_metadata_async(NULL, &on_metadata, NULL, NULL, NULL);
```

<!-- id: change-events src: 0d51938c -->
### 変更イベント

`ntk_clipboard_add_change_listener_async` は 1 つのペーストボードの監視を始めます。これは `changes.add` の C 版です。リスナーはそれぞれが独自のスコープと間隔を持つ独立した登録で、スコープは、そのスコープのリスナーの中で最も短い間隔でポーリングされます。間隔の 0 は既定値（0.5 秒）で、負の値、NaN、60 を超える値は `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。Swift API と同じく、アプリが非アクティブになるとポーリングが止まり、その間の変化は、アプリが戻ったときに 1 つのイベントとして届きます。すでに非アクティブな状態で始めたポーリングは止まりません。

受け付けられた呼び出しは、リスナーを `out_listener` に書き込み、後で最初のイベントの前にメインスレッドで `done` を 1 回呼びます。

| `done` が受け取る値 | その後 |
|---|---|
| `NTK_CLIPBOARD_ERROR_NONE` | リスナーを削除するまでイベントが届きます。`release` は削除の後に呼ばれます |
| エラー（`NTK_CLIPBOARD_ERROR_UNAVAILABLE`（スコープを解決できない）など） | イベントは届きません。`release` は `done` の後に呼ばれます |
| `NTK_CLIPBOARD_ERROR_CANCELED`（監視が始まる前に削除された） | イベントは届きません。`release` は `done` の後に呼ばれます |

`NULL` でない `out_listener` ごとに、`done` が失敗を報告した後でも、`ntk_clipboard_listener_remove` を 1 回呼んでください。メインスレッドで削除した場合、リスナーにそれ以降のイベントは届きません。別のスレッドから削除した場合は、`release` が実行されるまでイベントが届くことがあるため、`user_data` は `release` で解放してください。

`ntk_clipboard_check_foreground_change_async` は、変更回数を、同じスコープに対する前回の確認（自身のものか、変更リスナーのもの）と比較します（フォアグラウンドかどうかは確認しません）。**スコープに対する最初の確認は 1 を返します。**リスナーと併用せず、リスナーの代わりに使ってください。

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* メインスレッドで呼ばれます。change は受け取った側のものです。 */
    ntk_clipboard_scope_kind kind = ntk_clipboard_change_scope_kind(change);   /* NULL なら -1 */
    const char* name = ntk_clipboard_change_scope_name(change, NULL);           /* 一般ペーストボードなら NULL */
    int64_t change_count = ntk_clipboard_change_count(change);
    (void)kind; (void)name; (void)change_count;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL on_listening(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 最初のイベントの前に 1 回だけ呼ばれます。監視が始まった場合は NONE です。 */
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 1 回だけ、メインスレッドで、または呼び出しが拒否された場合は呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 変更回数が前回の確認と異なる場合（と最初の確認）、changed は 1 です。 */
}

void* state = NULL;   /* 独自の状態です。user_data として渡し返されます */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener_async(NULL, 0.0, &on_clipboard_changed,
                                                                    &on_listening, state,
                                                                    &release_listener_state, &listener);

/* 後で、呼び出しが書き込んだリスナーに対して 1 回だけ呼びます。NULL には何もしません。この後はハンドルが無効になります。 */
ntk_clipboard_listener_remove(listener);
listener = NULL;

/* リスナーを使わない場合: アプリがフォアグラウンドに戻ったときに呼びます。 */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);
```

<!-- id: error-values src: 4719ae77 -->
### エラー値

`ntk_clipboard_error` は、上の関数のうち、読み取り用の関数、`_free` の関数、`ntk_clipboard_listener_remove` を除くすべての戻り値であり、すべてのコールバックの `error` です。戻り値は呼び出しが受け付けられたかどうかを示し、コールバックは受け付けられた操作がどう終わったかを示します。値は増えることがあるため、`default` の分岐を書いてください。

| 値 | 名前 | 返る場所 | 条件 | Swift の `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 両方 | 受け付けた / 成功した | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 戻り値 | `NULL` のコールバックや必須の引数、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 以外の予約フィールド、範囲外のスコープの種類やパターンのビット、`GENERAL` に設定した名前、`NAMED` や `UNIQUE` での `NULL` または空の名前（作成時は `UNIQUE` に設定した名前）、アイテムの中で 2 回現れる同じ型、件数が 0 の `NULL` でない型の配列、0 未満・60 超・NaN の間隔 | 1512、1523（ここで先に確認されます） |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 両方 | 戻り値: このバージョンが知らない構造体の部分に 0 以外のバイトがある。コールバック: macOS 15.4 未満での検出 | 1513 |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | コールバック | 分類できない失敗 | 1599 |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | 戻り値 | `item_count` が 0 | 1501 |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 戻り値 | アイテムの `representation_count` が 0 | 1502 |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | コールバック | 名前付き / ユニークペーストボードを解決できない | 1507 |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | コールバック | `ntk_clipboard_detect_values_async` でユーザーがペーストを拒否した。`ntk_clipboard_detect_metadata_async` が記述できない内容 | 1514 |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 戻り値 | `patterns` が 0 | 1503 |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | コールバック | 形式が正しくない型識別子 | 1504 |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | コールバック | ライブラリが使用できないペーストボード名 | 1505 |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | コールバック | 100 MiB を超える表現、または 200 MiB を超える内容 | 1506 |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | コールバック | 一般ペーストボードやそのほかの標準ペーストボードの削除を指定した | 1508 |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | コールバック | `ntk_clipboard_cancel_detection`。`done` では、監視が始まる前に削除されたリスナー | 1524（`cancelled`。C の名前は L が 1 つです） |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | コールバック | ほかの理由で検出が失敗した | 1515 |
| 30 | `NTK_CLIPBOARD_ERROR_WRITE_REJECTED` | コールバック | ペーストボードが書き込みまたは追記を拒否した | 1509、1510 |
| 31 | `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` | コールバック | ownership の変更回数のもとになった書き込みの後に、ほかの何かがペーストボードに書き込んだ | 1511 |

macOS では返りません: 2（`NOT_INITIALIZED`）、5（`OUT_OF_MEMORY`）、8、11、15、16、17、19、20、21、23、25、26。24（`LOAD_FAILED`）と 28（`TIMED_OUT`）は 1521 と 1522 の C の名前ですが、これらを報告するのはペーストボタンだけなので、C ABI からも届きません。

<!-- id: swift-api-equivalents src: 3341e59d -->
### Swift の API との対応

| Swift API | C ABI |
|---|---|
| `MacClipboardManager.shared` | なし（関数はグローバルで、`shared` を使います） |
| `PasteboardScope` | `ntk_clipboard_scope`（`NULL` は `.general`） |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async` と `ntk_clipboard_create_request`（種類と名前が返り、名前は `ntk_string` で届きます） / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async`（コールバックは変更回数を受け取ります） |
| `ClipboardContent`、`ClipboardItemData` | `ntk_clipboard_write_content`、`ntk_clipboard_item`、`ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_write_options`（`not_local_only`） |
| `PasteboardOwnership` | `ntk_clipboard_ownership`（スコープと変更回数） |
| `read` と `ClipboardReadResult` | `ntk_clipboard_read_async` と `ntk_clipboard_read_result_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_data` / `_free` |
| `readData` | `ntk_clipboard_read_data_async` と `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot` と `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async` と `ntk_clipboard_snapshot_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_matching_count` / `_matching_at` / `_free` |
| `accessBehavior` | `ntk_clipboard_get_access_behavior_async` |
| `detectPatterns(_:scope:requestBox:)` | `ntk_clipboard_detect_patterns_async` と `NTK_CLIPBOARD_PATTERN_*` のビット |
| `detectValues(_:scope:requestBox:)` と `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async` と JSON オブジェクト |
| `detectMetadata(scope:requestBox:)` と `ClipboardDetectedMetadata` | `ntk_clipboard_detect_metadata_async`（`NTK_CLIPBOARD_METADATA_*` のビットとコンテンツの型） |
| `RequestBox` / `cancelLoad(_:)` | `out_request_id` に書き込まれるリクエスト ID / `ntk_clipboard_cancel_detection` |
| `changes.add` / `changes.remove` と `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener_async` / `ntk_clipboard_listener_remove` と `ntk_clipboard_change_scope_kind` / `_scope_name` / `ntk_clipboard_change_count` / `ntk_clipboard_change_free` |
| `startObserving` / `stopObserving` | なし（変更リスナーを使います） |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteButton` | なし |
| `MacClipboardManager(limits:)` | なし（`shared` の既定値です） |
| `ClipboardError.errorCode` | `ntk_clipboard_error`（上の表） |
