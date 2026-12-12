# 段階 0f の作業の記録（Swift 6 の言語モード）

- 記録日: 2026-11-29
- 段階: 0f（企画 `plans/2026-11-22-macos-c-abi-plan.md` の 5 章の 0f の行。決定 D-14。知見 8。0e の作業の記録 5.2 の下調べ）
- ブランチ: `feature/NTKIT-19`。0e を閉じたコミット `a2c52944` の上の未コミットの変更
- 環境: この Mac で**ビルドだけ**（Xcode 26.6（17F113、Swift 6.3.3）と 26.3（17C529、Swift 6.2.4））。テストは流していない（VM で別の作業が流す。8 章）
- 手本: iOS の 0f（`ios-c-abi/results/2026-10-25-ios-c-abi-stage0f-working-notes.md`）
- レビュー: `reviews/2026-11-29-macos-c-abi-stage0f-review-v1.md`（Codex の A 2 件を直した。4.3・4.4。v2 の確かめで残った窓は 4.5 で狭め、致命的でないとした）
- 状態: 4 つのターゲットを Swift 6 にし、`MacLibrary`・テスト・サンプルのエラー・警告は 2 つの Xcode のどちらでも 0 件。Swift 6 の実行時の隔離の検査で止まりうる所（`ClipboardPasteContainerView` の `deinit`）を直した。`runModal` に入る道は変えていない

## 1. 測り方

0e の作業の記録の 1 章と同じ（警告の数、`-showBuildSettings` の差分、`swiftc` の引数、swiftinterface と型検査）。ほかに、iOS の 0f の 1 章と同じく、実行時の隔離の検査を SIL で数えた: `MacLibrary` とサンプルの全ソースを `swiftc -emit-sil -Onone -wmo` で Swift 5（+ `StrictConcurrency`）と Swift 6 の 2 通りに下ろし、`_checkExpectedExecutor`・`swift_task_isCurrentExecutor`・`MainActor.assumeIsolated`・`swift_task_deinitOnExecutor` を呼ぶ関数を挙げて比べた（Xcode 26.6）。止まるかどうかを確かめる実行（プローブ）は、この Mac では流していない（テストを VM で流す。8 章）。ログと一覧は scratchpad に置き、リポジトリには入れていない。

## 2. 設定

### 2.1 変えたもの

`SWIFT_VERSION` を、4 つのターゲット（`MacLibrary`、`MacLibraryTests`、`MacLibraryExample`、`MacLibraryExampleTests`）のターゲットの階層（Debug / Release）で `5.0` → `6.0` にした。プロジェクトの階層には `SWIFT_VERSION` が無い（前から）。**`MacLibraryExampleUITests` は D-14 の例外で `5.0` のまま**（0e で付けたターゲットの階層の `SWIFT_STRICT_CONCURRENCY = minimal` もそのまま）。

### 2.2 `-showBuildSettings` の差分（全部）

14 個の一覧（7 ターゲット × 2 構成。外した `UnityMacPlugin` の 2 つを含む）のうち、変わったのは 4 ターゲット × 2 構成の `SWIFT_VERSION`（5.0 → 6.0）と `EFFECTIVE_SWIFT_VERSION`（5 → 6）の 16 行だけ。UI テストのターゲットと `UnityMacPlugin` の 6 つの一覧は 1 行も変わっていない。

### 2.3 `swiftc` の引数の差分

4 つのモジュールで `-swift-version 5` → `6`、`-enable-upcoming-feature StrictConcurrency` と `-enable-bare-slash-regex` が消えた（Swift 6 で必ず入るので、`Swift.xcspec` が `EFFECTIVE_SWIFT_VERSION` が 5 以下のときだけ渡す）。`-target` などほかの引数は同じ。`MacLibraryExampleUITests` の引数は前と同じ（`-swift-version 5`、`StrictConcurrency` なし）。

### 2.4 0e で固定した設定の見直し

iOS の 0f の 2.4 と同じ。Swift 6 の 4 つのターゲットでは、0e で `NO` に固定した upcoming feature のうち Swift 6 で必ず入る 13 個と `SWIFT_STRICT_CONCURRENCY = complete` は効かなくなる（入る）。条件の無い 5 つ（`EXISTENTIAL_ANY`、`INFER_ISOLATED_CONFORMANCES`、`INTERNAL_IMPORTS_BY_DEFAULT`、`MEMBER_IMPORT_VISIBILITY`、`NONISOLATED_NONSENDING_BY_DEFAULT`）と `SWIFT_DEFAULT_ACTOR_ISOLATION = nonisolated` は効き続ける。Swift 5 のまま残る UI テストのターゲットが 18 個の固定を継ぐので、プロジェクトの階層の固定は外していない。

## 3. エラーと警告

| 所 | Xcode 26.6 | Xcode 26.3 |
|---|---|---|
| `MacLibrary`、`MacLibraryTests` | エラー 0、警告 0 | エラー 0、警告 0 |
| `MacLibraryExample`、`MacLibraryExampleTests` | エラー 0、警告 0 | エラー 0、警告 0 |
| `MacLibraryExampleUITests`（Swift 5 + minimal） | エラー 0、警告 0 | エラー 0、警告 0 |

`SWIFT_VERSION` を変えただけでエラーも警告も 0 だった（0e の下調べ 5.2.1 の見込みどおり。0e で complete の警告を 0 にしてあった）。4 章の直しと足したテストの後も 0。Swift 以外の警告は、前も後も `appintentsmetadataprocessor` の情報行だけ。

## 4. 実行時の隔離の検査（dynamic actor isolation）

### 4.1 Swift 6 で増えた検査

Swift 6 は、main actor に隔離された同期の関数・closure が、隔離を知らない呼び出し元（Objective-C、`@preconcurrency` の API、隔離の無い関数型への変換）から呼ばれうる所に実行時の検査を入れる（SE-0423）。main 以外で呼ばれると止まる。

| モジュール | Swift 5 | Swift 6（直す前） | Swift 6（4.3 の直しの後） |
|---|---|---|---|
| `MacLibrary` | 7（`MainActor.assumeIsolated` 6 か所と標準ライブラリの 1） | 57 | 58（4.3: container の `deinit` の 2 つが消え、`PasteCancellation` の `isolated deinit` の 2 つと back-deploy の入口 1 つが増えた） |
| サンプル | 2（`assumeIsolated` 1 と標準ライブラリの 1） | 105 | 105（変えていない） |

### 4.2 1 つずつの判定（`MacLibrary`）

| 所 | 呼ぶもの・スレッド | 判定 |
|---|---|---|
| Dialog の `DispatchQueue.main.async` の block（`showDialog` 3、`showOpenDialog` 2、`showSaveFileDialog` 1）と `execute...` の中の `compactMap` の closure（3） | main queue。closure はその場で同期に呼ぶ | 止まらない。`runModal` に入る道は同じ（main キューの block → 同期の `execute...` → `runModal()`） |
| `@objc MacDialogManager.alertShowHelp(_:)` の入口と中の `assumeIsolated` | AppKit が `runModal` の中で alert の delegate として main で呼ぶ（SDK の `NS_SWIFT_UI_ACTOR`） | 止まらない |
| Notification の `DispatchQueue.main.async` の closure（Manager の 9（`guardOS` を含む）、`didReceive` の 2、`NotificationPermissionHelper` の 3、`NotificationRepositoryImpl.setBadgeCount` の macOS 15 より前の分岐の 1） | main queue | 止まらない |
| `SharePickerPresenter` の `withCheckedThrowingContinuation` の本体（`presentPicker`・`performService`・`beginInFlightForTesting`） | その場で同期に呼ぶ（呼び出し元は main actor） | 止まらない |
| `SharePickerPresenter` の `@objc` の `sharingService(_:didShareItems:)`・`didFailToShareItems` の入口 | AppKit（SDK の `NS_SWIFT_UI_ACTOR`） | 止まらない |
| `SharePickerPresenter` の picker の delegate 2 つの中の `assumeIsolated`（0e で入れた） | AppKit。main で `show` した picker の delegate（SDK に注釈が無い） | 止まらない見込み（0e のレビュー v1 の Codex の 3。VM の Share の UI テストで確かめる） |
| `SharePickerPresenter` の初期化と解放 | `nonisolated init`。`isolated deinit` が無いので、Objective-C の `dealloc` に検査が入らない（SIL で確かめた） | 止まらない（0e の下調べ 5.2.2 の 1 行目。テストを足した。6 章） |
| `ClipboardPasteContainerView` の `@objc init(frame:)`・`init(coder:)` の入口 | `init(frame:)` は AppKit が呼ばない（Swift の `init(handle:content:onCancel:)` を使う）。`init(coder:)` は `unavailable` | 止まらない |
| **`ClipboardPasteContainerView` の `deinit` の `assumeIsolated`** | 最後の参照を手放したスレッド | **main 以外で手放すと止まる**（Swift 5 でも同じ。4.3 で直した） |
| `PasteButtonFactory.makePasteButton` の `PasteButton` の action の closure（2） | SwiftUI が main で呼ぶ | 止まらない |
| `ClipboardChangeMonitor.observeApplicationActivation()` の observer の closure（2）と中の `assumeIsolated` | `queue: .main` で登録した observer | 止まらない |
| Clipboard の `map`・`filter`・`allSatisfy` などの closure と、その関数型の変換の thunk（`ClipboardRepositoryImpl` 3、`ClipboardTypeIdentifierValidator` 3、`ClipboardMappers` 3） | その場で同期に呼ぶ（呼び出し元は main actor） | 止まらない |

サンプルの 105 は、ほとんどが SwiftUI の action と `@MainActor` の完了の closure の入口の検査（main で呼ばれる）。`NotificationEventViewModel` の `assumeIsolated` は `receive(on: DispatchQueue.main)` の中。サンプルのクラスに `deinit` は無い。

### 4.3 止まりうる所: `ClipboardPasteContainerView` を main 以外で手放す（知見 8）

`ClipboardPasteContainerView`（`@MainActor` の `NSView` の部分クラス）は、`makePasteButton` が返す view で、解放されたときに貼り付けの読み込みを取り消す。前の形は nonisolated の `deinit` の中で `MainActor.assumeIsolated { onCancel(handle) }` を呼んでいたので、最後の参照を main 以外で手放すと止まる（Swift 5 でも 6 でも。`assumeIsolated` は言語モードによらず実行時に確かめる）。`makePasteButton` は `NSView` を返し、`NSView` は main actor のクラスなので `Sendable` で、Swift 6 の利用者は main 以外へ渡して手放せる。

`NSView` の部分クラスそのものに `isolated deinit` を付ける形は採らなかった。iOS の 0f の 4.3 で、`isolated deinit` を持つ `NSObject` の部分クラスは、Swift 6 で Objective-C の `dealloc` の入口に main actor の検査が入り、main 以外で手放すと止まると分かっているため。

**直し**（iOS の `ClipboardManagerCleanup` と同じ形）: 取り消しを、`NSObject` でない Swift のクラス `PasteCancellation`（`@MainActor`、`isolated deinit`、internal）に移し、view は handle と closure の代わりにそれを持つ。view の `deinit` は消した。view が解放されると holder が解放され、その `isolated deinit` が main で（main にいればその場で、いなければ main actor に積んで）`onCancel(handle)` を呼ぶ。`@unchecked Sendable`、`nonisolated(unsafe)`、`@preconcurrency` は足していない。

| 振る舞い | 前 | 後 |
|---|---|---|
| main で手放す（普段。AppKit は view を main で解放する） | 戻る前に取り消しが走る | 同じ（holder の `isolated deinit` がその場で走る。既存の PT-08 と足したテストで確かめる） |
| main 以外で手放す | プロセスが止まる | 止まらない。`PasteLifetimeGate` がその場で閉じ、取り消しは main で 1 回、少し後に走る。その間に main actor に届いた読み込みの結果は `onPaste` に届かない。ただし、loader が `onPaste` を呼ぶ直前の最後の確かめと同時に手放したときは、その 1 回が届きうる（4.4、4.5） |

`isolated deinit` は最小 macOS 15.0 でも使える: Swift は `swift_task_deinitOnExecutor` を weak に参照し、組み込みの back-deploy の入口（`swift_task_deinitOnExecutorMainActorBackDeploy`）が **macOS 15.4 以上なら OS の関数を、15.0〜15.3 なら fallback（main にいればその場で、いなければ `Task.detached` の main actor の closure から 1 回）を通る**（Xcode 26.6 と 26.3 の SDK の `_Concurrency` の interface の `if #available(macOS 15.4, ...)`、SIL の 15.4 の判定、生成物の `nm` で確かめた。`minos 15.0`）。**直した記述（0f のレビュー v1、Codex A-2）**: 前の版は境界を macOS 26 とし、「15 の VM は back-deploy、26 の VM は OS の道」と書いていたが誤り。15 の VM（15.8.3）も 26 の VM も OS の道を通る。**15.0〜15.3 の fallback は静的にだけ確かめ、実行していない**（15.0〜15.8.2 は確かめない範囲という企画と D-21 の方針のまま）。

### 4.4 main 以外で手放したとき、取り消しが届く前の結果を止める（0f のレビュー v1、Codex A-1）

4.3 の直しだけでは、main 以外で view の最後の参照が消えると、`isolated deinit` の取り消しが main actor に積まれて走るまでの間、loader は coordinator に持たれたまま通知できる。先に main actor に積まれていた provider の完了が先に走ると `isCancelled` は `false` のままで、view の解放の後に `onPaste` が呼ばれる。公開の契約（`makePasteButton` の「返した view を解放した後は `onPaste` を呼ばない」）を破る（Codex は致命的と判定した）。

**直し**: view の寿命の終わりに同期で閉じる `Sendable` なゲートを足した。

| 型 | 役目 |
|---|---|
| `PasteLifetimeGate`（internal、`Sendable`、`Atomic<Bool>`） | 閉じたかの旗。`close()` はどのスレッドからでもその場で閉じ、main を待たない |
| `PasteViewLifetime`（internal、`Sendable`） | view が持つ。nonisolated の `deinit` で、手放したスレッドの上で同期にゲートを閉じ、その後に持っている `PasteCancellation` を手放す（取り消しが積まれるより前にゲートが閉じる） |
| `ClipboardPasteLoader` | `PasteButtonFactory` が view と同じゲートを渡す。`deliver` と `load` は `isCancelled` に加えてゲートを確かめ、閉じていれば何も届けない |

main で手放したときは、前と同じくその場でゲートが閉じ、取り消しも戻る前に走る。main を待つ同期の dispatch は使っていない。`@unchecked Sendable`、`nonisolated(unsafe)`、`@preconcurrency` は足していない。テストは 6 章。

### 4.5 残る窓（0f のレビュー v2、Codex A-1 の残り）と、致命的でないとした理由

Codex の v2 は、loader がゲートを「開」と読んでから `onPaste` を呼ぶまでの間（結果を組み立てる間）に、別のスレッドで view が手放されると、手放した後に `onPaste` が届きうると指摘した（致命的と判定）。

**親の判断（2026-11-29）: 完全には閉じない。致命的ではない**。完全に閉じるには、確かめと `onPaste` の呼び出しを 1 つの lock の中で行う（手放す側はその lock を待つ）必要があるが、利用者の callback を lock の中で呼ぶと、callback の中から view を手放したときなどに止まる危険がある。残る窓は、(1) view を main 以外で手放す（AppKit が支えない使い方）、(2) しかも main がちょうど貼り付けの結果を届けている最中、の両方が重なったときだけで、狭い。

**狭めたもの**: ゲートの確かめを、結果を組み立てる前に加え、組み立てた**後**、`onPaste` を呼ぶ直前にも行う（`ClipboardPasteLoader.deliver`）。残る窓は、この最後の確かめと `onPaste` の呼び出しの間だけになった。

**契約の書き直し**: 公開の DocC（`MacClipboardManager.makePasteButton` の `onPaste`）を「view を main で手放せば、その後 `onPaste` は呼ばれない。main 以外で手放したときは、手放すのと同時に main で届けている最中の 1 回が届きうる」に直した。前の「返した view を解放した後は呼ばない」は、main 以外の解放について言い過ぎだった。`ClipboardPasteContainerView`、`PasteCancellation`、`ClipboardSystemCoordinator.cancelPaste` のコメントも同じに。移行ガイドは 5.1。

## 5. 公開 API（swiftinterface）

| ファイル | 中身 |
|---|---|
| `results/swiftinterface/MacLibrary-after-0f.swiftinterface` | 0f の後（0e の終わりの interface `MacLibrary-after-0e.swiftinterface` は、0e を閉じた `a2c52944` で組み直しても同じだった） |
| `results/swiftinterface/2026-11-29-stage0f.diff` | `MacLibrary-after-0e` → `MacLibrary-after-0f` の `diff -u` |

組み方は 0e と同じ（Xcode 26.3、Release、`generic/platform=macOS`）。Xcode 26.3 と 26.6 の `swift-frontend -typecheck-module-from-interface` で型検査が通った。

| 宣言 | 前 | 後 | 利用者への影響 |
|---|---|---|---|
| `swift-compiler-version`、`swift-module-flags` | `effective-5.10`、`-swift-version 5`、`-enable-upcoming-feature StrictConcurrency`、`-enable-bare-slash-regex` | `-swift-version 6`（ほかの 2 つは Swift 6 に含まれるので消えた） | interface から組み直す利用者のコンパイラに Swift 6 の言語モードが渡る。Xcode 26.3 以上（D-16）なら組める |
| `ClipboardCallbackResult<T>`、`ClipboardVoidCallback`（Clipboard の完了の型） | `@MainActor (...) -> Void` | `@MainActor @Sendable (...) -> Void` | Swift 6 では main actor の関数型が暗黙に `@Sendable` になる（SE-0434）ので、interface に出た。0e の Dialog・Notification・Share の完了と同じ形にそろった。Swift 6 の利用者の closure は、もとから main actor に隔離されて `Sendable` と推論されるので書き直しは要らない。Swift 5 の minimal の利用者は警告も出ない |
| `MacClipboardManager.startObserving(...onEvent:)`、`makePasteButton(...onPaste:)` | `@escaping @MainActor (...) -> Void` | `@escaping @MainActor @Sendable (...) -> Void` | 同上 |

ほかの宣言は 1 行も変わっていない（4.3 の `PasteCancellation` は internal、`deinit` は interface に出ない）。`shared` に `@MainActor` は付けていない（iOS の 0f と同じ。Dialog・Notification・Share の Manager は `Sendable` の nonisolated のクラスのまま）。

### 5.1 2.0.0 の移行ガイドに書くこと（0f の分）

| 変更 | 利用者がすること |
|---|---|
| `MacLibrary` が Swift 6 の言語モードで組まれる（interface の `-swift-version 6`） | Xcode 26.3 以上で組む（D-16）。Swift 5 の利用者もそのまま使える |
| Clipboard の完了（`ClipboardCallbackResult`、`ClipboardVoidCallback`）と `startObserving` の `onEvent`、`makePasteButton` の `onPaste` の型に `@Sendable` が付く | 書き直しは要らない見込み（main actor の closure）。`Sendable` でない値を main actor の外から捕まえる closure は、complete / Swift 6 で警告 / エラーになる |
| `makePasteButton` が返す view を main 以外で手放してもライブラリの中で止まらなくなった（前は止まった）。`onPaste` の契約を「view を main で手放せば、その後 `onPaste` は呼ばれない。main 以外で手放したときは、手放すのと同時に届けている最中の 1 回が届きうる」に直した | **view は main で手放す**（AppKit の決まり）。main 以外で最後の参照が外れても、ライブラリの取り消しは止まらずに main で 1 回走る。そのとき main で届けている最中だった 1 回の `onPaste` は届きうる（4.5。0f のレビュー v1 の Claude B-2 と v2 の Codex A-1 で直した記述） |

## 6. テスト

| ファイル | 変更 |
|---|---|
| `MacLibraryTests/Clipboard/Presentation/ClipboardPasteLoaderTests.swift`（`PasteButtonLifetimeTests`） | 2 件を足した: `PasteCancellation` を main で手放すと戻る前に取り消しが 1 回走る / `Thread` で最後の参照を手放しても止まらず、取り消しは main で 1 回（`MainThreadCallRecorder` で数える）。holder を直に手放すので、`NSView` を main 以外で解放しない。参照を運ぶ箱は `Mutex<PasteCancellation?>` を持つ `Sendable` のクラス |
| `MacLibraryTests/Share/SharePickerPresenterTests.swift` | 1 件を足した: `SharePickerPresenter` を `Thread` で作って手放しても止まらない（4.2） |

| `MacLibraryTests/Clipboard/Presentation/ClipboardPasteLoaderTests.swift`（`PasteButtonLifetimeTests`。4.4・4.5） | 2 件を足した: (1) 本物の loader と coordinator、合成の provider で、loader が結果を組み立てた後・最後のゲートの確かめの前（テスト用の口 `beforeFinalGateCheckForTesting`。普段は `nil`）に、別のスレッドで `PasteViewLifetime` を手放して待つ。順序は「結果を届けている最中 → view が消える（ゲートがその場で閉じる）→ 取り消しが main で走る」に固定され、時間に頼らない（v2 の Codex B-1 で、固定の 200 ms の待ちに頼った前の形から書き直した）。口の中で、ゲートが閉じたことと、取り消しがまだ走っていない（登録が 1 つ残る）ことを記録し、`onPaste` が 0 回、その後に取り消しが走ることを確かめる。ゲートが無い版、または最後の確かめが無い版では `onPaste` が 1 回呼ばれて落ちる / (2) main で手放すと、戻る前にゲートが閉じて取り消しも走る。どちらも `NSView` を作らない |

`@Test` の数は 330 → 335（0f の初めの版で 333、レビュー v1 の直しで +2）。既存の PT-08（`deinitCancelsPaste`。view を main で `nil` にすると、戻る前に取り消しが走る）は変えていない。

## 7. 単体テストの監査（U-29）のやり直し

| suite | 判断 | 読んだこと |
|---|---|---|
| `PasteButtonLifetimeTests`、`ClipboardPasteLoaderTests` | `notListed`（そのまま） | 足した 2 件は `PasteCancellation` と記録の箱だけで、貼り付け板にも画面にも触れないが、同じ suite の既存のテストが `PasteButtonFactory.makePasteButton` と本物の coordinator を使う（0d の理由のまま） |
| `SharePickerPresenterTests` | `notListed`（そのまま） | 足した 1 件は作って手放すだけ。既存の 50 ms の固定の待ちの理由はそのまま |
| 載せた 22 の suite | `suites`（そのまま） | 本文は変わっていない。依存する実装の変更は `ClipboardPasteContainerView` の取り消しの持ち方だけで、載せた suite はこの view を作らない。言語モードが変わり実行時の検査が増えたが、私物への届き方は変わらない |

照らす語は、載せた 22 の suite と 5 つの helper で表と一致した（仮のレビューを入れた表で 22 が選ばれ問題 0）。`treeHash` を取り直し、`auditedAt` 2026-11-29、`auditedBy` を `Claude (stage 0f re-audit)` に、**`review` は null**（別のモデルのレビューは親が頼む。それまで `--where mac` の単体テストは 0 件）。ランナーの自己テスト 213 件、成功（skip 8）。

### 7.1 レビュー v1 の直しの後の読み直し

4.4・4.5 の直し（`ClipboardPasteContainerView.swift`、`ClipboardPasteLoader.swift`（最後の確かめとテスト用の口）、`PasteButtonFactory.swift`、`MacClipboardManager.swift` の DocC、`ClipboardSystemCoordinator.swift` のコメント）と足した 2 件の後に読み直した（v2 の直しの後にもう一度）。変わったテストのファイルは `ClipboardPasteLoaderTests.swift`（`PasteButtonLifetimeTests` と `ClipboardPasteLoaderTests`。どちらも `notListed` のまま）だけ。足した 2 件は本物の loader と coordinator、合成の provider、ゲートと `PasteViewLifetime` だけで、貼り付け板・画面・`NSView` に触れない（同じ suite の既存のテストの理由で `notListed` のまま）。載せた 22 の suite の本文は変わっていない。`ClipboardLogAuditTests` は Clipboard のソースのログを読むが、足したログは `[init]`・`[close]` と、`[deliver]` の `current`（`harmlessNames` の名前）の補間 1 つで、数え方の下限（40 ファイル・140 式）を下回らない。照らす語は表と一致（仮のレビューで 22 が選ばれ問題 0）。`treeHash` を取り直し、`review` は null のまま。ランナーの自己テスト 213 件、成功（skip 8）。2 つの scheme は Xcode 26.6 と 26.3 で警告 0。swiftinterface は 0f の版と同じ（足した型は internal）。SIL の実行時の検査の数も 58 のまま。

## 8. VM で確かめてほしいこと（15 の VM と 26 の VM の両方）

1. `MacLibraryTests` 全件（335 件）。とくに足した 5 件（`PasteButtonLifetimeTests` の 4 件、`SharePickerPresenterTests` の 1 件）。`isolated deinit` は 15 の VM（15.8.3）も 26 の VM も OS の道を通る（4.3。15.0〜15.3 の fallback は確かめない）
2. `MacLibraryExampleTests`（Swift 6 になった）
3. UI テスト全件を基準と比べて changed=0。とくに Swift 6 の実行時の検査に当たる所: Dialog（D5 のヘルプのボタン、パネル）、Share（ピッカーの取り消し `didChoose(nil)`、除外 `sharingServicesForItems`、サービスの完了）、Clipboard の貼り付けのボタン（作って画面を離れたときの取り消し）、Notification のアクション（`didReceive` → main）
4. 企画の 0f の行の 1a-6 の測り直し（出し方 A のまま、Dialog の間のほかの完了と取り消しの振る舞いが 0e の前と同じこと）

## 9. 残っていること

- 1a-6 の測り直し（8 章の 4）
- `artifact/topics/migration/README.md` の macOS の Swift 6 の行（企画 5.2。済んだら書き足す）、企画 8.3 の表の Swift の言語モードの行、README の状態の行は、0f を閉じるときに親がまとめて行う
- 単体テストの監査表の別のモデルのレビュー（7 章）

## 10. 1a-6 の測り直し（2026-11-29 午後。出し方 A のまま）

- 段取りと 0e の前・後の結果: `results/2026-11-29-macos-c-abi-1a6-remeasure-plan.md`（1〜5 章が段取り、6 章が 0e の前・後）。試作は `results/probes/1a6c-library-dialog/main.swift`（`MacDialogManager` を本当に呼ぶ。どのコミットでも同じソース、Swift 5 の言語モード）
- 0f の回: `1a38052b` の `git archive` を VM に写して組み（作業ツリーは使っていない）、15（15.8.3、Xcode 26.3）と 26（26.6.2、Xcode 26.6）で各 2 回。組むときの警告 0。作業用のフォルダーは読んだ後に VM から消した。後の貼り付けの容れ物の直しは Dialog に関わらないので、この回は `1a38052b` のまま

| # | 比べること | 0e の前（`7bcbd341`） | 0e の後（`a2c52944`） | 0f の後（`1a38052b`） |
|---|---|---|---|---|
| M1 | 開いている間の 5 つの積み方 | run loop の 3 つは開いている間、GCD と `Task { @MainActor }` は閉じた後 | 同じ | 同じ |
| M2 | ライブラリのほかの完了（`getAuthorizationStatus`） | 閉じた後に main で | 同じ | 同じ |
| M3 | 取り消し | GCD の `abortModal` は届かず 6 秒の安全の Timer で閉じた。run loop の `abortModal` は届いた | 同じ | 同じ |
| M4 | 取り消されたときの完了 | 1 回、main。アラートは最初のボタンの成功、パネルは `isCancelled: true` | 同じ | 同じ |
| M5 | 開いている間に別のスレッドから呼んだ、表示の前の失敗 | 呼び出し元のスレッドで、戻る前に、開いている間に | main で 1 回、戻った後、閉じた後に（0e の 4.4） | 0e の後と同じ |
| M6 | ファイルのパネル | アラートと同じ | 同じ | 同じ |

- 15 と 26 の違いは時刻のほかに無い。どのコミットも 2 回とも同じ並び（0e の後と 0f の後は、時刻を除いた行が一致）
- **判定**: 0e・0f は、Dialog の間のほかの完了と取り消しの振る舞いを変えていない（M1〜M4・M6 は 0e の前と同じ。M5 は 0e の意図した変化のまま、0f で変わっていない）。DoD の「0e・0f の後に 1a-6 の測りを流し直し…」の行を満たす
- 0e の前からの振る舞いとして記録したもの: `abortModal` で閉じたアラートの完了が「最初のボタンの成功」として返る（取り消しと見分けられない。1b の取り消しの契約で扱う）

## 11. VM の比べ（2026-11-29 夕方。基準は取り直していない）

全件を 15 と 26 の VM で 1 回ずつ流し、0d の基準（15: `scripts/mac/baselines/test_mac.baseline.vm-15.8.3.json`、26: `scripts/mac/baselines/test_mac.baseline.vm26-26.6.2.json`）と比べた（`--where vm` / `--where vm26`、`--baseline` なし）。

| VM | 流した木 | 件数 | 落ちた | changed | added | removed |
|---|---|---|---|---|---|---|
| 15（15.8.3、Xcode 26.3） | `66cc31c8`（貼り付けの容れ物の 1 つ目の直し） | 475 | 3 | 2 | 27 | 0 |
| 26（26.6.2、Xcode 26.6） | `2618f29b`（2 つ目の直し `0d480f98` を含む） | 478 | 0 | 0 | 27 | 0 |

- **15 の 3 件**:
  - `MacLibraryTests/PasteButtonLifetimeTests/resultQueuedBeforeDeferredCancellationIsDropped`（足したテスト、added のまま落ちた）。2 つ目の直し（`0d480f98`。ゲートの確かめを `onPaste` の直前に移し、テストを決定的にした）の前の木だった。直しの後の `2618f29b` の `mac/` を 15 の VM に写し、`MacLibrary` のスキームの単体テストだけを別に流した: 335 件すべて通った（Xcode 26.3）
  - `NotificationEventUITests/testN21_bodyClickInTheBackground` と `testN24_replyAction`（どちらも `notificationRoot`: Immediate Notification の根が 10 秒で出ない）。その時刻に NotificationCenter の `canDisplayWhileCenterIsClosed: false` が 2 回あった（05:04:08 と 05:05:48。VM の時刻）。0d の 34 章で記録した、バナーを出さない OS の揺れで、0f の直しによるものではない。`2618f29b` で `--feature Notification` を別に 1 回流し、64 件すべてが通った（N21・N24 を含む）
- **26**: 478 件すべてが通り、changed=0。単体テスト 335 件（足した 5 件を含む）と `MacLibraryExampleTests` 20 件も通った
- **added の 27**: 0e で足した 20 個、0e の監査の直しの後の `MacDialogManagerTests` の 2 個（`showDialogInvalidIcon…`）、0f で足した 5 個（`PasteButtonLifetimeTests` の 4 個: `cancellationReleasedOffMainRunsOnMainOnce`、`cancellationReleasedOnMainRunsInPlace`、`lifetimeReleasedOnMainClosesAndCancelsInPlace`、`resultQueuedBeforeDeferredCancellationIsDropped`、`SharePickerPresenterTests` の `creatingAndReleasingOffMainDoesNotStop`）。`SharePickerPresenter` と貼り付けの容れ物を main 以外で手放すテストは、2 台とも止まらずに通った（15 の 1 件は上のとおり直しの前の木）
- **UI テスト**: 2 台とも、Dialog（D5 のヘルプ、パネル）、Share、Clipboard の貼り付けのボタン、Notification のアクションを含む全件が、上の OS の揺れの 2 件のほかは通り、changed=0。Swift 6 の実行時の検査で止まったものは無い
- 26 の VM の `~/ntk/runs` に残っていた止めた回のフォルダーは、この回の前に無くなっていたことを確かめた（`~/ntk/runs` と `~/ntk/failed` は空）
