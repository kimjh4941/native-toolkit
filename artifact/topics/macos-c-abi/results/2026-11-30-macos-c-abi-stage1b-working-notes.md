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
