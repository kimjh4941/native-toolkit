# macOS コーディングルール

## 適用対象

このルールは以下に適用する。

- Swift 実装（`mac/MacLibrary/`, `mac/UnityMacPlugin/` 配下）
- Objective-C 実装（Bridge 層 `.h` / `.m`）

---

## ログ（`os.Logger`）

全メソッドの先頭1行目に、全パラメータを含むログを必ず入れる（秘密の値は下の「秘密の値を伏せる」の例外）。

- `MacLibrary` は `os.Logger` を呼ぶ所で直に呼ぶ（2026-11-30、段階 1b。`artifact/topics/macos-c-abi/designs/2026-11-30-macos-c-abi-swift-api-design.md` の SW-24・8.7。iOS の `ios.md` の「ログ」と同じ形）。1.x の `Log`（`Log.d` / `Log.e`）は 1b の C1 で `internal` にし、C2〜C6 で全機能を `os.Logger` に移したので C6 で消した
- 通常ログ: `logger.debug("...")`。エラーログ: `logger.error("...")`。知らせ: `logger.info("...")`
- subsystem は `com.jonghyunkim.nativetoolkit.MacLibrary`（0g。framework の bundle id）
- サンプル（`MacLibraryExample`）も自分の `os.Logger`（subsystem はサンプルの bundle id `com.jonghyunkim.mac.nativetoolkit.example`）を使う
- Objective-C の Bridge（`UnityMacPlugin`）は D-22 でビルドから外し、段階 3 で消す（ソースは参照のために残す）。`Log` が `internal` で `@objc` でないので、Objective-C の `[Log d:...]` の形は使えない。この節を Bridge には当てない

### Swift フォーマット

```swift
import os

// The file's logger: subsystem is the library's, category is the type name.
private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "FullClassName")

public func sample(identifier: String, title: String, password: String, count: Int) {
    logger.debug("[sample] identifier: \(identifier, privacy: .public), title: \(title, privacy: .private), passwordLength: \(password.utf8.count, privacy: .public), count: \(count, privacy: .public)")
    // existing logic...
}
```

| 項目 | 規則 |
|---|---|
| logger の持ち方 | ファイルの `private let logger`。generic の型・`@MainActor` の型・`nonisolated` の関数・`deinit` からも使える。1 つのファイルに型が複数あれば、型ごとに名前を分ける（`queueLogger` など） |
| category | 型名の文字列 |
| privacy | 補間ごとに必ず付ける。関数名・識別子（ライブラリが作った id）・件数・長さ・列挙・真偽値・エラーの case・`FailureDetail` は `.public`。そのほかの利用者の値（通知の identifier、category の名前、UTI など）は `.private` |
| 秘密の値 | 下の「秘密の値を伏せる」の値は、`.private` でも補間に入れない。長さ・有無・件数だけを `.public` で入れる |
| エラー | 付随値を含まない case 名だけを `.public` で入れる（`error` 全体や `localizedDescription` を補間しない） |
| 型の制約 | `OSLogInterpolation` は `CustomStringConvertible` を求めるので、列挙などは `String(describing:)` で包む。closure の中で property を補間するときは `self.` を書く |
| Release | `#if DEBUG` で消さない（`.debug` は OS が保存しない） |
| 確かめ | 秘密の値の名前が補間に入っていないかを、ログの監査のテスト `LibraryLogAuditTests`（`MacLibraryTests/Common/`。1b の C4 で 0f の `ClipboardLogAuditTests` を広げた。`os.Logger` に移った機能のソースを読み、補間ごとの `privacy:`、`.public` は件数・真偽値・case 名などだけ、`.private` は出さない値でないことを照らす。C6 で通知も加え、すべての機能が対象。1b のレビュー v1 で、`.rawValue` は決めた式だけを許し、名前に path・url・title・message・text・body を含む値は `.private` でも出さない、UTI は `.private` か件数だけ、に締めた）で照らす |

### 対象

- `public` / `internal` Swift 関数
- `override` Swift 関数
- `@objc` 公開関数
- 通知機能コード内のローカル関数

### 除外

- data model / enum / protocol 宣言
- private utility extension 関数
- 純粋 UI ユーティリティ
- 既にログがある箇所（重複追加しない）

### 秘密の値を伏せる（例外）

全パラメータを出す規則の例外として、秘密になりうる値はログに出さない（2026-11-30。Swift の設計書の SW-24・8.7。iOS の `ios.md` と同じ考え）。

| 項目 | 規則 |
|---|---|
| 出さない値 | パスワード、Dialog のタイトル・本文・入力欄の値・選んだパスと保存のパス、通知の内容（`title`、`subtitle`、`body`、userInfo の値。キーは出す）と返信（`userText`）、Share の内容（テキスト、URL、件名、題、ファイルの名前。件数だけ）、クリップボードの本文、system の `localizedDescription` |
| 書き方 | 長さ・有無・件数・種類だけを出す。今の公開の型の `description` は変えず、ログの所で伏せる。エラーの値が URL やパスを持つときは、case の名前だけを出す |
| 出してよい値 | 関数名、長さ、件数、ライブラリが作った id、種類、列挙、真偽値、エラーの case |
| 先頭のログ | 残す。伏せる値を持つ引数は長さか有無だけを出す |
| OS の違い | Android（`android.md`）は通知のタイトルとメッセージを出してよい値とするが、macOS は iOS と同じく通知の内容をすべて伏せる |

---

## Objective-C / Swift ブリッジの型

Swift の API を Objective-C から呼び出す際、completion ブロックの引数型を必ず Swift 側の型と合わせる。

| Swift 側の型 | ObjC ブロック引数で使う型 |
|---|---|
| `Bool` | `BOOL`（`bool` は不可） |
| `Int` | `NSInteger` |
| `String?` | `NSString * _Nullable` |

**NG 例（コンパイルエラーになる）:**
```objective-c
[manager doSomethingWithCompletion:^(bool isSuccess, NSInteger errorCode, NSString* errorMessage) {
```

**OK 例:**
```objective-c
[manager doSomethingWithCompletion:^(BOOL isSuccess, NSInteger errorCode, NSString* errorMessage) {
```

`bool`（C の `_Bool`）と `BOOL`（`signed char`）はブロックシグネチャ上で別型扱いされ、コンパイルエラーになる。

---

## Manager の公開 API（同期性と Main Actor 制約）

方針は `common.md`「Manager の公開 API 方式」を参照。macOS では次の形で実装する。

- callback 版（Bridge 向け）: 既存 API は `(Bool, ..., String?) -> Void` 形式を維持する。新規 API は、非同期完了または任意スレッドから Main Actor への配送完了を通知する場合に callback 形式にする
- ネイティブ版（Swift 呼び出し元向け）: 同期 UseCase は `throws`、非同期 UseCase は `async throws` で、その同期性を維持した薄いラッパーにする。戻り値を意図的に無視できる API に限り `@discardableResult` を付ける
- AppKit など Main Actor 要件がある API は `@MainActor` で分離する。同期 API を Main Actor 限定で公開する場合は `@MainActor` + 同期関数、任意スレッドからの呼び出しに対応する場合は Main Actor へ非同期配送して完了を通知する
- サンプルアプリ（`MacLibraryExample`）は処理に合うネイティブ版を使う。同期 API は直接呼び、`async throws` API は同期 action から `Task { try await ... }` で橋渡しする

### `async` の要否（重い処理か軽い処理か）

Manager の公開 API と内部 helper は、システム API / UseCase の同期性を維持する。Main Actor への配送が必要な場合は、その配送境界も考慮して公開形式を決める。

- **`async` にすべきもの**: システム API 呼び出しが実際に非同期・待機を伴うもの
- **`async` にしなくてよいもの**: `FileManager` を使ったローカルの一時ファイル書き込み・読み込みなど、同期的に完結する軽量処理。`ShareSampleView.swift` のファイル準備 helper 群は plain な同期関数のままで、呼び出し元の `Task { }` ブロック内から同期呼び出しされている（これが確立された慣例）
- UI 状態の更新は `@MainActor` または `await MainActor.run { ... }` で Main Actor に戻す。既存コードが `DispatchQueue.main.async { ... }` を使っている場合は、その契約を維持する

### `async` の要否（重い処理か軽い処理か）

Manager の公開 API（ネイティブ版）は上記のとおり必ず `async throws` にするが、その内部で呼ぶ private helper まで一律 `async` にする必要はない。

- **`async` にすべきもの**: システム API 呼び出しが実際に非同期・待機を伴うもの
- **`async` にしなくてよいもの**: `FileManager` を使ったローカルの一時ファイル書き込み・読み込みなど、同期的に完結する軽量処理。`ShareSampleView.swift` のファイル準備 helper 群は plain な同期関数のままで、呼び出し元の `Task { }` ブロック内から同期呼び出しされている（これが確立された慣例）
- UI 状態の更新は `DispatchQueue.main.async { ... }` でメインスレッドに戻す

---

## コメント（DocC / HeaderDoc）

### Swift

`public` なシンボルには DocC コメントを付ける。

**対象（必須）:**

- `public class` / `struct` / `enum` / `protocol`
- `public func`
- 非自明な `public` プロパティ

**除外:**

- `private` / `internal` 関数
- `override` 関数
- 自明な getter / setter

### Objective-C

公開ヘッダの関数・型には HeaderDoc 形式のコメントを付ける。

**対象（必須）:**

- `.h` の公開関数宣言
- callback typedef
- 非自明な公開定数

---

## コメントと言語ポリシー

- コメント本文（DocC、HeaderDoc、行コメント、ブロックコメント）は英語で記述する
- ユーザー向けメッセージ文言（UI テキスト、statusText、Toast、Dialog 文言）は英語で記述する
