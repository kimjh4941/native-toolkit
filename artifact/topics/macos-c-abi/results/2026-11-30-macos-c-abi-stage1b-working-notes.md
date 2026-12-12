# 段階 1b の作業の記録（Swift の API の補完）

- 記録日: 2026-11-30
- 段階: 1b（企画 `plans/2026-11-22-macos-c-abi-plan.md` の 5 章の 1b の行）。設計は `designs/2026-11-30-macos-c-abi-swift-api-design.md`（SW-1〜SW-26。以下「設計書」）と `designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`（第 1 部）
- ブランチ: `feature/NTKIT-19`。設計書に 1b の前の測りを反映したコミット `b3e92ab7` の上の未コミットの変更
- 環境: この Mac で**ビルドだけ**（Xcode 26.6 と 26.3）。テストは流していない（VM で別の作業が流す。各コミットの「VM で確かめること」）
- 手本: iOS の 1b（`artifact/topics/ios-c-abi/designs/2026-10-31-ios-c-abi-swift-api-design.md`、`ios/IosLibrary/IosLibrary/Common/`）

コミットの分け方は設計書 15.1 の C1〜C7。この記録はコミットごとに節を足す。

## 1. C1 共通（T1・T3）

### 1.1 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `agent-rules/coding-rules/mac.md` の「ログ」の節（T1） | `Log.d` / `Log.e` の規則を、`ios.md` と同じ `os.Logger` の規則に書き直した: ファイルの `private let logger`、category は型名、補間ごとの `privacy:`、エラーは case 名だけ、秘密の値を伏せる例外の表（出さない値は SW-24 の集合）。subsystem は `com.jonghyunkim.nativetoolkit.MacLibrary`、サンプルはサンプルの bundle id。iOS の `.libraryDebug`（`OSLogStore` で読み返すテストのための上げ下げ）は写さず `logger.debug` にした（macOS のログの監査は 0f の `ClipboardLogAuditTests` と同じくソースを読む形。8.7）。Objective-C の書式の節は外し、ビルドの外の Bridge（D-22）には当てないと書いた | SW-24、8.7、T1 |
| `Common/Domain/PresenterSelection.swift`（public） | `applicationModal`・`keyOrMainWindow`・`foreground` と内部の `Kind`（`provided` は `AnyObject` を返す closure。Domain は AppKit を import しない） | SW-1、付録 A |
| `Common/Presentation/PresenterSelection+AppKit.swift`（public） | `window(_:)`（`@MainActor @Sendable () -> NSWindow?`）。iOS の `PresenterSelection+UIKit.swift` と同じ置き方。設計書 6.1 の表に無いファイルだが、Domain から AppKit を外すために要る（宣言は付録 A のとおり） | SW-1、付録 A |
| `Common/Domain/RequestBox.swift`（public） | iOS の写し（`init()`・`isClosed`、内部の `attach`・`close`・`outcome`）。`RequestBoxOutcome` は iOS の 5 つに `noPresenter` を足した（6.3.1 の「解けない」の値） | SW-2、6.3.2 |
| `Common/Domain/FailureDetail.swift`（public） | iOS の写し | 6.3.5 |
| `Common/Presentation/PresenterResolver.swift`（internal） | 6.3.1 の表の 1 か所。`PresenterEnvironment`（`NSApp` を読む `AppKitPresenterEnvironment` と、テストの偽物）の上で解く。使える window = `contentView` があり、`NSPanel` でなく、`NSApp.modalWindow` でない。`foreground` は active・見える・最小化でない・`isOnActiveSpace`（MP1-11）。Share（`PresenterUse.share`）は `NSApp.modalWindow` があれば `applicationModal` 以外を `noPresenter` にする（6.3.1、MM-11b） | 6.3.1、MP1-11 |
| `Common/Presentation/ModalPresentationQueue.swift`（internal） | Dialog・パネル・Share の 1 つの列と表示の枠（SW-13）。先頭は `CFRunLoopPerformBlock(main, commonModes)` と `CFRunLoopWakeUp` から始め、`enqueue` の中でも前の `runModal` の戻りの中でも始めない（SW-3）。Share の 2 つ目は `shareAlreadyInProgress`。取り消し（SW-4）は (a) 列の中なら外す、(b) 自分が一番内側のモーダルなら `endPresentation`（C2 で `abortModal`）、(c) ホストのモーダルが上なら `CFRunLoopObserver`（`beforeWaiting`、modal panel と common modes）で前面に戻ったかを閉じる直前に確かめて閉じる（MM-3 の測りの形）。完了は列でなく箱が返す（取り消しの時点で 1 回） | SW-3・SW-4・SW-13、6.3.3 |
| `Common/Presentation/ReleaseWatch.swift`（internal） | iOS の写し（UIKit を使わない）。関連オブジェクトの鍵は、iOS の `nonisolated(unsafe) static` の生のポインタでなく、`Sendable` な final class の 1 つのインスタンスの番地にした（`nonisolated(unsafe)` を使わずに済む。`import ObjectiveC` も interface に出ないよう `Foundation` にした） | 6.3.4、SW-12 |
| `Common/Log.swift` | `@objcMembers public class Log: NSObject` → `enum Log`（internal）。中身は同じ。機能のコードは C2〜C6 で `os.Logger` に置き換えるまで使い続ける | SW-21 |
| `Clipboard/Common/ClipboardLog.swift` | `public enum` → internal（関数も）。伏せ方を `privacy:` に置き換えるのは C4 | SW-21、8.7 |
| `MacLibrary.docc/MacLibrary.md` | `Log` の項目と「`Log` で秘密を出さない」の文を外し、subsystem と `Log` が internal になったことを書いた。`PresenterSelection`・`RequestBox`・`FailureDetail` の節を足した | SW-21 |
| サンプルの 6 ファイル（`ClipboardSampleView`、`DialogSampleView`、`MacLibraryExampleApp`、`NotificationEventLog`、`NotificationSampleView`、`ShareSampleView`） | `Log.d` / `Log.e`（81 か所）を、ファイルの `Logger(subsystem: "com.jonghyunkim.mac.nativetoolkit.example", category: <型名>)` の `debug` / `error` に置き換えた。補間ごとに `privacy:`（ラベル・id・件数・真偽値・列挙・エラーは `.public`、Dialog の結果（タイトルとパス）と結果の文字列は `.private`）。通知の返信と userInfo の JSON は長さだけにした（`userTextLength`、`userInfoJsonLength`）。画面の結果の行（UI テストが読むもの）は変えていない | SW-21、mac.md |

**変えなかったもの**: 機能のコード（Dialog・Share・Clipboard・Notification）は C2〜C6。`ModalPresentationQueue.shared` と `PresenterResolver` はまだどの機能からも使っていない（C2 から）。

### 1.2 足したテスト（`MacLibraryTests/Common/`、50 件）

| ファイル | 件数 | 確かめること |
|---|---|---|
| `FailureDetailTests.swift` | 4 | iOS の写し |
| `RequestBoxTests.swift` | 8 | iOS の写し 7 件と、`RequestBoxOutcome` のログの名前が case 名だけ（`completed` の値を出さない）の 1 件 |
| `ReleaseWatchTests.swift` | 6 | iOS の写しから、UIKit の 2 件（表示の手順を通すもの、本物の view controller）を除いた 6 件。見張る物は `NSObject` |
| `PresenterResolverTests.swift` | 16 | 6.3.1 の表（`applicationModal` は解かない、key → main、パネル・モーダルの window・`contentView` の無い window を外す、`foreground` の 3 つの条件と inactive、`window(_:)` を 1 回呼ぶ・`nil` やパネルは `noPresenter`、Share はモーダルの間 `noPresenter` で Dialog は解ける） |
| `ModalPresentationQueueTests.swift` | 16 | FIFO、`enqueue` の中で始めない、1 つずつ、次も run loop のブロックから、閉じた箱は始めない、2 回目の `finished` を無視、取り消しの (a)・(b)・(c)（完了は取り消しの時点で 1 回、(c) はホストのモーダルが閉じるまで閉じない）、(c) の観測が別の終わり方で止まる、Share の取り消し、Share の 2 つ目、Dialog → Share → Dialog、Dialog → Share1 → Share2、Share の間の Dialog は待つ、本物の環境のブロックが後で main で走る |
| `CommonTestSupport.swift` | - | iOS の写し（`drainMainQueue`、`OutcomeRecorder`） |

設計書 13.1 の「Share の同時の 2 つ（完了がそれぞれ 1 回、順は確かめない）」は、Share の manager が列を使う C3 で足す（列の単体では、断った 2 つ目の完了は呼ぶ側が返すため）。

### 1.3 確かめたこと（この Mac ではビルドだけ）

| 確かめ | 結果 |
|---|---|
| `MacLibrary` と `MacLibraryExample` の 2 つの scheme の build-for-testing（新しい derived data）、Xcode 26.6 と 26.3、ふつうの組み方と whole-module の 2 通り | 8 回ともエラー 0、警告 0（Swift 以外は前と同じ `appintentsmetadataprocessor` の情報行だけ） |
| `@preconcurrency`・`nonisolated(unsafe)` | 足していない（ライブラリとテストのコードで使っている所は 0 件のまま。`MacDialogManager.swift` のコメントに語が 1 つあるだけ） |
| swiftinterface（0e と同じ組み方: Xcode 26.3、Release、`generic/platform=macOS`、`BUILD_LIBRARY_FOR_DISTRIBUTION=YES`） | `results/swiftinterface/MacLibrary-after-1b-c1.swiftinterface` と、`MacLibrary-after-0f` からの差 `2026-11-30-stage1b-c1.diff`（0g の後の interface は `after-0f` と同じ）。差は、`ClipboardLog` と `Log` が消えたことと、`FailureDetail`・`PresenterSelection`（と `window(_:)`）・`RequestBox` が足されたことだけで、付録 A の宣言と同じ。Xcode 26.3 と 26.6 の `swift-frontend -typecheck-module-from-interface` で型検査が通った |
| 単体テストの監査表（U-29） | 載せた 22 の suite と helper の本文は変わらず（今のテストのファイルは変えていない）、ライブラリの変更（`Log`・`ClipboardLog` を internal に、Common を足した）でそれらが触れる物も変わらない。足した 5 つの suite の本文と作る物を読み、照らす語が 0 件で、貼り付け板・通知センター・Share のサービス・画面に触れないことを確かめて `suites` に載せた（`ModalPresentationQueueTests` の 1 件は本物の環境で main の run loop にブロックを積むが、何も表示しない）。`treeHash` を取り直し（`1a591faa…`）、`auditedAt` 2026-11-30、`auditedBy` を `Claude (stage 1b C1 re-audit)` に、**`review` は null**（別のモデルのレビューは親が頼む。それまで `--where mac` の単体テストは 0 件）。仮のレビューを入れた表で 27 の suite が選ばれ問題 0。ランナーの自己テスト 213 件、成功（skip 8） |

### 1.4 2.0.0 の移行ガイドに書くこと（C1 の分）

| 変更 | 利用者がすること |
|---|---|
| `Log`（と Objective-C の `[Log d::]`）が公開でなくなった | 自分の `os.Logger` を使う。ライブラリのログは subsystem `com.jonghyunkim.nativetoolkit.MacLibrary` で絞れる |
| `ClipboardLog` が公開でなくなった | 使っていたら自分で伏せる（長さ・件数だけを出す） |
| `PresenterSelection`・`RequestBox`・`FailureDetail` が足された | C2 以降の新しい口で使う。今の口は変わらない |

### 1.5 後のコミットに送ること

- **Share に `.applicationModal` を渡したときの扱い**: 6.3.1 の表は `.applicationModal` を「Dialog とパネルの既定」とだけ書き、Share に渡されたときを決めていない。`PresenterResolver` は今、`.applicationModal` をいつも「解かない」で返す。Share の公開の口（付録 A）は `PresenterSelection` を受けるので、C3 の前に決める（案: Share では `keyOrMainWindow` と同じに解く / `noPresenter` にする）
- 設計書 6.1 の表に `Common/Presentation/PresenterSelection+AppKit.swift` を足す（設計書の直しは C7 の記録の時にまとめてよい）
- `RequestBoxOutcome` と機能のエラーの写し（`dismissedBySystem` → Dialog・Share の `cancelledBySystem`、`noPresenter`・`notForeground` → 各機能の case）は C2・C3 で各機能の表に書く

### 1.6 VM で確かめること（C1）

- 15 と 26 の VM で `MacLibrary` の scheme の単体テストを全部流し、0g の後の基準と比べる。差は足した 50 件（`MacLibraryTests/Common/` の 5 つの suite）だけで、全部通ること。特に、`ModalPresentationQueueTests/theRealEnvironmentRunsTheBlockLaterOnTheMainRunLoop`（テストのプロセスで main の run loop がブロックを走らせること）、`ReleaseWatchTests/freedOnABackgroundThreadDeliversOnMainOnce` と `RequestBoxTests` のスレッドのテスト（Swift 6 の実行時の隔離の検査で止まらないこと）
- サンプルはログの出し方だけを変えたので、UI テストの結果は 0g の後の基準と同じ見込み。全件を流すかは親が決める（流すなら差が 0 であること）

## 2. C2 Dialog（T4）

### 2.1 C1 の後に決まったこと（親、推奨案）

Share に `.applicationModal` を渡したときは、表示の前に `noPresenter`（C は Share の `SHOW_FAILED` 19）。`PresenterResolver` は `PresenterUse.share` の `.applicationModal` を `noPresenter` にし、`PresenterSelection` の DocC と設計書 6.3.1 の表に書いた（設計書 20.4 に記録。6.1 の表に `PresenterSelection+AppKit.swift` も足した）。テスト 1 件を足した（`PresenterResolverTests/applicationModalIsNoPresenterForSharing`）。

### 2.2 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `Dialog/Domain/`（AppKit を import しない） | `DialogError`（1301〜1308 の `errorCode`。`executionFailed` は `FailureDetail?`、`noPresenter`・`notForeground`・`cancelled`・`cancelledBySystem`・`invalidRequest` を足した。`invalidConfiguration` は文字列の値を保った（10.1 は値を変えると書いていない））、`DialogRequest`・`DialogAnswer`・`DialogStyle`・`DialogSuppression`（付録 A のとおり）、今の公開の型（`DialogButton`・`DialogResult`・`OpenDialogOptions`・`OpenDialogResult`・`SaveDialogResult`）を今の `MacDialogManager.swift` から移した（形は同じ）。`IconConfiguration` の値と検査を Domain に、画像を作る部分を `Presentation/IconConfiguration+AppKit.swift` に分けた | 8.1.1、10.1、付録 A |
| `DialogResult.helpButtonPressed` | deprecated にし、いつも `false`（`public let … = false`。init の引数は残して使わない）。stored のままなので、サンプルの結果の行の文字列（`DialogResult(… helpButtonPressed: false …)`）は変わらない | SW-8 |
| `IconConfiguration.from(json:)` | deprecated | SW-21 |
| `Dialog/Application/ShowDialogUseCase.swift` | 表示の前の検査（タイトル・ボタン・既定のボタン・アイコン）。保存のパネルも空のタイトルを断る（3.3） | 8.1.1、8.1.4 |
| `Dialog/Presentation/` | `DialogOptions`（AppKit の値を持つので Presentation。`onHelp` を足した）、`AlertPresenter`（要求ごとの `AlertHelpDelegate`。`NSObject` で main actor に隔離せず、`isolated deinit` なし）、`OpenPanelPresenter`・`SavePanelPresenter`、`DialogResponseMapper`（8.1.5 の表。ボタンの番号を丸めない）、`DialogPresentationItem`（`ModalPresentationQueue` の要素。表示元を解き、`runModal` の戻りを箱に入れる。箱が閉じていれば結果は捨てられる） | 8.1、SW-3〜SW-9 |
| `MacDialogManager.swift` | `show(_:presenter:requestBox:completion:)`、`async throws(DialogError)` 版、`nonisolated cancel(_:)`。今の 7 つの口は同じ芯の上で `.applicationModal`（SW-7）。`NSAlertDelegate` の準拠と `helpButtonHandler` を外した。ログは `os.Logger` で、タイトル・本文・パスを出さない | SW-2〜SW-9、SW-24 |
| `MacLibrary.docc/MacLibrary.md` | 新しい口の節と、開いている間も main キューが走ること | 3.3 |
| サンプル `DialogSampleView.swift` | ShowDialog の `onHelp` で `dialog.helpEvents`（`Help pressed: <n>`）を数える。新しい口の 3 つのボタン: `ShowQueuedDialogs`（2 つを続けて要求）、`ShowDialogThenCancel`（1 秒後に別のスレッドから `cancel`）、`ShowDialogWithTick`（0.5 秒後の main キューの仕事が開いている間に結果を出す） | 13.2 |
| UI テスト | `testD5` を DH1 に変えた（ヘルプは `dialog.helpEvents` が 1 になり結果は増えず、`OK` で結果が 1 回）。`testD18`〜`testD20` を足した（続けて 2 つが順に開く、取り消しで 1305 が 1 回来て閉じる、開いている間に main キューが走る）。`testD17` はパネルの 5 つのボタンだけを回す（`DialogButton.panelButtons`）。識別子の一覧に `dialog.helpEvents` と 3 つのボタンを足した。`DeviceRequirements.json` に 3 件を足した（カテゴリなし） | 13.2、13.3 |
| `scripts/mac/tests/test_mac_ui_runner.py` | サンプルのボタンの数の期待値 43 → 46 | - |

**変えた今のテストの期待値と理由（DoD）**: `testD5` はヘルプで完了が来なくなった（SW-8）ので DH1 に。`testD17` は新しいボタンがパネルでないため。D1〜D4・D6・D16 の結果の行は同じ。

### 2.3 足したテスト

単体テスト 32 件: `DialogResponseMapperTests` 7（8.1.5 の全行と MM-4 の値）、`DialogPresentationItemTests` 8（window の無いアプリで `.applicationModal` が出る、`foreground`・`keyOrMainWindow` は作らずに失敗、閉じた箱は作らない、`cancelledBySystem` と知らない値、取り消しの後に戻ったボタンは捨てられ完了は 1 回、列を通した (b) の取り消しと次の要求、`endPresentation` はモーダルの外で何もしない、箱の閉じ方ごとのエラー）、`ShowDialogUseCaseTests` 8（検査、番号、`DialogOptions` の変換、`helpButtonPressed` がいつも偽、help delegate を main 以外で作って手放す）、`MacDialogManagerRequestTests` 5（使用中の箱は `invalidRequest`、検査の失敗は非同期に 1 回、`async` 版が投げる、要求の前の取り消しは 1 回で列に入らない、1.x の保存のパネルの空のタイトル）、`AlertHelpDelegateTests` 3（`NSAlert` を作るので `notListed`）、`PresenterResolverTests` +1。UI テスト 3 件（D18〜D20）と D5 の書き換え。

13.1 の「今の 7 つの口が `.applicationModal` を使うこと」は、口のコードが `presenter: .applicationModal` を直に渡す形で、単体テストでは見ていない（表示まで進むため）。UI テストの D1〜D17 が window を探さずに出ることで見る。

### 2.4 確かめたこと（この Mac ではビルドだけ）

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、Xcode 26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `MacLibrary-after-1b-c2.swiftinterface`、差は `2026-11-30-stage1b-c2.diff`。設計どおり: `DialogError` の case と `errorCode`、`DialogRequest`・`DialogAnswer`・`DialogStyle`・`DialogSuppression`、`show` 2 つと `cancel`、`DialogOptions.onHelp`、`helpButtonPressed` と `from(json:)` の deprecated、`MacDialogManager` の `NSAlertDelegate` の準拠が消えた。ほかは型の置き場が変わっただけ（宣言は同じ）。26.3 と 26.6 で型検査が通った |
| 監査表（U-29） | 足した 5 つの suite を読み、4 つを `suites`、`AlertHelpDelegateTests`（`NSAlert` を作る）を `notListed` に。照らす語は 0 件。今の `MacDialogManagerTests` は早い失敗だけで、新しい実装でも列に入らない（理由の文のまま）。`treeHash` を取り直し（`7b036ee3…`）、`review` は null。仮のレビューで 31 の suite が選ばれ問題 0 |
| ランナーの自己テスト | 213 件のうち 2 件が落ちる。どちらも C2 で UI テストを足したことによるもので、ここでは直さない: (1) `Enumeration.test_the_real_enumeration_matches_the_declarations`: `fixtures/enumeration.json` は VM の実際の列挙で、D18〜D20 が無い（VM で列挙を取り直す）。(2) `SourceRules.test_the_real_folder_passes`: 信頼する部分の `Support/SampleApp.swift` を変えた（`DialogButton` の 3 つ、`panelButtons`、識別子の一覧、`dialogHelpEvents()`）ので、固定したハッシュと違う。ランナーの決まりで、別のモデルのレビューの後に `hashes` で取り直す |
| `check-sources` | 通った |

### 2.5 VM で確かめること（C2）

- 単体テスト: 足した 32 件（`AlertHelpDelegateTests` を含む）と今の全件が 15・26 で通ること
- UI テスト: Dialog の D1〜D20 と識別子の一覧（I1a）を 15・26 で。特に D5（DH1）、D18〜D20（A' の続けて 2 つ・取り消し・開いている間の main キュー）、D7〜D17 のパネルが A' の入り方でも今と同じに出ること。その前に、SampleApp.swift のレビューとハッシュの固定、列挙の取り直しが要る
- MM-1（全画面・別の Space・複数の画面）: A' のアラートとパネルが今と同じに出ること。`.foreground` は別の Space だけに window があれば `notForeground`（6.3.1）。MM-2〜MM-4 は 1b の前に済んだ

### 2.6 UI テストのレビュー v1（Codex、`scratchpad` の `review/c2-support-codex-v1.md`）の直し

A 2（どちらも致命的）、B 1。Support の変更（押す前の確かめ）には穴が無いとされた。

| 指摘 | 直したこと | 偽の実装で落ちる理由 |
|---|---|---|
| A-1（D20 は表示の前の tick でも通る） | サンプルの tick を、要求の時点から 0.5 秒の固定の仕事から、main キューで 0.1 秒ごとに「`NSApp.modalWindow` の `contentView` にこのアラートの題（`NSTextField`）があるか」を見る仕事に変えた。見えたときだけ成功（`tick: during the dialog`）。完了の後に走った確かめは失敗（`tick: not during the dialog`）、10 秒見えなければ失敗。D20 は成功の全文を求める | main を塞ぐ実装では、開いている間は確かめが走らず、結果が出ないまま `waitForNextResult` が時間切れになる（`OK` はその後でしか押さない）。閉じた後に走れば失敗の文になる。表示の前に走った確かめは何も出さずに続けるので、表示の前の tick で通ることはない |
| A-2（D19 は閉じた時の遅い 2 回目の完了を見逃す） | `waitGone()` の後に、番号が `before + 1` のままであることと、2 秒の間増えないことを足した（取り消しの直後の 2 秒の見張りは残した） | 閉じるときに 2 回目の完了を出す実装は、閉じた後の番号が `before + 2` になるか、その後の 2 秒で増える |
| B-1（SW-4 (c) を見ていない） | D21 とサンプルの `ShowDialogUnderHostAlert` を足した。ライブラリのアラートがモーダルの window になったら、サンプル（ホスト）が自分の `NSAlert` を上に開き、0.5 秒後に別のスレッドからライブラリの要求を取り消し、自分のアラートを開いてから 5 秒後に `stopModal` で閉じる。完了の文に「その時点でホストのアラートがモーダルの window か」を入れ、ホストが閉じたら `host closed`、ライブラリのアラートが消えたら `ours closed`（5 秒で消えなければ失敗）を出す。D21 は、アラートが 2 つ見えること、`error: 1305, host open: true` が 1 回で、その後 2 秒増えず 2 つとも残ること、`host closed`、`ours closed`、すべて消えた後に番号が `before + 3` で 2 秒増えないことを見る | ホストのアラートを閉じてしまう実装（一番内側を `abortModal`）は、`host closed` が取り消しの直後に来るので 2 秒の見張りで落ちる。自分を閉じない実装は `ours still open` で落ちる。取り消しの完了がホストの後になる実装は `host open: false` で落ちる。完了が 2 回の実装は番号で落ちる |

- 偽の実装を当てて確かめること: UI テストと `SupportRuleTests` は UI テストの bundle の中で、この Mac では流さない決まりなので、当てていない。上の表の理由は、サンプルとテストのコードを読んだ上での静的な推論。VM で確かめるなら、ライブラリの `ModalPresentationQueue.performOnMainRunLoop` を `DispatchQueue.main.async` に戻した木（main を塞ぐ）で D20 が、`cancel` の (c) を `abortModal` にした木で D21 が落ちることを見るのがよい（親が決める）
- 変えたファイル: `DialogSampleView.swift`（tick の確かめ、`ShowDialogUnderHostAlert`、`SampleDialogState`）、`DialogUITests.swift`（D19・D20・D21、`waitForAlertCount`）、信頼する部分の `Support/SampleApp.swift`（`DialogButton.showDialogUnderHostAlert` の 1 行）、`DeviceRequirements.json`（D21）、`scripts/mac/tests/test_mac_ui_runner.py`（ボタンの数 46 → 47）
- 確かめ: サンプルの scheme を 26.6 と 26.3、ふつうと whole-module で組んで 4 回ともエラー 0・警告 0。`check-sources` は通った。ランナーの自己テストは 2.4 と同じ 2 件だけが落ちる（列挙の fixture と、信頼する部分のハッシュ）。ライブラリの木は変えていないので、監査表の `treeHash` はそのまま

### 2.7 UI テストの確かめ v2（Codex、`review/c2-support-codex-v2.md`）の直し

D19・D20 と `SampleApp.swift` の 1 行は問題なし。D21 に A 1（致命的）・B 1。

| 指摘 | 直したこと |
|---|---|
| A-1（ホストが予定外に閉じても通る） | ホストを閉じるタイマーは、`NSApp.modalWindow` がホストの window と同じときだけ「閉じ始めた」印（`SampleDialogState.hostCloseStarted`）を立ててから `stopModal` する（違えば閉じずにログだけ）。`host.runModal()` が戻ったときに印が無ければ `host closed unexpectedly`（失敗）を出し、`host closed` は出さない。取り消しがホストを閉じる実装は、いつ閉じても印が無いので落ちる |
| B-1（上書きされる結果の欄で中間の `host closed` を読み逃す） | 2 件目以降を最新の欄で 1 件ずつ待つのをやめ、番号が `before + 3` になるまで待ってから、番号つきの履歴（`dialog.resultHistory`、3 件を保つ）の全文で 3 件の中身と順（取り消し → `host closed` → `ours closed`）を確かめる。固定の待ちは延ばしていない |

サンプルの scheme を 26.6 と 26.3、ふつうと whole-module で組んで 4 回ともエラー 0・警告 0。`check-sources` は通った。ランナーの自己テストは前と同じ 2 件だけが落ちる。

### 2.8 UI テストの確かめ v3（Codex、`review/c2-support-codex-v3.md`）の直し

A 1（致命的）: D21 は、取り消しが自分のアラートだけを先に消す実装を見逃す（`ours closed` はホストが戻った後に初めて記録されるので、履歴の順は消えた順の証拠にならない）。直し: サンプルは、自分のアラートを初めてモーダルの window として見たときにその window を持っておき（`SampleDialogState.oursWindow`）、ホストを閉じるタイマーが「閉じ始めた」印を立てる直前に、その window がまだ見えていて（`isVisible`）自分の題を持っていることを確かめる。そうでなければ `oursClosedEarly` を立て、ホストが戻った後に `ours closed early`（失敗）を出して `host closed` も `ours closed` も出さない。D21 の履歴の全文の照合で落ちる。サンプルの scheme を 26.6 と 26.3、ふつうと whole-module で組んで 4 回ともエラー 0・警告 0。`check-sources` は通った。

### 2.9 信頼する部分のハッシュの固定し直し

`Support/SampleApp.swift` の C2 の変更（`DialogButton` の 4 つと `panelButtons`、識別子の一覧の `dialog.helpEvents`、`dialogHelpEvents()`）は、Codex のレビュー v1〜v3（`review/c2-support-codex-v1.md`〜`v3.md`。押す前の確かめに穴が無いこと）を通った。親の指示で、`scripts/mac/mac_ui_runner.py` の `TRUSTED_FILES` の `Support/SampleApp.swift` を `hashes` の今の値（`6f518341…`）に固定し直した。ほかの信頼する部分と凍結したファイルは変わっていない。ランナーの自己テスト 213 件は、`Enumeration.test_the_real_enumeration_matches_the_declarations`（`fixtures/enumeration.json` に D18〜D21 が無い。VM で列挙を取り直す）の 1 件を除いて通った（skip 8）。`check-sources` も通った。

## 3. C3 Share（T5）

### 3.1 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `ShareError` | `presentationFailed(Error)` → `presentationFailed(FailureDetail)`。`unknown(Error)`（1499）を消した（ライブラリの中で作る所が無く、使っていたのは `ShareErrorTests` だけ）。`invalidItem`（1409。C の受け口が読めない要素に使う）、`notForeground`（1410）、`noPresenter`（1411）、`cancelledBySystem`（1412）を足した。`errorMessage` は system の `localizedDescription` を含めず domain と code だけ。ログ用の `logName` | 10.1、SW-12 |
| `Share/Presentation/ShareAnchor.swift`（public） | `.presenter`・`.view(_:rect:)`（付録 A のとおり） | SW-10 |
| `Share/Presentation/ShareAnchorResolver.swift` | 表示元と基点を解く。`.presenter` は `PresenterResolver`（`.share`）で選んだ window の `contentView`。`.view` は view の window を確かめる（`.foreground` なら前面の条件も）。`.applicationModal` はどちらの基点でも `noPresenter`（20.4）。view が `nil` なら `noAnchorView`（今の case。「基点の view が無い」の意味） | 6.3.1、SW-10 |
| `PresenterResolver.resolve(window:requiringForeground:for:)` | 呼ぶ側が渡した window を 6.3.1 の条件で確かめる（基点の view の window 用） | 6.3.1 |
| `SharePickerPresenter` | 要求ごとの番号と段階（`choosing` → `performing`）と要求ごとの `RequestBox`。`delegateFor` で `performing` にし、サービスに `ReleaseWatch` を付ける（サービスは弱く、番号（`ObjectIdentifier`）だけを持つ）。サービスが結果なしに解放されたら `cancelledBySystem`。選んだ後のピッカーの解放では終えない。今の要求に属さないピッカーとサービスの delegate は捨てる。名指しのサービスは初めから `performing`。`didFailToShare` の system の失敗は `FailureDetail` に。nonisolated の delegate の中では AppKit の object を main actor の closure に捕まえない（番号だけを渡し、見張りは nonisolated で付ける） | SW-12、8.2、6.2 |
| `ReleaseWatch.attach(to:)` | `@MainActor` を外した（関連オブジェクトを付けるだけ。ピッカーの delegate は nonisolated から呼ぶ） | 6.3.4 |
| `Share/Presentation/SharePresentationItem.swift` | `ModalPresentationQueue` の `.share` の要素。始まりから共有の完了まで枠を持つ（その間の Dialog は待つ） | SW-13 |
| `MacShareManager` | `share(content:presenter:anchor:completion:)` と `async throws(ShareError)` 版。今のピッカーの口（`share(content:completion:)`、`share(content:) async throws`）も同じ列を通し、`.keyOrMainWindow`・`.presenter` で、`noPresenter` は今と同じ `noAnchorView` に戻す（`ShareError.legacy`）。2 つ目は `alreadyInProgress` で 1 回。名指しのサービスの口は列に入れない（今のまま。基点を持たない）。テスト用の `init(repository:)` は自分の列を持ち、ピッカーは repository の `presentPicker(content:)` を呼ぶ。ログは `os.Logger`（content は件数だけ） | SW-11、SW-13、SW-24 |
| `ShareRepositoryImpl` | 内部の `presentPicker(content:presenter:anchor:)`（基点を解いてから変換と表示）。公開の `presentPicker(content:)` はその 1.x の形。Data の層は AppKit を import しなくなった | 8.2 |
| `ShareUseCases`・`ShareItemConverter` | ログを `os.Logger` に | SW-24 |
| サンプル `ShareSampleView.swift` | 新しい節 `share.section.api2` と 3 つのボタン: `ShareAnchoredToView`（`.view` と矩形）、`ShareTwiceAtOnce`（2 つを同時に。2 つの完了がそろってから数で 1 つの結果を出す。順に頼らない）、`ShareAfterDialog`（ライブラリのアラートとピッカーを同時に要求） | 13.2 |
| UI テスト | `testS18`〜`testS20`（`.view` の基点、同時の 2 つでピッカーは 1 つで結果は「取り消し 1・1408 が 1」、アラートの間はピッカーが出ずに `OK` の後に出る）。`DeviceRequirements.json` に 3 件（`sharepicker`）。信頼する部分の `Support/SampleApp.swift`: `ShareButton` に 3 つの case と、識別子の一覧の Share の節に `api2` | 13.2 |
| `scripts/mac/tests/test_mac_ui_runner.py` | サンプルのボタンの数 47 → 50 | - |

### 3.2 足したテスト

単体テスト: `ShareRequestTests` 5（同時の 2 つの完了がそれぞれ 1 回で順は見ない（MM-5）・ピッカーは 1 つ、終わった後の次は受ける、空の content は表示せず 1 回、1.x の `async` も列を通る、箱の閉じ方ごとのエラー）、`ShareServiceWatchTests` 6（サービスが結果なしに解放されると `cancelledBySystem`、結果の後の解放は何も変えない、利用者の取り消しと system の失敗、前の要求のサービスの遅い callback は捨てる、基点の失敗の写し、main 以外で手放す。本物の `NSSharingService` と `NSView` を作るので `notListed`）、`ShareErrorTests` +4（新しい番号、`presentationFailed` の文、ログの名前、1.x の写し）−1（`unknown`）。UI テスト 3 件（S18〜S20）。

### 3.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `MacLibrary-after-1b-c3.swiftinterface`、差は `2026-11-30-stage1b-c3.diff`。`ShareError` の case の変更、`ShareAnchor`、`share` の 2 つの口だけで、付録 A と 10.1 のとおり。26.3 と 26.6 で型検査が通った |
| 監査表 | `ShareRequestTests` を `suites` に、`ShareServiceWatchTests` を `notListed` に。`MacShareManagerTests` と `ShareErrorTests` の理由を今の中身に合わせて直した（列を通るが mock だけ、`FailureDetail`）。`treeHash` を取り直し（`1f3077a3…`）、`review` は null。仮のレビューで 32 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通った。自己テストは 2 件落ちる: 列挙の fixture（S18〜S20 が無い。VM で取り直す）と、信頼する部分の `SampleApp.swift` のハッシュ（別のモデルのレビューの後に固定し直す） |

### 3.4 VM で確かめること（C3）

- 単体テストの全件（特に `ShareServiceWatchTests`: 本物のサービスの object の解放で `cancelledBySystem` が 1 回来ること、`ShareRequestTests` の同時の 2 つ）
- UI テストの Share の S1〜S20 と I1c。今のピッカーの口が列を通る形（run loop のブロックの後の `Task`）でも、S1〜S17 が今と同じに通ること（mouseDown の外から `show` しても出ること）
- MM-6（delegate を呼ばないサービスがあるか。選んだ後のピッカーの解放、正常な結果の直後の解放、古い要求の遅い delegate、名指しのサービス、結果も解放も来ない経路）。結果で SW-12 の保証の範囲を書く
- MM-11（Dialog の間の Share、Share の間の Dialog、混ざった順）は S20 と D18 の形で一部を見る

### 3.5 UI テストのレビュー v1（Codex、`review/c3-share-codex-v1.md`）の直し

A 4（どれも致命的）。Support の押す前の確かめと S20 の流れには穴が無いとされた。固定の待ちは延ばしていない。

| 指摘 | 直したこと |
|---|---|
| A-1（S18 は基点を捨てる実装でも通る） | サンプルの 2.0.0 の節に、左右に離れた 2 つの基点の view（`share.anchor.left`・`share.anchor.right`。`NSView` を accessibility の要素にして識別子を付けた）を置き、`ShareAnchoredToView`・`ShareAnchoredToRightView` はそれぞれの view の右半分を矩形にして共有する。S18（`testS18_shareAnchoredToViewFollowsTheAnchor` に改名）は、Support の読むだけの口（`SampleApp.anchorFrame(_:)`、`SharePicker.frame()`）で、ピッカーの中心が矩形の中心に、view の左半分の中心やもう 1 つの基点より近いこと、基点の上か下に 30 pt 以内で接すること、矩形の中心の x がピッカーの幅の内にあることを、2 つの基点で確かめ、2 つのピッカーの中心が基点の左右の順についてくることを見る。既定の `.presenter`（window の content view）や view の全体（矩形を捨てる）、別の view では落ちる |
| A-2（S19 は要求ごとの回数を失う） | サンプルは、すべての完了を到着の番号と要求の番号つきで `share.requestLog`（`c<n> r<request> <result>` を ` / ` でつなぐ。3 件目以降も残る）に書き、結果の欄にも 1 件ずつ出す。S19 は、Escape の後に完了の番号が 1, 2 のちょうど 2 件、要求 1 と 2 がそれぞれ 1 回、結果の組が取り消し 1・1408 が 1 であることと、その後 2 秒、結果の番号（`before + 2`）と記録が変わらないことを見る。到着の順には頼らない |
| A-3（表示の間の早すぎる完了を受け入れる） | ピッカーが見えたら 1 秒の間と Escape の直前に「まだ完了していない」ことを確かめる（S18・S20: 結果の番号が変わらない。S19: 記録は 1408 の 1 件まで）。S20 は `OK` の後の結果からピッカーが開いている間も |
| A-4（S19 の遅い 2 つ目のピッカー） | 表示の間の 1 秒はピッカーの数がいつも 1、完了の後の 2 秒の静かな区間ではピッカーが 0 で、結果と記録も変わらないことを同じ区間で見る（S18〜S20 の共通の helper） |

- Support の変更（信頼する部分。Codex の確かめの後にハッシュを固定し直す）: `SampleApp.swift` に `ShareButton.shareAnchoredToRightView`、識別子の一覧の Share に `share.anchor.left`・`share.anchor.right`・`share.requestLog`、読むだけの `anchorFrame(_:)`（基点の識別子は Support の `ShareAnchorView` に置いた。テストのファイルに識別子の文字列を書かない決まり）と `shareRequestLog()`。`SharePicker.swift` に読むだけの `frame()`
- そのほか: `DeviceRequirements.json` の S18 の名前、ランナーの自己テストのボタンの数 50 → 51
- 位置の比べ方は、画面の端でピッカーがずれても成り立つよう「どちらに近いか」と「接しているか」で見る。VM の画面で 2 つの基点の距離がピッカーの幅より小さいと 2 つ目の比べ（もう 1 つの基点より近い）は弱くなるが、左右の順は残る
- 確かめ: サンプルの scheme を 26.6 と 26.3、ふつうと whole-module で組んで 4 回ともエラー 0・警告 0。`check-sources` は通った（はじめはテストのファイルに基点の識別子の文字列を書いて落ちたので、Support の `ShareAnchorView` に移した）。ランナーの自己テストは 3 件落ちる: 列挙の fixture、信頼する部分のハッシュ（`SampleApp.swift` と `SharePicker.swift`）、それに伴う `test_breaking_the_trusted_part`（壊した写しで `SampleApp.swift` だけが変わったと見る試験が、固定の外れた `SharePicker.swift` も数える）。後の 2 件はハッシュを固定し直せば通る

### 3.6 UI テストの確かめ v2（Codex、`review/c3-share-codex-v2.md`）の直し

前回の A-2・A-4 は直り、A-1・A-3 に残りがあるとされた（A 2、どちらも致命的）。Support の口と VM の境界は問題なし。

| 指摘 | 直したこと |
|---|---|
| A-1（S18 の「上か下」は基点に重なる位置も通す） | 共通の `expectNextTo` にした。ピッカーの中央が基点の中央より下なら下、上なら上に接しているとし、その辺との距離が -6 pt（矢印が辺に少し重なる分）以上 30 pt 以下であることを見る。基点を覆う配置は距離が大きく負になって落ちる。矩形の中心の x がピッカーの幅の内にあることも同じ helper で見る |
| A-2（S19 は 1408 を返した要求が表示されていない方か分からない） | サンプルは要求 1 を左の基点、要求 2 を右の基点に付けて要求する。S19 はピッカーの位置（どちらの基点に近いか）で表示された要求を決め、その基点に接していることを `expectNextTo` で確かめる。開いている間は表示された要求の完了を禁じ、ほかの要求の 1408 だけを許す。Escape の後は、表示された要求が取り消し 1 回、ほかの要求が 1408 の 1 回であることを照らす。受け付けの順と完了の届く順には頼らない |

変えたのは `ShareSampleView.swift`（`ShareTwiceAtOnce` の基点）と `ShareUITests.swift` だけで、Support は変えていない。

### 3.7 Codex の確かめの終わりと、信頼する部分のハッシュの固定し直し

C3 の UI テストと Support の変更は、Codex のレビュー v1（A 4）、確かめ v2（A 2）、確かめ v3（A 0・B 0・C 0）を通った（`review/c3-share-codex-v1.md`〜`v3.md`。押す前の確かめと VM の境界に穴が無いことも v1〜v3 で確かめられた）。親の指示で、`scripts/mac/mac_ui_runner.py` の `TRUSTED_FILES` の `Support/SampleApp.swift`（`736a1bea…`）と `Support/SharePicker.swift`（`40668448…`）を `hashes` の今の値に固定し直した。ほかの信頼する部分と凍結したファイルは変わっていない。ランナーの自己テスト 213 件は、`Enumeration.test_the_real_enumeration_matches_the_declarations`（`fixtures/enumeration.json` に D18〜D21 と S18〜S20 が無い。VM で列挙を取り直す）の 1 件を除いて通った（skip 8）。`check-sources` も通った。

## C1・C2 の VM（2026-11-29 夜。途中）

- **19:40 の 26 の全件の回**: 作業ツリーを渡した回（`[vm] handed over 220 files of mac/`、19:40 ごろ）で、C2 の途中の変更が混ざっている見込みのため、C1 の確かめに使わない。単体テストの段で止めたので、ランナーが記録する `mac/` の木のハッシュは出ていない（回のフォルダーも残っていない）
- **C1（`5f4e33b0` の `git archive`）の単体テスト、26 の VM**: `MacLibrary` のスキームを `xcodebuild test` で流したところ、約 1 分で 414 件の結果が出た後、**`RequestBoxTests/concurrentClosesLeaveExactlyOneWinner` で 47 分止まった**（`sample` で、4 つのスレッドが `RequestBoxTests.swift:139` の `while arrived.load(...) < threads {}` を回り続け、テストの本体は 137 行の `DispatchQueue.concurrentPerform` の中）。VM の CPU は 4 つ（15・26 とも `hw.ncpu=4`）で、`concurrentPerform(iterations: 8)` が 4 つのスレッドでしか回らないと、8 つが揃うのを待つ回り待ちが終わらない。テストの書き方の不備で、ライブラリの不具合ではない（HEAD `c97ed1f6` でも同じ書き方）。回は止めた

## 4. C4 Clipboard（T6）

### 4.1 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `ClipboardRepositoryImpl.detectionError(from:)` | `NSCocoaErrorDomain` 67587（1a-11 で測った拒否の値。`detectValues` の拒否と、確認なしの `detectMetadata`）を `detectionDenied` に写す。`NSUserCancelledError` も拒否のまま。テストのために internal の static にした | 8.6、1a-11 |
| `MacClipboardManager` の `requestBox:` の口 | `detectPatterns`・`detectValues`・`detectMetadata` の `async throws` 版と callback 版、`nonisolated cancelLoad(_:)`（付録 A のとおり）。箱が最初に閉じた 1 回で完了し、取り消しの後の system の答えは捨てる。取り消しの後に始まる前なら system を呼ばない。使用中の箱は今の case の `invalidConfiguration`（`ClipboardError` は 10.1 で「今のまま」なので、`invalidRequest` を足さなかった） | SW-15、8.6 |
| `Clipboard/Presentation/ClipboardChangeHub.swift`（public） | `ClipboardChangeHub`（`add`・`remove`）と `ClipboardObservation`。scope ごとに 1 つの監視、間隔は登録の最小、最後の登録で止める、受け手は登録の順。`MacClipboardManager.changes` で取る。今の `startObserving` は hub の 1 つの枠（呼ぶたびにその枠だけを替え、新しい登録が失敗したら前の枠はそのまま）、`stopObserving` はその枠だけを外す | SW-16 |
| DocC（`MacClipboardManager` の「保証しないこと」） | `detectMetadata` が確認なしに拒否と同じ値を返すこと、通常の読み出しの拒否は空と見分けられないこと、確認の間も main は止まらず `requestBox:` の口と `cancelLoad` で待つのをやめられること | 8.6、第 1 部 5.15 |
| Clipboard のログ（29 ファイル、117 か所） | `Log.d` / `Log.e` を、ファイルの `os.Logger`（category は型名。1 つのファイルに型が複数あれば型ごと）に置き換えた。補間はすべて `privacy: .public` で、中身は今の `ClipboardLog` の形・長さ・hash（本文・名前は出さない）。`ClipboardLog` は伏せ方の helper として残した（機械で置き換え、閉じ括弧の中で property を読む 8 か所に `self.` を足した） | SW-24、8.7 |
| ログの監査 | `ClipboardLogAuditTests` を `Common/LibraryLogAuditTests.swift`（suite も `LibraryLogAuditTests`）に移して広げた。Clipboard・Common・Dialog・Share の `os.Logger` と `Log` の呼び出しを読み、補間ごとに `privacy:` があること、`.public` は件数・真偽値・`logName`・`ClipboardLog`・短い名の一覧だけ、`.private` は出さない値（タイトル・本文・内容・パス・返信など）でないことを照らす。規則そのものの試験と、根ごとに値が見つかることと下限（74 ファイル・347 の値に対し 70・330）も見る。通知は C5・C6 で加える。同じ規則を Python で書いて今のソースに当て、違反 0 を確かめた（テストは流していない） | SW-24、8.7 |
| `agent-rules/coding-rules/mac.md` | 「確かめ」の行を `LibraryLogAuditTests` に | - |
| `MacLibraryExampleTests/ClipboardSampleTests.swift`（VM で落ちた `theSampleNeverLogsTheCallerSuppliedName` の直し） | ログの呼び出しを数える所（`logCalls`）が `Log.` だけを探していたので、C1 の後のサンプルの形（`logger.debug(...)`、`viewModelLogger.error(...)`）も呼び出しとして拾うようにした。呼び出しの文から名前と名前を運ぶ値が無いことを照らす目的と、Clipboard の画面から 5 つ以上を求める下限はそのまま（今は 11） | 親の指示 |

**サンプルと UI テスト**: C4 では変えていない（Clipboard の UI テストは確認の画面に頼るものが多く、新しい口の場面は設計書 13.2 の見込みに無い）。Support は変えていない。

### 4.2 足したテスト

`ClipboardCancellableDetectionTests` 7（取り消さなければ答えが 1 回、待っている間の取り消しはすぐ `cancelled` で後の答えは捨てる、別のスレッドからの取り消し、始まる前の取り消しは system を呼ばない、使用中の箱は 2 つ目だけが失敗、失敗はそのまま、67587 と `NSUserCancelledError` は拒否でほかは失敗）、`ClipboardChangeHubTests` 5（間隔は最小で最後に止まる、登録の順に受け外したら止まる、配っている間に外した登録は呼ばない、間違った間隔と読めない scope は何も登録しない、`startObserving` は 1 つの枠で `stopObserving` はそれだけを外す）、`LibraryLogAuditTests` 4（`ClipboardLogAuditTests` の 3 件を移し、規則の試験 1 件を足した）。`MockClipboardRepository` に、検出を待たせる門と呼んだ数を足した。

### 4.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0。途中で作業ツリーの `RequestBoxTests.swift` に別の作業の未コミットの変更があり（`DispatchGroup.wait` が非同期の文脈で組めなかった）、そのファイルだけ HEAD の版にした写しで組んだ。その後その変更は作業ツリーから無くなった |
| swiftinterface | `MacLibrary-after-1b-c4.swiftinterface`、差は `2026-11-30-stage1b-c4.diff`。`changes`、`requestBox:` の 6 つの口、`cancelLoad`、`ClipboardChangeHub`、`ClipboardObservation` だけで、付録 A のとおり。26.3 と 26.6 で型検査が通った |
| 監査表 | `ClipboardLogAuditTests` を外し、`LibraryLogAuditTests`・`ClipboardCancellableDetectionTests`・`ClipboardChangeHubTests` を `suites` に（後のものは scope の値 `.general` 23 か所を理由つきで許す）。`MockClipboardRepository` の語は変わらない。`treeHash` を取り直し（`9a4b659d…`）、`review` は null。仮のレビューで 34 の suite が選ばれ問題 0 |
| ランナーの自己テスト | 2 件落ちる: 列挙の fixture（UI の D18〜D21・S18〜S20）と、`Audit.test_the_repository_table_is_bound_to_the_tree`（単体テストの列挙の fixture `xcresult-unit-tests.json` に `ClipboardLogAuditTests` が残っている）。どちらも VM で列挙を取り直せば直る |

### 4.4 VM で確かめること（C4）

- 単体テストの全件。特に `LibraryLogAuditTests`（Python で照らした規則が Swift でも違反 0 か）、`ClipboardCancellableDetectionTests`、`ClipboardChangeHubTests`、サンプルの `ClipboardSampleTests/theSampleNeverLogsTheCallerSuppliedName`
- 基準との差: `ClipboardLogAuditTests` の 3 件が `LibraryLogAuditTests` に名を変えた（増減の理由）
- 1a-11 の場面で、`detectValues` の拒否が `detectionDenied`（1514）になること（以前は `detectionFailed`）。Clipboard の UI テストの全件

## 5. C5 通知の delegate とイベント（T7）

### 5.1 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `Notification/Presentation/Delegate/`（internal） | iOS の `NotificationDelegateRouter`・`NotificationDelegateProxy`・`NotificationDelegateInstaller`・`CompletionOnce` を写した。UIKit の所の置き換え: `UIApplication.didBecomeActiveNotification` → `NSApplication.didBecomeActiveNotification`、`applicationState` と前面の絞り込み（iOS の H2-1）は写さない（macOS は後ろのアクションでも起動する。SW-18）。起動のきっかけは、初めて入れた時点の `NSRunningApplication.current.isFinishedLaunching` が偽ならプロセスの最初の応答（転送したものも 1 番目を使う）で、最初の `didBecomeActive` より前に来て、ライブラリが扱い、循環でないもの。真なら分類しない（配送は続ける）。入れ直しは分類を変えない。willPresent のライブラリの表示の選択肢は 1.x と同じ `[.list, .banner, .sound, .badge]`。userInfo は `[String: String]` にし、文字列でない値と印を外す（数だけをログに） | SW-17、SW-18、SW-20、8.3 |
| `Notification/Presentation/Events/`（hub は public） | `NotificationEventHub`（`add` は `throws(NotificationDomainError)`、`remove`。受け手が 0 の間は 32 件を保ち、最初の `add` の中で渡す）、`NotificationEventRegistration`、ライブラリの受け口 `LibraryNotificationEventSink`（hub と deprecated の受け手に配る。deprecated の受け手の JSON は文字列の値だけで、印を含まない） | SW-19、付録 A |
| `Notification/Domain/Model/` | `NotificationEvent`・`NotificationResponseEvent`（付録 A のとおり、`categoryIdentifier` は無い）・`NotificationInstallResult`（public）、`NotificationMarker`（internal。キー `com.jonghyunkim.nativetoolkit`、値 `"1"`） | 8.3.3、付録 A |
| `NotificationDomainError` | `delegateNotInstalled`（1006）を足した（hub の `add` と `launchResponse()` が要る。ほかの case の変更は C6） | 10.1 |
| `NotificationRepositoryImpl` | 表示・予約・更新の要求に印を付ける。利用者の userInfo に印のキーがあるときの拒否（`invalidUserInfo`）は C6（iOS と同じ分け方） | 8.3.3 |
| `MacNotificationManager` | `installDelegate()`（`@MainActor`。bundle id の無いプロセスでは通知センターに触れず `unavailable`）、`events`、`launchResponse()`。`setup()` は deprecated で `installDelegate()` を呼ぶ（main 以外からは main キューで）。`onActionReceived`・`onTextInputActionReceived` と 2 つの setter は deprecated（hub と別に今の形で呼ぶ）。manager の `UNUserNotificationCenterDelegate` への準拠を外した。DocC に、起動のきっかけを分類するのは `main` か `applicationWillFinishLaunching` までに入れたときだけ、と書いた | SW-17〜SW-19、3.3 |
| サンプル | `MacLibraryExampleApp.init` で `setup()` と deprecated の受け手をやめ、`installDelegate()` と `events.add` にした（受け手は今と同じ `NotificationEventLog.record`。結果の行と `notification.lastEvent` の形は同じ）。新しい欄 `notification.lastEventLaunch`（`#<n> isLaunchResponse=<true|false>`、最初の前は `-`） | 13.2 |
| UI テスト | NC1〜NC3（コールドスタート）で `#1 isLaunchResponse=true`、N21〜N24 の共通の確かめ（`assertEvent`）で `#1 isLaunchResponse=false` を見る（N20 はイベントが来ないことを見る試験で、欄は `-`）。信頼する部分の `Support/SampleApp.swift`: 識別子の一覧に `notification.lastEventLaunch`、読むだけの `lastEventLaunch()` | 13.2 |
| `MacNotificationManagerTests` | deprecated の受け手のテスト 1 件に `@available(*, deprecated)` を付けた（警告 0 のため。中身は同じ） | - |

**決めたこと（設計に細かく書いていない所）**: (1) `installDelegate()` に `@discardableResult` を付けなかった（付録 A のとおり。サンプルは結果をログに出す）。(2) iOS の dismiss の除外（`UNNotificationDismissActionIdentifier` は起動のきっかけにしない）も写さず、すべての応答を同じに扱った（SW-18 の「iOS の絞り込みは写さない」）。(3) ログで通知の identifier とアクションの identifier は `.private` か長さだけ（mac.md の「利用者の値」）。

### 5.2 足したテスト

`Notification/Delegate/` に 37 件（パラメータつきの試験は 3 本）: 1a の表（3 つのメソッド × 前の delegate の 7 つの振る舞い × 5 種類の通知。iOS の写し）、循環の防止（iOS の写しから前面のものを除いた）、起動のきっかけ（mac 用に書き直した: 起動の前の初回の install、起動の後の install は分類しない、後ろのアクションも数える、転送された 1 番目、2 つ目は違う、など）、installer（初回・既に・入れ直し・起動の後・`didBecomeActive` の観測・何も実装しない前の delegate・印と userInfo）、受け口（hub と deprecated の受け手、返信、設定の要求）、hub（入れる前は投げる、保った分を最初の受け手に、順と外し、32 件）。`DelegateTestSupport.swift` は iOS の写し（UIKit と前面を外した）。

### 5.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `MacLibrary-after-1b-c5.swiftinterface`、差は `2026-11-30-stage1b-c5.diff`。`delegateNotInstalled`、`NotificationEvent`・`NotificationResponseEvent`・`NotificationInstallResult`・`NotificationEventRegistration`・`NotificationEventHub`、`installDelegate`・`events`・`launchResponse`、deprecated の 5 つ、manager の delegate の準拠が消えた。付録 A のとおり。26.3 と 26.6 で型検査が通った |
| 監査表 | 新しい 6 つの suite を `suites` に（どれも代わりの物だけで、system の通知センターを呼ばない）。照らす語は 0 件。`treeHash` を取り直し（`3216f476…`）、`review` は null。仮のレビューで 40 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通った。自己テストは 3 件落ちる: 単体と UI の列挙の fixture（VM で取り直す）と、信頼する部分の `SampleApp.swift` のハッシュ（Codex のレビューの後に固定し直す） |

作業ツリーにあった、自分の作業でない未追跡のフォルダー（`artifact/topics/macos-c-abi/results/probes/1b-c4-detect-denied/`、`1b-mm1-spaces/`、`1b-mm6-share-services/`）には触れていない。

### 5.4 VM で確かめること（C5）

- 単体テストの全件（特に `Notification/Delegate/` の 37 件）
- UI テストの通知の全件。サンプルが `installDelegate()` と hub に移ったので、N1〜N24・NC1〜NC3 が今と同じに通り、NC1〜NC3 で `isLaunchResponse=true`、N21〜N24 で `false`、N20 で `-` になること
- MM-7（前の delegate への転送。サンプルに前の delegate を持たせる形は C5 では作っていない。要るなら C6 か C7 で足す）、MM-8（`main` の中で入れる。サンプルの `App.init` は `NSApp` の無い時期で、この形に当たる）、MM-10（`didReceive` が `installDelegate()` より前に来る構成）、MM-12 の残り（`didFinishLaunching` の後に入れたとき最初のクリックが起動のきっかけにならない、入れ直しで分類が変わらない、後ろにいるプロセスの最初の応答）

### 5.5 UI テストのレビュー（Codex、`review/c5-notification-codex-v1.md`）の直しとハッシュの固定し直し

A 1（致命的）・C 1。`SampleApp.swift` の変更と install の時期には問題なしとされた。

- A-1（表示のときに応答を誤って届ける実装でも N21〜N24 が通る）: 本文のクリック（N21・N22）、Open（N23）、返信の送信（N24）を押す直前に、イベントの番号が 0 で `notification.lastEventLaunch` が `-` であることを確かめる（`expectNoEventYet`）。押した後に読む #1 は、その押下で来たものになる
- C-1: `false` を見る範囲は N21〜N24（N20 はイベントが来ない試験）。記録の説明を直し、N20 の終わりで欄が `-` であることも見るようにした
- 直しは UI テストの中だけなので Codex の確かめは回さない（親の指示）。`scripts/mac/mac_ui_runner.py` の `TRUSTED_FILES` の `Support/SampleApp.swift` を `hashes` の今の値（`d3551351…`）に固定し直した

- **C3 の木の 26 の全件**（`c97ed1f6` に `RequestBoxTests.swift` の直し（`92b37d6e` と同じ中身）だけを足した worktree、21:06〜21:46）: 581 件中 6 件が落ちた。0g の後の基準との差は changed=4、added=104、removed=1（`ShareErrorTests/unknownHasCode1499`。C3 で無くなった）。単体テストは `MacLibraryTests` 431 件すべて通った（直した `RequestBoxTests` を含む）

| 落ちたテスト | 中身 |
|---|---|
| `MacLibraryExampleTests/ClipboardSampleTests/theSampleNeverLogsTheCallerSuppliedName` | サンプルの `Log.` の呼び出しを数える監査が、C1 でサンプルのログの出し方が変わって数えられない（C4 で直した件） |
| `DialogUITests/testD19_aCancelledDialogCompletesAndCloses` | `NTK-STEP:alert alert did not appear in 5.0s` |
| `DialogUITests/testD21_aDialogCancelledUnderTheAppsAlertClosesAfterIt` | `NTK-STEP:extraResult`: `ShowDialogUnderHostAlert - error: 1305, host open: false`（取り消しの時点でホストのアラートがモーダルの window でなかった） |
| `ShareUITests/testS2_shareTextCopy`、`testS4_shareURLCopy` | Copy のサービスで `errorCode=1412`（`The sharing service ended without a result.`）。サービスが delegate を呼ばずに解放された（SW-12 の見張りが働いた）形。0g の基準では通っていた |
| `ShareUITests/testS11_shareViaMailCompletes` | `NTK-STEP:resultTimeout`: Mail で 30 秒結果が来ない |

## 6. C6 通知の操作（T8）

### 6.1 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `NotificationDomainError` | 付随値の `Error` を `FailureDetail` に（`permissionRequestFailed`・`addFailed`・`setBadgeFailed`・`openSettingsFailed`。ラベル `underlying:` は保った）。ライブラリの中で作る所が無い `notificationNotFound`・`removeFailed`・`queryFailed`・`unknown` を消した（`rg` で定義とテストのほかに 0 件）。`unavailableInProcess`（1007）・`notForeground`（1008）・`invalidUserInfo`（1105）を足した。ログ用の `logName` | 10.1、8.5.1 |
| `BridgeError` | 消した（ブリッジだけが使っていた。1301・1302 は Dialog の番号と重なる）。`ClipboardErrorTests` の「ブリッジの番号と重ならない」を「Dialog の帯と重ならない」に替えた | SW-21 |
| `Common/Log.swift` | 消した（C2〜C6 で全機能が `os.Logger` に移り、使う所が 0 件） | SW-21、SW-24 |
| `NotificationRepositoryImpl` | 通知センターを取らない指定の `public init()`、内部の `init(centerProvider:)`（テスト）、既定の引数を外した deprecated の `convenience init(center:)`。`[weak self]` をやめた（static の logger）。印のキーを持つ userInfo を、通知センターに触れる前に `invalidUserInfo` で断る。system の失敗は `FailureDetail`。`setCategories` は 1.x の全体の置き換えのまま残し、manager は使わない | SW-25、8.5.1、8.5.3 |
| `NotificationCategoryQueue`（新、internal） | iOS の FIFO を写した: 1 つずつ「今の一覧を読む → その category だけを変える → 書く → 読み直す」、完了は反映の後。通知センターは操作のときに provider から読む | SW-22 |
| `MacNotificationManager` | 全部の口の入口で OS と app bundle（`Bundle.main.bundleIdentifier`）を確かめ、無ければ通知センターに触れずに `unavailableInProcess`（完了は main で 1 回。完了の無い口は何もしない）。`shared` の初期化も通知センターに触れない。`async throws(NotificationDomainError)` 版（show・update・schedule・getScheduled・getDelivered・getAuthorizationStatus・hasPermission・requestPermission・setBadgeCount・registerCategory・removeCategory）。`hasPermission`（authorized か provisional）。新しい `requestPermission(options:presenter:)`（拒否は `.success(false)`、system の失敗は `permissionRequestFailed`）。category は queue に。`openNotificationSettings` は manager の中で開く（helper を使わない）。ログは `os.Logger`（識別子は `.private`） | 8.5、SW-22、SW-25、SW-26 |
| deprecated | `NotificationPermissionHelper`（型ごと）、5 つの public の UseCase の `init(repository:)`（manager は内部の `init(port:)` を使う。型ごと deprecated にすると manager の中で警告が出るため、作る口を deprecated にした）。`NotificationRepositoryImpl` は付録 A のとおり `init()` を残し、`init(center:)` だけ deprecated | SW-21、付録 A |
| ログの監査 | `LibraryLogAuditTests` の根に Notification を足した（全機能）。通知の delegate の値（フラグ・型名・数・`logSummary`）を短い名の一覧と呼び出しの一覧に足し、2 つの文字列だけを選ぶ三項演算は条件にかかわらず害が無いとした。Python の写しで違反 0（100 ファイル、499 の値）。下限を 95・480 に | SW-24 |
| サンプル（MM-7） | `SampleHostNotificationDelegate`（サンプル自身の delegate）を `installDelegate()` の前に center に入れる。新しいボタン `ShowHostNotification` は、ライブラリを通さずに `UNUserNotificationCenter` で印の無い通知を出す。その応答はサンプル自身の delegate が受け、`notification.hostEvent`（`#<n> notificationId=<id> actionId=<id>`）に出す | 13.2、MM-7 |
| UI テスト | `testN25`: ホストの通知を出し、押す直前にライブラリのイベントもホストの記録も無いことを確かめ、本文を押すと `notification.hostEvent` が `#1 … actionId=<既定>` になり、ライブラリのイベントは 2 秒の間 0 のまま。信頼する部分: `Support/SampleApp.swift`（`NotificationButton.showHostNotification`（カテゴリ `notification`）、識別子の一覧に `notification.hostEvent`、読むだけの `hostEvent()`）、`Support/NotificationRules.swift`（`BannerAnchor.host`、`SampleNotification.hostNotificationId`）。`DeviceRequirements.json` に N25（`notification`）。ランナーの自己テストのボタンの数 51 → 52 | 13.2 |

**決めたこと（設計に細かく書いていない所）**: (1) 新しい `requestPermission(options:presenter:)` は、`.foreground` を渡されたときだけ前面を確かめ（`PresenterResolver`、満たさなければ `notForeground` 1008）、ほかの値は確かめない（MP1-12 の「通知の権限の要求は前面を求めない」は既定と C の受け口の話で、`notForeground` を足す 10.1 と合わせた）。(2) 完了の無い口（cancel・remove）は、app bundle の無いプロセスでは何もせずログだけ。(3) 開けなかった設定の画面の `FailureDetail` は `NSWorkspace` / 0（system の失敗の値が無いため）。(4) UseCase の deprecated は型でなく作る口に付けた（上の表）。

### 6.2 足したテスト

`NotificationOperationTests` 10（app bundle の無いプロセスで 12 の口がすべて `unavailableInProcess`・`installDelegate` が `unavailable`・通知センターを 1 度も読まない、`async` 版も同じ、印のキーの拒否で通知センターを読まない、新しい権限の要求の拒否は `false`・失敗はそのまま、1.x の要求は拒否を失敗のまま、`hasPermission` の 4 つの状態（パラメータ）、`async` 版が callback と同じ、category はほかを残して 1 つずつ・同じ id は置き換え・外す、同時の 8 つがすべて反映、不正な category は書かない）、`NotificationDomainErrorTests` の 2 件（新しい番号、`FailureDetail`）、`ClipboardErrorTests` の 1 件の置き換え。UI テスト 1 件（N25）。消した: 消した case の試験 5 件（番号 4、メッセージ 1）。

### 6.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `MacLibrary-after-1b-c6.swiftinterface`、差は `2026-11-30-stage1b-c6.diff`。エラーの case、`BridgeError` の削除、`NotificationRepositoryImpl` の初期化、UseCase と helper の deprecated、`async` 版・`hasPermission`・新しい `requestPermission`。26.3 と 26.6 で型検査が通った |
| 監査表 | `NotificationOperationTests` を `suites` に（数える provider の戻り値の `UNUserNotificationCenter.current` 1 か所を理由つきで許す。呼ばれないことを確かめる試験）。`NotificationDomainErrorTests` の理由を直した。`treeHash` を取り直し（`b1a9623e…`）、`review` は null。仮のレビューで 41 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通った。自己テストは 4 件落ちる: 単体と UI の列挙の fixture（VM で取り直す）、信頼する部分のハッシュ（`SampleApp.swift`・`NotificationRules.swift`）と、それに伴う `test_breaking_the_trusted_part` |

作業ツリーの、自分の作業でない未追跡の `results/probes/1b-*` の 3 つには触れていない。

### 6.4 VM で確かめること（C6）

- 単体テストの全件（特に `NotificationOperationTests`、広げた `LibraryLogAuditTests`、通知の UseCase の試験）
- 通知の UI テストの全件と N25（MM-7: 前の delegate への転送）。サンプルが自分の delegate を先に入れるようになったので、N1〜N24・NC1〜NC3 が今と同じに通ること
- MM-9（bundle の無いプロセス: コマンドラインのツールから `MacNotificationManager.shared` に触れ、`installDelegate()` と全部の口を順に呼んで落ちず、`unavailable`・`unavailableInProcess` になる）
- category の登録と削除で、ホストや前の回の category が残ること（今の UI テストの N20 が新しい FIFO を通る）

### 6.5 UI テストのレビュー v1（Codex、`review/c6-notification-codex-v1.md`、A 3）の直し

| 指摘 | 直し |
|---|---|
| A-1 N25 は転送と前の delegate の直接受信を見分けられない | サンプル: 自分の delegate の `willPresent` を記録し `notification.hostPresented`（`#<n> notificationIds=<id>,…` か `-`）に出す。`App.init` の install の結果とイベントの登録の成否を `notification.setup`（`installDelegate=<結果> events=<added|failed:…>`）に出す。N25: はじめに `installDelegate=installed events=added` と、ライブラリ・ホストとも 0 を確かめる。対照としてライブラリの通知（ShowImmediate）の本文を押し、ライブラリのイベント #1 とホストの 0（応答も willPresent も）を確かめる（`assertEvent`）。そのあとホストの通知: willPresent が 1 回（ホストの ID だけ）、押した後に応答が #1、ライブラリは #1 のまま。`assertEvent`（N21〜N24 も通る）の 2 秒の見張りでも、ホストの応答と willPresent が `-` のままであることを見る |
| A-2 「押す前は未着」の確かめの後に Support が待つ | `clickBody(_:sampleIs:rightBeforeClick:)` と `pressInCenter` に読むだけのフックを足した。1 秒の待ち・root・前面と overlay の検査の後に呼び、その後で前面と overlay の検査を**待たずに**もう一度（覆われていればその場で失敗）、Notification Center の読み直しと最初の読みとの比較は今までどおり押す直前に。フックが投げれば押さない。N21・N22・N25 の本文の押下はこのフックで確かめる（ライブラリの記録・起動の記録・ホストの 2 つ）。Options・返信の押下（N23・N24）は今までどおり押す前の確かめのまま（指摘は N25 だけ。同じ形にするなら `choose`・`reply` にもフックを通す） |
| A-3 2 秒の見張りの終わりに読み直さない | Support に `QuietWatch.check(until:every:_:)`: 期限を過ぎてからもう 1 度必ず読む。`expectNoFurtherEvent`・`expectNoFurtherResult`・`expectNoPasteConfirmation`・`expectNoRoot`・`expectNoOptions`・`expectNoPermissionPrompt`・`SharePicker.expectNotShown` と、`ShareUITests` の 2 つの見張りをこれに替えた。新しい `NotificationScreen.expectNoFurtherDelivery(librarySequence:hostEvent:hostPresented:)` は、ライブラリの記録とホストの 2 つの記録を同じ回で読み、最後の回は期限の後 |

信頼する部分の変化（Codex の確かめの後にハッシュの固定し直しが要る）: `Support/SampleApp.swift`（識別子の一覧に `notification.hostPresented`・`notification.setup`、読むだけの `hostPresented()`・`notificationSetup()`、`QuietWatch`、2 つの見張りの置き換え）、`Support/NotificationScreen.swift`（`expectNoFurtherEvent` の置き換え、`expectNoFurtherDelivery`・`expectDelivered`）、`Support/NotificationCenterUI.swift`（フック、`checkBeforePress` の `waits`、3 つの見張りの置き換え）、`Support/SharePicker.swift`（見張りの置き換え）。`NotificationRules.swift` は v1 のまま。

確かめ: 例の scheme を 26.6・26.3、ふつう・whole-module で 4 回ビルドしてエラー 0・警告 0（ライブラリは変えていない）。`check-sources` は通る（はじめはテストの中の識別子の文字列 2 つで落ちたので、メッセージの名前を言葉に替えた）。ランナーの自己テストは 213 件中 4 件落ち、内訳は v1 の前と同じ（列挙の fixture 2、信頼する部分のハッシュ 2）。単体テストの監査の `treeHash` は変わらない（`b1a9623e…`）。

### 6.6 Codex のレビューの終わりと、信頼する部分のハッシュの固定し直し

- **v1**（`review/c6-notification-codex-v1.md`）: A 3（3 つとも致命的）、B 0、C 0。A-1 は N25 が転送と前の delegate の直接受信を見分けられないこと、A-2 は「押す前は未着」の確かめの後に Support が待つこと、A-3 は 2 秒の見張りが期限の後に読み直さないこと。直しは 6.5
- **v2**（確かめ）: A 0、B 0、C 0
- `scripts/mac/mac_ui_runner.py` の `TRUSTED_FILES` で、今の Support の 5 ファイルのハッシュを固定し直した: `NotificationCenterUI.swift`・`NotificationRules.swift`（C6 の v1 の範囲）・`NotificationScreen.swift`・`SampleApp.swift`・`SharePicker.swift`。ランナーの自己テストは 213 件中 2 件だけ落ちる。2 件とも列挙の fixture（単体と UI）で、VM で取り直す

### 26 で落ちた Share と Dialog の原因（2026-11-29 夜。HEAD `b4951897` の worktree で `--feature Share` と `--feature Dialog` を流し直し、VM の中だけでライブラリとサンプルの debug のログを残して読んだ。読んだ後に設定は戻した）

- **S2・S4（Copy、1412）**: ピッカーで Copy を選ぶと、`delegateFor` で受けた service の object が `[watch]` の直後（同じ ms）に解放され、`ReleaseWatch` が箱を `dismissedBySystem` で閉じた。15 ms 後に `didShareItems`（Copy）が来たが、要求は終わっていて `a callback of an earlier request was dropped` で捨てられた。0g の実装は `didShareItems` を service の同一性を見ずに成功にしていた
- **S11（Mail、30 秒で結果なし）**: `shareViaService`（名指しの Mail）で、1.5 秒後に `didShareItems`（Mail）が来たが、`serviceID`（実行した object の `ObjectIdentifier`）と合わず捨てられた。実行した object の解放の見張りは働かず（`dismissedBySystem` も来ず）、完了が無いまま 30 秒が過ぎた
- **MM-6 の試作（`results/probes/1b-mm6-share-services/`）で確かめたこと**（26、名指しの Mail を 3 回）: `willShare`・`didShare` の delegate はどちらも、実行した object とは**別の object** で来る（`sameObject=false`。`willShare` の object とも別）。実行した object は 0.05〜0.25 秒で解放され、`didShare` はその後の 1.3 秒に来た。`sharingServices(forItems:)` の一覧（Mail・Messages・Notes・Freeform・Journal・Reminders、ファイルでは AirDrop も）に Copy は無く、名指しの Copy の名前も見つからなかった（ピッカーの中だけのサービス）
- **D19**: ライブラリは正しく動いた（表示の 1.035 秒後の取り消しで 1305 が 1 回、アラートは閉じた）。サンプルが表示の 1 秒後に取り消すので、UI テストの `waitShown`（5 秒）がアラートを見る前に消えた
- **D21**: 取り消し（13:01:57.805、箱は閉じた）の完了がサンプルに届いたのは 4.5 秒後（ホストのアラートが閉じた 02:02.306）。サンプルのホストのアラート（`runHostAlert`）は `poll` の `DispatchQueue.main.asyncAfter` の block の中から `runModal` に入る（出し方 A）ので、開いている間 main キューが止まり、main キューで返すライブラリの完了と `ModalPresentationQueue.cancel` が閉じるまで動けなかった

### MM-6 の測り（2026-11-29 夜、26 の VM、試作 `results/probes/1b-mm6-share-services/`）

- 環境: `ntk-macos-26`（26.6.2）。VM に私物のアカウントは無い。サービスの UI では何も選んでいない
- **出るサービス**（`sharingServices(forItems:)`）: 文字では Mail・Messages・Notes・Freeform・Journal・Reminders、ファイル（URL）では AirDrop と同じ 6 つ。**Copy は一覧に無く**、名指しの名前（`com.apple.share.Copy`・`com.apple.share.CopyToPasteboard`・`com.apple.share.System.copy`）でも作れなかった（ピッカーの中だけのサービス）。`com.apple.share.Notes.post` も作れなかった
- **名指しの Mail（`com.apple.share.Mail.compose`、文字、3 回とも同じ）**: `willShare` はすぐ（0.001 秒）、`didShare` は 1.29〜1.32 秒後に来た（Mail の作成の window が開いた時点。送ってはいない）。どちらの delegate も、**実行した object とは別の object** で来た（`sameObject=false`。`didShare` の object は `willShare` の object とも別）。**実行した object は 0.05〜0.25 秒で解放され、`didShare` より前だった**。`willShare` の object も最初の確かめ（50 ms ごと）の前に解放されていた
- **S2・S4 の読み（同じ夜の 26 の `--feature Share`、ライブラリの debug のログ）**: ピッカーで Copy を選ぶと、`delegateFor` の object が見張りを付けた直後（同じ ms）に解放され、`didShareItems`（Copy）は 15 ms 後に別の object で来た
- **SW-12 への読み**: 26 では、サービスの object の解放は「結果なしに終わった」合図にならない（結果の前に解放される）。delegate の object の同一性で要求を結べない（毎回別の object）。この測りでは「delegate を呼ばないサービス」は見つかっていない（Mail と Copy は `didShare` を呼んだ）。ほかのサービス（Messages・Notes・Freeform・Journal・Reminders・AirDrop）と、利用者が取り消したときの `didFailToShare` は、UI の操作が要るので測っていない

## 7. C6b VM で分かった 1b の不具合の直し（Share・D19・D21）

### 7.1 変えたもの

| 所 | 中身 | 設計 |
|---|---|---|
| `SharePickerPresenter` | サービスの結果（`didShareItems`・`didFailToShareItems`）を object の同一性でなく、今の要求の段階で受ける: `performing` の間なら、どの object で来てもその要求の結果。`choosing` の間と要求が無いときは捨てる。ピッカーの `didChoose`・`delegateFor` は今の要求のピッカーのものだけ。**サービスの解放の見張りをやめた**（解放は合図にしない）。名指しのサービスは結果まで持つ（照らし合わせには使わない） | Swift の設計書 20.5（案 A'） |
| `ReleaseWatch`（とそのテスト） | 消した（使う所が無くなった） | 6.3.4、20.5 |
| `ShareError.cancelledBySystem`（1412） | 消した（SW-12 の A'。作る合図が無い）。`ShareItemResult.of` の、Share では起きない箱の閉じ方の写し先は `presentationFailed(FailureDetail(domain: "MacLibrary.Share", code: 0))`（`ShareItemResult.unexpectedOutcome`。presenter の `finish` の既定も同じ） | 20.5 |
| DocC | `MacShareManager` の「When the service reports nothing」と `shareViaService` を、結果を待つ（時間で切らない）、結果は object でなく段階で受ける、に。弱点（契約の外）として、結果を報告しないサービス（以後の Share は `alreadyInProgress`）と、前のサービスの 2 度目の報告が次の Share の結果と見分けられないことを書いた。`RequestBoxOutcome.dismissedBySystem` からサービスを外した | 20.5 |
| `MainRunLoop`（新、internal） | main の run loop の block（`CFRunLoopPerformBlock` の common modes と `CFRunLoopWakeUp`）に積む 1 つの所。`AppKitModalPresentationEnvironment.performOnMainRunLoop` もこれを使う | 20.4 |
| `RequestBox.attach(cancellationOnMainRunLoop:_:)` | `true` なら `canceled` の完了を main の run loop の block で返す（ほかの結果は main キューのまま）。Dialog だけが `true` を渡す（Clipboard の取り消しは今のまま） | 20.4、6.3.2 |
| `MacDialogManager.cancel(_:)` | 列の取り消し（`ModalPresentationQueue.cancel`）も main の run loop の block で。DocC に、ホストが main キューの block の中からモーダルに入っていても完了と UI の終わりが届くと書いた | 20.4、SW-4、第 1 部 MP1-14 |
| サンプル（D19） | `ShowDialogThenCancel` は固定の 1 秒をやめ、アラートのヘルプのボタン（`onHelp`）で、後ろのキューから取り消す。メッセージを「Press help to cancel it.」に | 20.4、12 章 |
| UI テスト D19 | アラートを見た後、結果がまだ無いことを確かめ、ヘルプを押してから 1305 を待つ。Support は変えていない（`pressHelp` は前からある） | |
| 設計書 | Swift の設計書: 基本情報の状態、2.1、SW-4・SW-12・SW-13 の行、3 章の移行の行、5 章のファイル表、6.3.2・6.3.3・6.3.4、8.2 の表、9 章の表、10.1、11 章、12 章、13.1、14 章の MM-6、18 章、20.4 に 2 行、20.5（新、SW-12 の決め直しの案 A'・A''・B・C と推奨）。第 1 部: MP1-14（完了の積み先）、MP1-19 と 5.13.1 の Share の行（案と推奨） | |

**決めたこと（2026-11-29、親）**: SW-12 は推奨のとおり **A'**。理由は、iOS の知見 4（時間の見張りは本当の結果を上書きする）と、案 C の「遅い結果が次の要求に化ける」を避けること。結果を報告しないサービスは契約の外とし、そのとき以後の Share が `alreadyInProgress` になることと、前のサービスの 2 度目の報告を見分けられないことを弱点として、DocC、移行ガイドの元（Swift の設計書 3.3）、第 1 部 0.1 の契約の外の行に書いた。SW-12 の行は「決定（A'、2026-11-29）」、第 1 部 MP1-19 も A' に。第 1 部 5.13.1 の Share の表から `CANCELED_BY_SYSTEM`（20）の写しを消し、結果が来ないときの行（完了は来ない、以後は `SHOW_FAILED` 19）を足した。0.1 のホストのモーダルの行に、Dialog の取り消しは開いている間にも届くこと（D21 の直し）を足した。

### 7.2 足したテスト

`ShareServiceWatchTests` を `ShareStageTests` に替えた（段階の 6 件。基点と解放の 2 件はそのまま。A' に決まった後、`ShareErrorTests` の 2.0.0 の番号の試験を 1409〜1411 に、`ShareRequestTests` の写しの試験を `presentationFailed`（ライブラリの domain）にした）: 別の object の結果で `performing` の要求が終わる、`delegateFor` の object の解放では終わらない、`choosing` の間の結果は捨てる、古い要求のピッカーの delegate と要求の無いときの結果は捨てる、サービスの失敗（利用者の取り消しは `completed: false`、ほかは domain と code だけ）、結果の後の 2 度目の報告は捨てる。`RequestBoxTests` に 1 件: main キューの block の中で入れ子の run loop を回している間に、`cancellationOnMainRunLoop` の取り消し（後ろのスレッドからと main から）が届き、`close` の中では呼ばれず、ほかの結果は main キューに残る。`MacDialogManagerRequestTests` の取り消しの試験は、完了を待つ形に（run loop の block で来るため）。消した: `ReleaseWatchTests` 6 件、`ShareServiceWatchTests` の解放と古いサービスの 2 件。

### 7.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `MacLibrary-after-1b-c6b.swiftinterface`。C6 との差は `ShareError.cancelledBySystem` の削除の 1 行だけ（`2026-11-30-stage1b-c6b.diff`）。26.3・26.6 で型検査が通った |
| ログの監査（Python の写し） | 100 ファイル、505 の値で違反 0（`attach` のログは 2 つの文字列の選びにした） |
| 監査表 | `ReleaseWatchTests` を外し、`ShareServiceWatchTests` を `ShareStageTests` に（`notListed` のまま）、`RequestBoxTests`・`MacDialogManagerRequestTests` の理由を直した。`treeHash` を取り直し（`d2cc3387…`）、`review` は null。仮のレビューで 40 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通る。自己テストは 213 件中 2 件だけ落ちる（列挙の fixture 2。VM で取り直す）。Support は変えていないので信頼する部分のハッシュはそのまま |

### 7.4 VM で確かめること（C6b）

- Share の UI テストの全件（特に S2・S4（Copy）と S11（名指しの Mail）が通ること）と `ShareStageTests`
- Dialog の UI テストの全件（特に D19 と D21。D21 は取り消しの完了がホストのアラートが開いている間に来る `host open: true`）と、`RequestBoxTests`・`MacDialogManagerRequestTests`・`ModalPresentationQueueTests`
- 単体テストの全件（`ReleaseWatchTests` が無くなり、`ShareStageTests` が足された列挙の取り直し）

## 8. C7 測りの記録と全体の実行（T9）、1b の終わりの棚卸し

C7 でライブラリ・サンプル・テスト・Support は変えていない（C6b の `96c183fc` の木のまま。ビルド・interface・監査表の `treeHash`（`d2cc3387…`）はそのまま）。足したのは試作 1 つ（`results/probes/1b-c7-load-on-26.3/`）と記録だけ。MM-9 の試作は VM の側が `results/probes/1b-mm9-bundleless-notification/` で作っているので、こちらでは作らなかった（同じ時刻に作りかけたものは消した）。

### 8.1 測り（MM-1〜MM-13）の記録

| ID | 決めるもの | 状態 | 記録 |
|---|---|---|---|
| MM-1 | G-1・G-7（全画面・別の Space） | 試作あり、結果は未 | `results/probes/1b-mm1-spaces/`（`e3165c6a`）。複数の画面は VM で作れないので測らない |
| MM-2〜MM-5 | SW-3・SW-4・SW-5・SW-13 | 済み（1b の前） | `results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章。設計書 20.3 |
| MM-6 | SW-12 | 済み（26）。SW-12 を A' に決め直した | 7 章、「MM-6 の測り」、設計書 20.5 |
| MM-7 | G-4（前の delegate への転送） | UI テスト N25 を作った（C6）。VM の結果は未 | 6 章 |
| MM-8 | 8.3.2（`NSApp` の無い時期の install） | サンプルの `App.init` がこの形。NC1〜NC3 の VM の結果は未 | 5 章 |
| MM-9 | 8.5.4（bundle の無いプロセス） | 単体テスト（`NotificationOperationTests`、偽の判定）は済み。本物のコマンドラインのツールは VM の側の試作で未 | 6 章、`results/probes/1b-mm9-bundleless-notification/` |
| MM-10 | G-5（`didReceive` が install より前） | router の単体テスト（イベントは受け手が付くまで持つ）。本物の構成は未 | 5 章 |
| MM-11 | SW-13（Dialog と Share の順） | 1b の前の 11a・11b は済み。混ざった順は S20・D18 で一部。VM の結果は未 | 3 章 |
| MM-12 | SW-18 | 15 は済み（1b の前）。26 の残りは未 | 設計書 20.2 |
| MM-13 | SW-26 | 済み（1b の前） | 設計書 20.3 |

### 8.2 26.6 で組んだ `MacLibrary` を 26.3 で読む（T2、DoD）

`results/probes/1b-c7-load-on-26.3/build.sh`: 26.6 で `MacLibrary.framework` を組み（Release、`BUILD_LIBRARY_FOR_DISTRIBUTION=YES`、15.0）、26.3（Swift 6.2.4）で (1) arm64 と x86_64 の swiftinterface を `-typecheck-module-from-interface` で確かめ、(2) 1b の公開の API（`RequestBox`・`PresenterSelection`・`FailureDetail`、`DialogRequest` の `show` と `async throws` 版と `cancel`、`ShareAnchor` の `share`、`ClipboardChangeHub`・`requestBox:` の `detect*`・`cancelLoad`、`installDelegate`・`events`・`launchResponse`・新しい `requestPermission`・`hasPermission`・`async` の通知の操作）に触る `consumer.swift` を組んで link した。**両方のアーキテクチャで通った**（この Mac。組むだけで何も起動しない）。

- 気づいたこと: library evolution で組んだ framework では公開の enum が resilient なので、利用者が `switch` で全部の case を書いても `@unknown default` が要る（`NotificationEvent` で 26.3 がエラーにした）。移行ガイドに「2.0.0 の enum を `switch` するときは `@unknown default` を書く」と書く
- 残り: DoD の行は「dist の `MacLibrary`」。dist の組み方（`scripts/` の dist の手順、署名あり）での確かめは 2b の dist のときに同じ `consumer.swift` で行う

### 8.3 理由の申告が要る API の棚卸し（D-18、設計書 8.8、DoD）

| 見た所 | 見たもの | 結果 |
|---|---|---|
| `mac/MacLibrary/MacLibrary/` のソース（Swift と `MacLibrary.h`） | `UserDefaults`、ファイルの時刻（`creationDate`・`modificationDate`・`attributesOfItem`・`getattrlist`・`stat` の仲間）、起動からの時間（`systemUptime`・`mach_absolute_time`・`clock_gettime`）、ディスクの空き（`volumeAvailableCapacity`・`attributesOfFileSystem`・`statfs`）、キーボード（`activeInputModes`） | 0 件。ファイルに触るのは `FileManager.fileExists(atPath:)`（Share の要素の確かめ）だけで、種類に当たらない。通知の日時は system がくれた `UNNotification.date` を読むだけ |
| 組んだ framework（Release、arm64 と x86_64）の未定義の記号 | `stat`・`mach_absolute_time`・`sysctl`・`statfs`・`getattrlist`・`clock_gettime` など | 0 件 |
| 同じ framework の Objective-C のクラスの参照と文字列（selector） | `NSUserDefaults`、`attributesOfItem`・`systemUptime`・`standardUserDefaults`・`fileModificationDate`・`volumeAvailableCapacity`・`activeInputModes` など | 0 件（参照するクラスは AppKit の UI・`NSPasteboard`・`NSSharingService`・`UN*`・`NSFileManager`・`NSWorkspace`・`NSRunningApplication` など） |

結論: **使っていない**。D-18（プライバシーマニフェストを入れない）を決め直す必要は無い（設計書 8.8 に書いた）。C ABI（`MacLibraryCApi`）は段階 2 で同じ棚卸しをする。

### 8.4 1b の DoD の自己点検

Swift の設計書 17 章と、企画の DoD（`plans/2026-11-22-macos-c-abi-dod.md`）の 1b に当たる行。「VM 未」は、1b の最後の木（`96c183fc` 以降）の 15 と 26 の VM の全件の結果を待つもの。

| DoD の行 | 状態 | 根拠 |
|---|---|---|
| SW-1〜SW-26 が決まり、実装が設計と一致する | 済み（自己点検） | 2026-11-30 に決定。実装中に決めたことは設計書 20.4、SW-12 は 20.5 で A' に決め直した（2026-11-29、親）。各コミットの swiftinterface の差が設計の付録 A と 20 章に合う（`results/swiftinterface/` の c1〜c6b） |
| 1.2 のロジックがすべて `MacLibrary` にあり（5.1）、ブリッジのテストのうち移すロジックに当たるものを書き直して通している | 済み（VM 未） | 5.1 の表のとおり: `DialogAnswer`（C2）、ヘルプはイベント（C2）、`hasPermission()`（C6）、一覧は型のまま（C6）、`ShareError.invalidItem`（C3）。JSON・文字列化は C ABI（第 2 部）。移したロジックの試験は `MacLibraryTests`（Dialog の答えの直し、`hasPermission` の 4 つの状態、Share の要素の検査） |
| 5.2 の項目がすべて直っているか、直さない理由が記録されている | 済み（VM 未） | Dialog が main を塞ぐ（SW-3、C1・C2）、ヘルプで 2 回（SW-8、C2）、ヘルプの受け手（要求ごと、C2）、4 つ目以降のボタン（SW-9、C2）、`abortModal`（SW-5、C2）、`[weak self]`（C6）、category（SW-22、C6）、delegate（SW-17、C5）、`isValidJSONObject`（C5 の `LibraryNotificationEventSink`）、bundle の無いプロセス（8.5.4、C6）、Share の基点・`alreadyInProgress`・`serviceName`（SW-10〜SW-14、C3・C6b）、ログ（SW-24、C1〜C6）、エラーの case（10 章、C1〜C6） |
| Dialog が開いている間にほかの機能の完了が届き、取り消しが自分のモーダルだけを閉じ、同じ回の 2 つ目の完了がちょうど 1 回来る（15 と 26） | 実装済み・VM 未 | D18〜D21、S20、`ModalPresentationQueueTests`。26 の D21 は C6b で直した（取り消しの完了を run loop の block で） |
| 通知の delegate が前の delegate に転送し、起動の終わりまでに入れる口でコールドスタートのクリックが届く（企画の DoD: ホストの通知が壊れない） | 実装済み・VM 未 | C5 の router・installer（単体テスト）、C6 の N25（MM-7）、NC1〜NC3 |
| Dialog のヘルプで完了が 2 回来ない。Dialog のテストがある | 済み（VM 未） | SW-8（C2）。単体テストと D5・D19（ヘルプは完了しない） |
| ログに秘密の値が出ない（`mac.md` に規則があり、テストで確かめる） | 済み | `agent-rules/coding-rules/mac.md` のログの規則（C1、C6 で `Log` を消した）。`LibraryLogAuditTests` が全機能（Common・Dialog・Share・Clipboard・Notification）の補間に `privacy:` があり、`.public` は害の無い値だけかを確かめる（Python の写しで 100 ファイル・505 の値・違反 0）。単体テストの全件は VM 未 |
| bundle の無いプロセスで通知の関数が落ちずにエラーを返す | 単体は済み・VM 未 | `NotificationOperationTests`（判定を差し替え、12 の口が 1007、通知センターを 1 度も読まない）。本物のコマンドラインのツールは MM-9（VM の側の試作） |
| 1.x（1.14.0 のサンプル）から 2.0.0 への更新のテスト | 1b の外 | UI テストの設計書の 2 章で「1b の後」（`scripts/test_mac_upgrade.sh`） |
| 同じ main の回の 2 つ目の表示にも完了がちょうど 1 回（SH-13 に当たる）、Dialog の間の完了と取り消しが D-8 の契約のとおり（1b の後に Swift の経路で） | 実装済み・VM 未 | SW-13（列と `alreadyInProgress`）、D18・S20、`ModalPresentationQueueTests`。C の入口は 2b の後 |
| エラー・警告 0（Xcode 26.6 と 26.3） | 済み | C1〜C6b の各コミットで 2 つの scheme × 2 つの Xcode × ふつうと whole-module の 8 回が 0 |
| 15 と 26 の VM で全件が通り、0g の後の基準との差は理由が記録されている（企画の DoD: 0e〜0g と 1b の前後で UI テストの結果が変わらない） | VM 未 | 変えたテストと足したテストは各章に理由つき（D19、N25、`assertEvent` の見張り、`QuietWatch` など）。基準の取り直しは VM の側 |
| 公開 API の差分（swiftinterface）を機能ごとに保存した | 済み | `results/swiftinterface/` に c1〜c6 と c6b（c6b は `ShareError.cancelledBySystem` の削除だけ）。C7 は差 0 |
| 26.6 で組んだ `MacLibrary` の swiftinterface を 26.3 で読める | 済み（dist でない Release の組み方で。dist は 2b） | 8.2 |
| 理由の申告が要る API の棚卸しをした / 使っていない | 済み | 8.3 |
| 単体テストの監査を読み直し、別のモデルのレビューを通した | 読み直しは済み・レビューは未 | 各コミットで `scripts/mac/mac_unit_audit.json` を読み直した（今は `treeHash` `d2cc3387…`、40 の suite、仮のレビューで問題 0）。`review` は null のまま。別のモデル（Codex）のレビューが要る |

### 8.5 1b を閉じるのに残っていること

- VM（15 と 26）: 単体テストと UI テストの全件（列挙の fixture の取り直しを含む）と、基準との差の理由。特に C6b の S2・S4・S11、D19・D21、C6 の N25、NC1〜NC3
- VM の試作: MM-1（`1b-mm1-spaces`）、MM-9（`1b-mm9-bundleless-notification`）、MM-12 の 26 の残り。MM-10 の本物の構成を測るかどうか（router の単体テストで足りるとするなら、その判断を記録する）
- 単体テストの監査表の別のモデルのレビュー（`review` を埋める）
- 企画の DoD（`plans/2026-11-22-macos-c-abi-dod.md`）の `[x]` は、上の VM の結果が出てから付ける。今付けられる候補は「理由の申告が要る API を使っていない」（8.3）
- 移行ガイドに足すこと: 2.0.0 の公開の enum を `switch` するときの `@unknown default`（8.2）

## C6b の VM（2026-11-29 夜、HEAD `96c183fc` の worktree。途中）

- **26 の全件の単体テストで落ちたもの**（UI テストの段はまだ実行中）:
  - `MacNotificationManagerTests/registerCategoryCompletesOnMainOnce(id:)`・`removeCategoryCompletesOnMainOnce()`: xctest のプロセスが `abort()` で落ちた（`EXC_CRASH SIGABRT`）。落ちた所は `MacNotificationManager.init(repository:categoryCenter:hasAppBundle:)` の既定の category center（`ProvidedNotificationCategoryCenter.categories()`）が呼ぶ `UNUserNotificationCenter.current()` の `NSAssertionHandler`（`NotificationCategoryQueue.apply` → `drain` → `enqueue` の中）。bundle の無いテストのプロセスで本物の center に触れた
  - `NotificationQueryUseCasesTests/getDeliveredPropagatesQueryFailure`・`NotificationScheduleUseCasesTests/getScheduledPropagatesQueryFailure`: errorCode が 1203 を期待して 1201
  - `MacLibraryExampleTests/ClipboardSampleTests/sampleExercisesEveryPublicOperation`（ST-05）: サンプルが `MacClipboardManager.cancelLoad` を呼んでいない
- **26 の全件の UI テスト**（同じ回）: Dialog（D1〜D21、DH1）と識別子の一覧は 25 件すべて通った（**D19・D20・D21 が通った**。D21 は取り消しの完了が `host open: true` で届いた）。見張りの N4 が `notificationRoot` で落ち、残りの UI テストは走らなかった（`NTK-STOP:watch`）。N4 の時刻（13:59:20）に NotificationCenter の `canDisplayWhileCenterIsClosed: false` があり、0d の 34 章のバナーを出さない OS の揺れ。Share と通知は `--feature` で流し直す
- 基準との差のうち removed の 11 件は、C4〜C6 で名前の変わった・消えたテスト（`ClipboardLogAuditTests` の 3 件 → `LibraryLogAuditTests`、`NotificationDomainErrorTests` の 5 件、`ClipboardErrorTests/noBridgeCollision`、`ShareErrorTests/unknownHasCode1499`）と、落ちた `registerCategoryCompletesOnMainOnce`

## 9. C6b の VM の単体テストの 3 種の直し（2026-11-29 夜。`0b13353d` の後の作業ツリー）

| 落ちたもの | 原因 | 直し |
|---|---|---|
| `MacNotificationManagerTests` の category の 2 件（xctest が `abort()`） | テストの初期化（`init(repository:categoryCenter:hasAppBundle:)`）は `hasAppBundle` の既定が真で、category の center を渡さないと本物の通知センター（`ProvidedNotificationCategoryCenter`）を選んだ。さらに本番の確かめ（`bundleIdentifier != nil`）は `xctest`（`com.apple.dt.xctest.tool` を持つが `.app` でない）を通すので、テストの外でも、`Info.plist` を埋め込んだコマンドラインのツールで同じことが起きうる（ライブラリの不具合） | (1) `NotificationProcess.hasAppBundle()`（新、internal）: bundle id があり、main bundle が `.app`。Manager の入口はこれを使う。(2) `ProvidedNotificationCategoryCenter` も通知センターを取る直前に確かめ、無ければ `unavailableInProcess` を投げる（`NotificationCategoryCenter` の 2 つのメソッドは `throws(NotificationDomainError)` に、queue の完了は `Result` に）。(3) 2 つのテストは偽の center を渡す。足したテスト: 注入した「bundle 無し」の center で登録・削除が 1007 で provider が 0 回、既定の center が xctest のプロセスで落ちずに 1007 |
| `getDeliveredPropagatesQueryFailure`・`getScheduledPropagatesQueryFailure`（1203 を期待して 1201） | C6 で `queryFailed`（1203）を消し（設計 10.1 のとおり。作る所が無い）、stub を `addFailed` にしたが、期待の番号を直し忘れた。use case は repository の失敗をそのまま渡す（設計どおり） | 期待を 1201（stub の `addFailed`）に。テストの名前は列挙を変えないので保った |
| `ClipboardSampleTests/sampleExercisesEveryPublicOperation`（ST-05） | サンプルが C4 の `cancelLoad` を呼んでいない | `ClipboardSampleView` の DetectPatterns を `requestBox:` の形にし、画面を離れるとき（`teardown`）にまだ待っている検出を `cancelLoad` で取り消す。ボタンも結果の文言も変えていない（Support は変えていない）。ST-05 の照らしを Python で写して、呼んでいない公開の操作が 0 と確かめた |

## 10. 1b のレビュー v1（Claude: A 1（致命的 0）・B 2・C 3、Codex: A 6（致命的 6）・B 4）の直し

指摘の全文は `scratchpad` の `review/stage1b-claude-v1.md`・`review/stage1b-codex-v1.md`。

| 指摘 | 直したこと |
|---|---|
| Codex A-1 名前付き pasteboard の名前が `.public` のログに出る | `takeOwnership` は `ClipboardLog.pasteboardName`（general だけそのまま、ほかは scope と同じ短い hash）で出す。監査は `.rawValue` を一律に許さず、決めた式（`options.rawValue`・`stage.rawValue`・`key.method.rawValue`）だけにした。試験: `pasteboard.name.rawValue`・`type.rawValue` が拒まれる、`pasteboardName` が名前を含まない、`takeOwnership` のログが hash を通る |
| Codex A-2 公開の helper が bundle の確かめを通らない | `NotificationPermissionHelper` の 3 つの入口で確かめる（無ければ main で 1 回 1007）。`NotificationRepositoryImpl` は通知センターを取る直前に毎回確かめる（完了のある 6 つは 1007、ほかは何もしない）ので、直に使っても deprecated の use case を通しても触れない。棚卸しは設計 8.5.4 に書いた（Manager、helper の 3 つ、use case の 5 つ、repository の 11 の操作）。試験: helper（自分の確かめと repository の確かめの両方）、use case 4 つ、void の 3 つで 1007・center を 1 度も読まない |
| Codex A-3 受付の直後の `cancelLoad` で検出が後から始まる | task の始めにも箱を確かめ、閉じていれば検出を始めない。試験: 同じ main actor の回で受付 → `cancelLoad`、検出の呼び出し 0・取り消しの完了 1 |
| Codex A-4 間隔の変更で既存の登録の未配送の変化を捨てる | `ClipboardChangeMonitor.reschedule(interval:)`（新、internal）: 見た数を保ったまま間隔だけを替える（予定の tick は捨て、非アクティブの間は止めたまま）。hub の追加・削除はこれを使う。試験: 数が 2 になった後に速い登録を足しても、外しても、次の tick で両方・残りが取りこぼさずに受ける |
| Codex A-5・A-6 | 9 章 |
| Codex B-1 category の確かめが一部の値だけで、未反映でも成功 | 確かめはライブラリが設定する全部の値（category の id・options・intents、action の id・題・options、テキスト入力の文言）で比べ、合うまで 3 回（間に 50 ms）読み直し、合わなければ `invalidCategory`（理由つき）で失敗。試験: 1 回遅れる center は成功、書き込みを無視する center は失敗（読み 4 回）、同じ action id で題・foreground・種類を変えたものは合わない。**決め**: 新しい case を足さず（公開 API を変えない）、今の `invalidCategory` に理由を付けた |
| Codex B-2 起動のきっかけの判定が main への配送まで遅れる | `didReceive` の中の 1 つの lock 区間で「最初か・アクティブの前か・起動のきっかけか」を決め、決まった印を main に送る。転送する応答も転送の前に同期に記録する。試験: 別のスレッドで届いた最初の応答は main が回る前に起動のきっかけに決まる、転送した応答も届いた時点で最初の場所を使う |
| Codex B-3 Dialog のアイコンのパスを `.private` でログに出す | 長さだけに。監査は名前に path・url・title・message・text・body を含む値を `.private` でも拒む（`expandedPath` を含む） |
| Codex B-4 UTI を `.public` でログに出す | UTI と型の名前（`utType`・`identifier`・`other`・`type.rawValue`）は `.private`。`ClipboardLog.types` は件数だけ、`ClipboardLog.url` のファイルと `path` も名前を出さない（長さだけ）。監査の名前の一覧から `identifier`・`utType`・`other`・`value` を外した。`mac.md` の確かめの行に締めた規則を書いた |
| Claude A-1 Share は performing の間も表示の枠を持つ | Share はピッカーが閉じた時点（`delegateFor`）で枠を返す（`pickerClosed` を presenter → repository → `SharePresentationItem` に通した。queue は 2 度目の `finished` を無視する）。結果は列の外で待つ。2 つ目の Share は presenter が `alreadyInProgress` で断る。試験: 枠を返した後に待っていた Dialog が始まり、Share の結果は後で 1 回、何も 2 度始まらない。presenter はサービスが受けたときだけ 1 回知らせ、選ばずに閉じたときは知らせない。設計 SW-13・6.3.3・20.5、DocC、第 1 部 0.1 の弱点の行を直した（Dialog とパネルは止まらない） |
| Claude B-1 Dialog の取り消しの完了だけ run loop で届き FIFO でない | 第 1 部 MP1-8（例外として）・MP1-14・5.7 に、main キューの完了との順を約束しない、ホストのモーダルの中で届きうる、と書き、2b の確かめの項目（どちらの順でも `release` が 1 回）を足した。`MacDialogManager` の DocC にも書いた |
| Claude B-2 bundle の判定が `bundleIdentifier` だけ | 9 章の (1)（`.app` も見る）。設計 8.5.4・第 1 部 0.1 に書いた |
| Claude C-1 | `MacDialogManager` の DocC: ヘルプの handler は alert のモーダルの中で main で同期に呼ばれ、中で頼んだ Dialog はこの alert が閉じるまで待つ |
| Claude C-2 | `SharePickerPresenter` のコメントに、結果の来ないサービスは以後の Share だけを止め、Dialog・パネルは止めないと書いた |
| Claude C-3 | `SharePresentationItem.endPresentation` のコメントに、Share には取り消しの口が無く、queue が呼ぶのは列の中で取り消されたときだけと書いた |

### 10.1 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `MacLibrary-after-1b-review-v1.swiftinterface`。C6b との差は `NotificationPermissionHelper` に `@_hasMissingDesignatedInitializers` が付いた 1 行だけ（internal の指定の初期化子を足したため。`final` なので利用者に影響は無い）。`2026-11-30-stage1b-review-v1.diff`。26.3・26.6 で型検査が通った |
| ログの監査（Python の写しを Swift の規則に合わせて直した） | 101 ファイル、517 の値で違反 0 |
| 監査表 | `ClipboardChangeHubTests` の `.general` を 23 → 26（足した試験の scope の値）、`MacNotificationManagerTests`・`NotificationOperationTests`・`LibraryLogAuditTests`・`ModalPresentationQueueTests` の理由を直した。`treeHash` を取り直し（`9988f2d7…`）、`review` は null。仮のレビューで 40 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通る。自己テストの落ちは列挙の fixture の 2 件だけ。Support は変えていない |

### 10.2 VM で確かめること

- 単体テストの全件（特に足した・直した試験: `NotificationOperationTests`、`MacNotificationManagerTests`、`NotificationDelegateRouterTests`、`ClipboardCancellableDetectionTests`、`ClipboardChangeHubTests`、`ModalPresentationQueueTests`、`ShareStageTests`、`LibraryLogAuditTests`）と `MacLibraryExampleTests`（ST-05）
- UI テスト: Share（枠を返す形になった。S20 の Dialog と Share の順）、Dialog、Clipboard の DetectPatterns、通知の category（N20、読み直しの確かめ）
- MM-9 の試作に「`Info.plist` を埋め込んだツール」の回（`.app` の確かめが効くか）

## 11. 1b のレビュー v2（Claude: A 0・B 2・C 4、Codex: A 1（致命的）・B 2・C 2）の直し

v1 の指摘はすべて直っていると両者が確かめた。全文は `scratchpad` の `review/stage1b-claude-v2.md`・`review/stage1b-codex-v2.md`。

| 指摘 | 直したこと |
|---|---|
| Codex A-1（v1 で枠を早く返した副作用）: S1 の枠を返した後、D1 が開いている間に受けた S2 が後で別のピッカーを開きうる | `ModalPresentationQueue` が表示の枠とは別に「受け付けて完了していない Share の箱」（`acceptedShareBox`）を持ち、Share の `enqueue` はその箱が開いていれば受付の時点で `shareAlreadyInProgress`（呼ぶ側が `alreadyInProgress` で 1 回完了）。列の中・表示中の 2 つ目も同じ規則で断る。試験: S1 → ピッカーが閉じて枠を返す → D1 が始まる → S2 は受付で断られる → S1 の結果の後の S3 は受け付けて D1 の後に始まる（`ModalPresentationQueueTests`） |
| Claude B-1: 枠を返した後、待っていた Dialog がサービスのアプリの中の UI の上に開くおそれ（未測定） | 設計書 20.4 に「測ってから決める」と書き、第 1 部 MP1-15 にも書いた。測りの手順は 11.1。壊すと分かれば、枠を完了まで持つ形に戻し、Claude v1 A-1 の弱点（結果の来ないサービスがあると Dialog・パネルも開かず完了が来ない）を第 1 部 0.1 の契約の外の行に書く（Codex A-1 の受付での拒否はどちらの形でも残す） |
| Codex B-1: category の比較が `|` の連結で、区切りを含む値が衝突する | `CategorySignature`（category の id・options・intents と、action ごとの id・題・options・テキスト入力（ボタンの題・プレースホルダー）を別のフィールドに持つ `Equatable`）で比べる。試験に `(id: "a|b", title: "c")` と `(id: "a", title: "b|c")` が合わないことを足した |
| Codex B-2・Claude C-4: DI の既定が本物の category center を選ぶ | テスト用の `init(repository:categoryCenter:hasAppBundle:)` の `categoryCenter` を必須にし、足りないときに本物で補う所を消した。テストはすべて偽の center か、数える provider の `ProvidedNotificationCategoryCenter` を渡す（xctest のプロセスの本当の確かめで provider が 0 回のままを確かめる） |
| Claude B-2: 読み直しが合わないときは書き込み済みなのに、検査の失敗と同じ `invalidCategory` | 理由を `NotificationCategoryQueue.notReadBackReason`（`notReadBack: ...`。書き込みは済み、反映は分からない）にし、書く前の検査の失敗（id の長さ・空）と見分ける。試験で理由を確かめる。DocC は 11.2 の N20 の測りの後に書く |
| Codex C-1 | `SharePresentationItem.endPresentation` のコメントを、queue が呼ぶのは表示中の要素の箱が取り消されたときだけ（列の中の要素は呼ばずに外す）に直した |
| Codex C-2・Claude C-1 | 「Share は完了まで枠を持つ」「Share が終わってから Dialog」の残りを直した: Swift の設計書 SW-13 の例と 2 つ目の Share の文、6.3.3 の手順、3 章の移行の行、第 1 部 MP1-15、`MacShareManager` の DocC、`SharePresentationItem` のコメント（2 つ目は列が受付で断る） |
| Claude C-2 | `NotificationDelegateRouter.didReceive` の DocC に、判定の順は lock の順で、sink に渡す順は main の block の順（2 つのスレッドで同時に届くと食い違いうるが、印はそれぞれ正しい）と書いた |
| Claude C-3 | `NotificationRepositoryImpl` の bundle の無いときの失敗（完了のある 6 つ）を、通知センターの完了と同じく非同期（global のキュー）で返す。DocC にも書いた |

### 11.1 VM で測ること: 枠を返した後の Dialog とサービスの UI（Claude B-1）

- 環境: 26 の VM（と 15）。サンプルの Share の画面
- 手順: (1) 新しい口の Share でピッカーを出し、アプリの中に作成の UI を出すサービス（Messages、Notes。出るなら Reminders・AirDrop も）を選ぶ。(2) サービスの UI が出た直後（0.5 秒と 2 秒の 2 通り）に、別のボタンから Dialog（`show(.alert)`）を頼む（S20 の変形。試作でもよい: 選んだ時点（`delegateFor`）の 0.1・0.5・2 秒後に `MacDialogManager.show` を呼ぶ）。(3) 見ること: Dialog が開く時点、サービスの UI が残るか・閉じるか・操作できるか（Dialog を閉じた後に続けられるか）、Share の完了（`completed` とサービスの名前）と Dialog の完了がそれぞれ 1 回か。ログ（ライブラリの debug）で `pickerClosed`、`didShareItems`・`didFailToShareItems` の時刻
- 決め方: サービスの UI が壊れない（Dialog の後に続けられる）なら今の形で確定し、SW-13 に結果を書く。壊れる（閉じる・取り消しになる・操作できなくなる）なら、枠を完了まで持つ形に戻し、弱点を第 1 部 0.1 に書く

### 11.2 VM で測ること: category の読み直しの値（Claude B-2）

- 環境: 15 と 26 の VM。UI テストの N20 の回（か試作）
- 手順: ライブラリの debug のログを出したまま、(1) ふつうの action だけの category、(2) テキスト入力の action（ボタンの題とプレースホルダーあり・プレースホルダーなし）を持つ category、(3) foreground の action を持つ category を、それぞれ `registerCategory` で登録し、同じ id で題・種類を変えて登録し直し、`removeCategory` で外す
- 見ること: ログの `[write] applied: ... attempt: 1` が全部の回で 1 回目に出るか。2 回目以降か `notReadBack` で失敗するなら、`getNotificationCategories` が返した値（どのフィールドが違うか）を記録し、OS が値を整えるフィールドは比べる値から外す
- そのあと: `registerCategory`・`removeCategory` の DocC と第 1 部 5.13 の通知の表に、`notReadBack` の失敗の意味（書き込みは済み、反映は分からない）を書く

### 11.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | review v1 の後（`MacLibrary-after-1b-review-v1.swiftinterface`）と同じ（差 0。変えたのは internal だけ） |
| ログの監査（Python の写し） | 101 ファイル、517 の値で違反 0 |
| 監査表 | `MacNotificationManagerTests`・`NotificationOperationTests` の理由を直した。`treeHash` を取り直し（`ae8d4e15…`）、`review` は null。仮のレビューで 40 の suite が選ばれ問題 0 |
| ランナー | 自己テストの落ちは列挙の fixture の 2 件だけ。Support は変えていない |

### 11.4 Codex v3（A 0・B 0・C 1）と、1b のレビューを閉じたこと

- C-1（列の共通の契約と SW-13 に「Share は完了まで枠を持つ」「2 つ目は presenter が断る」が残る）: `ModalPresentationKind` と `ModalPresentationItem.start` の説明を「ピッカーが閉じるか Share が完了するかの早い方で枠を返し、Share が完了するまで列が 2 つ目を断る」に、SW-13 を「2 つ目は列が受付の時点で断る」「Dialog はピッカーが閉じるまで待つ」に直した（コメントと設計書だけ。`MacLibrary` の 4 回のビルドはエラー 0・警告 0、監査表の `treeHash` を `70b7ca5d…` に取り直し、`review` は null）
- 1b のレビューは v3 で致命的 0 になり閉じた。まとめは `reviews/2026-11-29-macos-c-abi-stage1b-review.md`。測ってから決める 2 件（11.1・11.2）は VM の結果待ち
- **26 の Share（`--feature Share`、`96c183fc`）**: 56 件すべて通った（**S2・S4・S11 が通った**）
- **26 の通知（`--feature Notification`、`96c183fc`）**: 見張りの N4 がまた `notificationRoot` で落ち、残りは走らなかった。その時刻（14:11:42）にも `canDisplayWhileCenterIsClosed: false`。`9eaea7c2` でもう 1 回流して確かめる（下）
- **壊した木（26、`--feature Dialog`、`96c183fc` に VM の写しだけで手を入れた worktree）**: (A) `AppKitModalPresentationEnvironment.performOnMainRunLoop` を `DispatchQueue.main.async` にした木では **D20 が `resultTimeout` で落ちた**（D21 も落ちた）。(C) 取り消しの (c) をその場の `NSApp.abortModal()` にした木では **D21 だけが `extraResult` で落ちた**。どちらも、正しい実装では通るテストが壊れた実装を捕まえることを確かめた
- **MM-9（26、`9eaea7c2`）**: bundle の無いコマンドラインのツール（`bundleIdentifier=nil`）と、`Info.plist` を `__TEXT,__info_plist` に埋め込んだツール（`bundleIdentifier=dev.ntkprobe.mm9tool`、`.app` ではない）の両方で、プロセスは止まらず、`installDelegate()` は `unavailable`、`launchResponse` は `delegateNotInstalled`（1006）、ほかの要求の口（権限・表示・予約・一覧・category・バッジ）はすべて `unavailableInProcess`（1007）、取り消しと削除の口は何も返さず戻った。（なお、実行ファイルの隣に `Info.plist` を置くと `Bundle.main` がそれを読み、`bundleIdentifier` が付く。この形でも同じく 1007 だった）
- **拒否で 1514（26、`9eaea7c2`）**: 1a-11 の形（別のプロセスが書いた合成の値、確認への答えは UI テスト）でライブラリの `detectValues` を呼び、許可では値が返り、**拒否では `ClipboardError.detectionDenied`、errorCode 1514** が返った
- **MM-1（26、`9eaea7c2`）**: 全画面の window の上で、A' のアラート（`_NSAlertPanel`）とパネル（`NSOpenPanel`）は同じ全画面の Space（`isOnActiveSpace=true`）に key で出た。`.foreground` の Share も全画面の Space にピッカーを出した（ピッカーを試作の側から閉じる手（Escape の合成）が効かず、続く `.keyOrMainWindow` の要求は `alreadyInProgress` になった。試作の不備で、ライブラリの振る舞いではない）。**別の Space**: Finder を前に出しても、全画面の window は active な Space に残った（Finder に window が無いため Space が切り替わらない）。プログラムから Space を切り替える公開の手が無く、VM では「別の Space だけに window がある」状態を作れなかった。**複数の画面**は VM に画面が 1 つしかないので測れない（決定の文書の確かめない範囲に足す案）
- **単体テスト（26、`9eaea7c2` の `git archive`）**: `MacLibraryTests` 498 件、`MacLibraryExampleTests` 20 件、すべて通った（ST-05 を含む）
- **Share の後に待っていた Dialog（レビュー v2 の B-1、26、`9eaea7c2`、試作 `results/probes/1b-share-then-dialog/`）**: ピッカーでサービスを選ぶと、0.1 秒後に待っていたアラートがアプリのモーダルとして開いた（サービスの UI より先）。**Notes**: Notes の共有の UI（VM では「Notes をアップグレードして」の案内の sheet。同じプロセスの中の window）はアラートの後に開き、key になったが、アプリのモーダルの間は使えない（`Disabled`）。アラートはその上（layer 8）に残った。閉じる・入力が失われるは起きなかったが、アラートに答えるまで共有の UI を操作できない。**Messages**: Messages のアプリ（別のプロセス）が前に出て、共有は 3.3 秒で `completed: true` で終わった。アプリが後ろに回ったので、アラート（layer 8 → 0）は Messages の window の下に隠れ、利用者から見えなくなった
- **B-1 の扱い（親の判断）**: 共有の UI は閉じず入力も失われない（壊れない）ので、今の形（ピッカーが閉じた時点で表示の枠を返す）を保つ。サービスの UI と待っていた Dialog の前後の重なりは OS に任せる、と設計書に書く
- **category の読み直し（26、`9eaea7c2`、試作 `results/probes/1b-category-readback/`）**: サンプルと同じ category、ふつうの action、文字入力（placeholder が nil・空）、Unicode と絵文字の題、前後に空白のある題、action の無い category の 7 つを `registerCategory` で登録し、7 つとも成功した（ライブラリの読み直しが一致した）。system から直に読み直した値も、題（空白・Unicode を含む）、`options`（`foreground` は 4）、文字入力の button の題と placeholder（nil は空の文字）が書いたとおりで、OS が整えた値は無かった。7 つとも削除も成功した

### 15 の VM（2026-11-30 朝、HEAD `feb7eceb` の worktree。1b のレビュー v2 の直し `aacf7f1b` を含む）

- **全件（`--where vm --keep-vm-run`）**: 646 件すべてが通った（`MacLibraryTests` 498 件、`MacLibraryExampleTests` 20 件、UI テスト全件。Dialog の D1〜D21・DH1、Share の S1〜S20、通知の N1〜N25・NC1〜NC3、Clipboard、識別子の一覧を含む）。0g の後の基準との差は changed=0、added=181、removed=10（C4〜C6 で名前の変わった・消えた単体テスト: `ClipboardLogAuditTests` の 3 件、`NotificationDomainErrorTests` の 5 件、`ClipboardErrorTests/noBridgeCollision`、`ShareErrorTests/unknownHasCode1499`）。基準は取り直していない
- 同じ回の前に `9eaea7c2` で始めた 15 の全件は、HEAD が `aacf7f1b`（ライブラリと単体テストの直し）に進んだので、単体テストの段（498 件と 20 件が通った）の後で止め、HEAD で流し直した
- **列挙の fixture の取り直し**: この回の出力（ランナーの公開の結果のフォルダーと、VM に残した回のフォルダー）から、`scripts/mac/tests/fixtures/mac_ui_runner/` の 7 つ（`enumeration.json`・`unit-enumeration.json`・`otool-ov.txt`・`otool-l.txt`・`xcresult-unit-tests.json`・`xcresult-dialog-tests.json`・`xcresult-dialog-summary.json`）を取り直した（VM の home は `<home>` に置き換えた）。自己テストの数の決め打ち 6 か所を新しい列挙に合わせた（UI の列挙 127 → 135（D18〜D21、S18〜S20、N25 の 8 個）、VM で選ぶ 117 → 125、この Mac で選ぶ 103 → 111、Dialog の記録 17 → 21、単体の記録 308 → 498・実行 352 → 628）と、fixture の説明の日付。ランナーの自己テスト 213 件が通った（skip 8）。VM に残した回のフォルダーは、読んだ後に消した
- **15 の測り（`feb7eceb`）**: 26 と同じ結果だった。MM-9（bundle の無いツールと `Info.plist` を埋め込んだツール。どちらも止まらず、`installDelegate()` は `unavailable`、ほかの要求は 1007、`launchResponse` は 1006）、拒否で 1514、MM-1（全画面の Space にアラート・パネル・`.foreground` のピッカーが出た。別の Space は作れなかった）、category の読み直し（7 つとも書いたとおり）、Share の後に待っていた Dialog（Notes: アラートが先に開き、共有の sheet はアラートの間は使えない。Messages: Messages が前に出て、アラートはその下に隠れた）
- 片づけ: 両方の VM の試作の `.app`・作業用のフォルダー・試作の通知の設定と `defaults` を消した。15 の `~/ntk` に試作の結果の束（`r-c4`・`r-mm13`・`r-sd.xcresult`）、26 の `~/ntk/mm6` が残っているので、次に起こしたときに消す。2 台とも止めた
