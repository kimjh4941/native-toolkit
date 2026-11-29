# macOS ライブラリ Swift の API の補完 設計書（段階 1b）

## 基本情報

| 項目 | 内容 |
|---|---|
| 対象企画書 | `artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md`（以下「企画」）と `plans/2026-11-22-macos-c-abi-decisions.md`（以下「決定の文書」） |
| 対象段階 | 段階 1b（企画 5 章の 1b の行、4 章）。C ABI の設計書の第 1 部（`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`。以下「第 1 部」）と同じ時期に書き、第 1 部 9.1 の条件を満たすように書く |
| 対象 OS | macOS 15.0 以降（D-15）。確かめは 15 の VM（15.8.3）と 26 の VM（26.6.2）。この Mac ではビルドだけ（D-21 の見直し） |
| 作成日 | 2026-11-30（下書き） |
| 状態 | **下書き**。レビュー（Claude と Codex）の前。SW-1〜SW-24 は利用者が決める（「判断は推奨案で」と言われている） |
| ブランチ | `feature/NTKIT-19`（HEAD `4fb27ae3`。0e〜0g は済み、0g の VM の比べとレビューは並行で進む） |
| 手本 | iOS の Swift の API の設計書（`artifact/topics/ios-c-abi/designs/2026-10-31-ios-c-abi-swift-api-design.md`。以下「iOS の設計書」。提案は「iOS S-Pn」と書く）と、その実装の記録（`ios-c-abi/results/2026-10-31-ios-c-abi-stage1b-working-notes.md`） |
| 元にした記録 | 0a と 1a-前の作業の記録（`results/2026-11-22-macos-c-abi-stage0a-working-notes.md`。以下「0a の記録」）、1a-6 の測り直し（`results/2026-11-29-macos-c-abi-1a6-remeasure-plan.md`）、0e・0f・0g の作業の記録（移行ガイドの一覧と 1b に回した項目）、iOS から引き継ぐ知見（`results/2026-11-22-macos-c-abi-ios-lessons.md`） |
| 後に続く文書 | C ABI の設計書の第 2 部（関数の一覧、エラーの表、付録 A のヘッダー。2b の前）、1b の作業の記録 |

- **`PLANNED_SYMBOLS_EXEMPT`**: この設計書は、まだ書かれていない Swift の名前（`PresenterSelection`、`RequestBox`、`DialogRequest`、`DialogAnswer`、`NotificationEventHub`、`NotificationDelegateRouter`、`installDelegate()` など）を定める。名前が実装に存在するかの照合は 1b の実装と 2a の機械照合が受け持つ

## 0. この文書の読み方

| 印 | 意味 |
|---|---|
| D-n | 決定の文書 8.1 の決定（2026-11-22、利用者。条件付きの 5 つは 2026-11-23 に確定: D-4 A、D-6 A、D-7 B、D-8 A'、D-24 A） |
| 1a-n | 決定の文書 8.2 の確かめ。1a-6〜1a-9 は済み（0a の記録の 2・3・5・6 章） |
| iOS S-Pn / iOS P1-n | iOS の設計書と iOS の C ABI の設計書の第 1 部の決定。macOS でも同じにするものは「写す」と書く |
| **SW-n** | **この設計書の提案**。3.2 の表に、案・推奨・理由を置く |
| MP1-n | 第 1 部の提案 |

iOS の設計書と同じ形のものは、写す元の節を書いて中身を繰り返さない。この文書が詳しく書くのは、macOS で決め直すもの（企画 3.2 の「macOS で決め直す」の行）と、macOS の今の実装から来る差だけである。

## 1. 設計目的

1. 企画 1.2 のロジック（ブリッジにしか無いもの）を `MacLibrary` に移し、Swift の利用者が Swift だけで全機能を使えるようにする
2. C ABI の受け口（2b）が `MacLibrary` の公開の Manager だけを呼べば済むように、要求の箱・取り消し・前面・型のある結果とエラー・イベントの口・通知の delegate を入れる口を足す（第 1 部 9.1）
3. 企画 1.4 の不備と、0e〜0f で 1b に回した項目（5.2）を直す
4. Dialog とファイルのパネルの表示の手順を D-8 の A' に変える（開いている間もほかの完了が届き、要求ごとに取り消せる）

## 2. スコープ

### 2.1 in

| 機能 | 1b で足す・直すもの |
|---|---|
| 共通 | `PresenterSelection`（window を表示元にする）、`RequestBox`、表示の手順と待ちの列（Dialog・パネル・Share）、解放の見張り、`FailureDetail`、ログの規則（`mac.md`） |
| Dialog | A' の表示の手順、結果の型 `DialogAnswer`、要求の形 `DialogRequest`、要求ごとの取り消し（自分のモーダルだけを閉じる）、ヘルプのボタンをイベントに、エラーの番号、今の 7 つの口を新しい芯の上に載せ直す |
| Share | 基点（view と矩形）と `presenter` を受ける口、`Result<ShareResult, ShareError>` の口、サービスが delegate を呼ばないときの見張り、`ShareError` の安定した case |
| Clipboard | 読み込み（貼り付けのボタンの読み込みと `detect*`）の要求ごとの取り消し、監視の複数の受け手（SW-16）、ブリッジの引数の検査の分け方 |
| 通知 | delegate を入れる口（`installDelegate()`）と転送（iOS の router を写す）、イベントの口（32 件を保つ、起動のきっかけ、設定の要求）、`async throws` 版、エラーの case、category の FIFO（OS の今の一覧を読む）、`registerCategory` の完了を反映の後に、bundle の無いプロセスの検査、`hasPermission` |
| 公開の整理 | ブリッジのためだけの公開（`BridgeError`、`IconConfiguration.from(json:)`、`Log`、`ClipboardLog`、public の UseCase と Repository）の扱い（SW-21） |
| サンプル | 新しい口を使うボタンと結果の行（今のボタンは残す）。起動の処理を `installDelegate()` に |

### 2.2 out

| もの | 理由・行き先 |
|---|---|
| C ABI の関数とヘッダー | 第 1 部・第 2 部、2b |
| Swift 6 の言語モード、bundle id | 0f・0g で済んだ |
| `UnityMacPlugin` の直し | D-22（段階 3 で消す） |
| `canPerform`・`makePasteButton` の C の形・`showOpenDialog` の汎用の形 | D-5（2.0.0 の後） |
| sandbox のホストのファイルの権利を bookmark で返す口 | 1a-4 の結果しだい（3.5 の G-3）。パスだけで足りれば足さない |
| ウィンドウに付くシート（D-8 の B） | D-8 で A' に決めた |

## 3. 前提と決定

### 3.1 企画・決定の文書・1a から来る前提

| 前提 | 中身 | 出どころ |
|---|---|---|
| 完了と handler は main で 1 回 | 0e で Dialog・Notification・Share の完了と handler を `@MainActor @Sendable` にし、全経路で main に非同期に返す。Clipboard は前から `@MainActor` | 0e の作業の記録 4 章 |
| Swift 6 | 4 つのターゲットは Swift 6。UI テストのターゲットは Swift 5・minimal（D-14） | 0f |
| D-8 A' | `runModal()` は保つが、GCD のブロックの外（`CFRunLoopPerformBlock` の common modes か Timer）から入る。開いている間も main キューと main actor が捌かれ、GCD で積んだ取り消しも届く（1a-6）。開いている間に届いた次の要求は入れ子に開くので、ライブラリが待たせる（0a の記録 2.1 の N2）。取り消しは `NSApp.modalWindow` が自分の window かを確かめてから `abortModal()`（H1・H2） | D-8、0a の記録 2・2.1 |
| Unity と Dialog | Unity のプレイヤーのループは `runModal` の間も止まらない。A で止まるのは main キューの完了だけ（1a-9 の M-8） | 0a の記録 6.1 |
| Share の文脈 | 共有のピッカーは mouseDown の外（GCD、main actor、別のスレッドから積んだもの）でも出た。`close()` で `didChoose(nil)` が来る（1a-7）。Unity の `Update` からも出た（M-10） | D-6、0a の記録 3・6.1 |
| 通知の起動の判定 | 「プロセスで最初の `didReceive` が最初の `didBecomeActive` より前なら起動のきっかけ」（iOS P1-22）は macOS でも正しく分けた。ただし `NSApp.isActive` は `willFinishLaunching` で既に true で、iOS の「入れた時点で active なら起動ではない」は写せない。止まっている状態からは後ろのアクションでも前面に出る（1a-8） | D-7、0a の記録 5 章 |
| install の時期 | Unity の `Main.cpp` で `PlayerMain` の前に `willFinishLaunching` の受け手を登録して入れる形で、コールドスタートのクリックが 1 回届いた。`didReceive` は `didFinishLaunching` の約 710 ms 後（M-7） | D-4、0a の記録 6.1 |
| `abortModal` の結果 | 今の `showDialog` は `abortModal` で閉じると「最初のボタンが押された」成功を返す（取り消しと見分けられない） | 1a-6 の測り直しの 6 章の M4 |

### 3.2 この設計書の提案（SW-n）

| ID | 決めること | 案 | 推奨 | 理由 |
|---|---|---|---|---|
| SW-1 | 表示元の選び方の型（iOS S-P1 の macOS 版） | A: **`public struct PresenterSelection: Sendable`。値は `.keyOrMainWindow`（既定。今の探し方: key window、無ければ main window）、`.foreground`（第 1 部 MP1-11 の前面の定義）、`.window(_:)`（`@MainActor @Sendable () -> NSWindow?` を受ける）。Domain は AppKit を import しない（closure は `AnyObject` で持つ）** / B: 表示の口ごとに `window: NSWindow?` を足す | **A** | iOS と同じ形にすると、C ABI の受け口と移行ガイドを写せる。`NSWindow` は main actor のクラスで、closure にすれば表示の直前に main で最新の window を得られる |
| SW-2 | 要求の箱（iOS S-P2） | A: **iOS と同じ `public final class RequestBox: Sendable`（`init()` と `isClosed` だけを公開。取り消しは Manager の口）** / B: 箱に `cancel()` | **A**（写す） | 第 1 部 5.7 の手順（受け付けの時点で箱を作る）に合う |
| SW-3 | Dialog とパネルの表示の手順（D-8 A'） | A: **表示の手順を `Common/Presentation/ModalPresentationQueue`（`@MainActor`）の 1 か所に置く。要求は呼ばれた順に FIFO に積み、先頭を `CFRunLoopPerformBlock(CFRunLoopGetMain(), kCFRunLoopCommonModes)` で始める（GCD のブロックの外から `runModal()` に入る）。自分のモーダルが開いている間は次を始めない（閉じたら次を同じ形で始める）。ホストのモーダルが開いているときは、その上に入れ子に開く（1a-6 の H1。待たない）** / B: ホストのモーダルが開いているときも待つ / C: Timer から入る | **A** | 1a-6 で A' の 2 つの入り方（run loop のブロック、Timer）はどちらも基準 (1) を満たした。ブロックは時間に頼らない。ホストのモーダルの終わりはライブラリには分からないので、待つと完了が来ない（B）。待ちの列は「自分のモーダルが開いている間」だけで、iOS の P1-12 の「1 回だけ待つ」より強いが、`runModal` は入れ子にすると先に閉じた外側が戻れない（AppKit の決まり）ため列が要る |
| SW-4 | Dialog の取り消し（D-8 の基準 (2)、iOS S-P2・P1-24） | A: **`cancel(_ box:)`（nonisolated）。箱を閉じ、main に積んで、(a) まだ列の中なら始めずに外す、(b) 開いていて `NSApp.modalWindow` が自分の window なら `NSApp.abortModal()`、(c) 開いていて前面が自分でない（ホストのモーダルが上にある）なら、閉じずに「前面に戻ったら閉じる」印を付け、前面に戻った時点（自分の上のモーダルが閉じた時点）で閉じる。完了はどの場合も `DialogError.cancelled` で 1 回** / B: (c) では閉じずに完了だけ返す（Dialog は残る） / C: (c) では「今は取り消せない」を返す | **A** | 1a-6 の H2 は、前面が自分でないときに断ると取り消しが失われることを示した。A なら取り消しは失われず、ホストのモーダルも閉じない（基準 (2)）。B は閉じた箱に当たる Dialog が画面に残る（iOS の P1-24 の「重なっていれば残す」に近いが、macOS のアプリモーダルは操作を塞ぐので残すと害が大きい） |
| SW-5 | `abortModal` で閉じたときと、取り消しの結果 | A: **`runModal()` の戻り値が `.abort`（-1001）・`.stop`・`.cancel` で、ライブラリが取り消したなら `DialogError.cancelled`。ライブラリが取り消していないのに `.abort` なら（ホストが `abortModal` した）`DialogError.cancelledBySystem`。ボタンの番号に直すのは `alertFirstButtonReturn` 以上の値だけ** / B: 今のまま（最初のボタンの成功） | **A** | 1a-6 の測り直しの M4 で、今は取り消しが「最初のボタン」の成功に化けると分かった。C ABI の `CANCELED` と `CANCELED_BY_SYSTEM` に写せる |
| SW-6 | 新しい Dialog の口の形（iOS S-P4） | A: **`DialogRequest`（`alert`・`confirm`・`openPanel`・`savePanel` の enum。中身は今の `DialogOptions`・`OpenDialogOptions` と保存のパネルの引数）を 1 つ取る `show(_:presenter:requestBox:completion:)`（`Result<DialogAnswer, DialogError>`、main で 1 回）と `show(_:presenter:) async throws -> DialogAnswer`、`cancel(_:)`** / B: 種類ごとに口を足す | **A** | iOS と同じ形で、C ABI の Dialog の関数（第 2 部）を 1 つの口に写せる。`accessoryView` は Swift の口にだけ残す（企画 4 章） |
| SW-7 | 今の 7 つの口（`showDialog`、`showOpenDialog`、便利な 4 つ、`showSaveFileDialog`）（iOS S-P5） | A: **形は今のまま、中を新しい芯（SW-3・SW-5）の上に載せ直す**。表示の前の失敗は 0e のとおり main で非同期。保存のパネルも空のタイトルを確かめる / B: 今の実装のまま | **A** | 表示の手順を 1 か所にする（common.md の「ロジックを重複させない」）。A' で開いている間もほかの完了が届くことが、今の口の利用者にも効く（3.3 の変更） |
| SW-8 | ヘルプのボタン（D-8 の「ヘルプはイベントに」、0e の 6 章） | A: **新しい口: `DialogRequest.alert` に `onHelp: (@MainActor @Sendable () -> Void)?` を持たせ、ヘルプを押すたびに呼ぶ。完了は閉じたときの 1 回だけ。今の `showDialog`: ヘルプを押したときは完了を呼ばず（`helpButtonPressed == true` の成功を出さない）、`DialogOptions` に足す `onHelp` で知らせる。`helpButtonPressed` は deprecated にして常に `false`** / B: 今の `showDialog` だけは 2 回呼ぶまま | **A** | 完了がちょうど 1 回の約束（企画 1.4、0e のレビューの Codex C-1）を全部の口で守る。今の口の振る舞いが変わる（3.3） |
| SW-9 | 4 つ目以降のボタンの番号 | A: **`alertFirstButtonReturn.rawValue + n` を数えて写す（今と同じ計算）が、`n` がボタンの数を越えたら `executionFailed`。`max(0, …)` で 0 に丸めるのをやめる** / B: 今のまま | **A** | 今は 0 に丸めるので、知らない戻り値が最初のボタンに化ける（SW-5 と同じ種類） |
| SW-10 | Share の基点（企画 3.2、決定の文書 8.6） | A: **`ShareAnchor`（`.window(PresenterSelection)` の中の contentView 全体、既定。または `.view(@MainActor @Sendable () -> NSView?, rect: CGRect?)`）を新しい口の引数にする。C ABI は既定だけを使う（第 2 部で矩形を足すかを決める）** / B: 基点は今の固定のまま | **A** | macOS のピッカーは基点の view が毎回要る（iOS は iPad だけ）。Swift の利用者はボタンの位置に出したい。C ABI は 2.0.0 では既定で足りる（1a-9 の M-10 で既定で出た） |
| SW-11 | Share の新しい口（iOS S-P18） | A: **`share(content:presenter:anchor:completion:)`（`Result<ShareResult, ShareError>`）と `async throws` 版。今の callback 版（4 つの値）は形を変えない** / B: 今の口に引数を足す | **A**（写す） | C ABI は型のあるエラーが要る |
| SW-12 | Share でサービスが delegate を呼ばないとき（企画 1.4） | A: **解放の見張り（iOS の `ReleaseWatch` を写す）で、ピッカーとサービスの寿命を見る。ピッカーが選ばれた後にサービスの delegate が来ないまま、サービスが解放されたら `completed: false` の成功（取り消し）で完了し、`alreadyInProgress` を外す。時間では切らない** / B: 一定の時間で切る / C: 何もしない | **A** | iOS の知見 4（1 秒ごとの見張りは本当の結果を上書きする危険）に従い、時間では切らない。どのサービスで起きるかは 1b で測る（14 章の MM-6） |
| SW-13 | Share の同時の要求（iOS の SH-13、知見 2） | A: **今の `alreadyInProgress` を保つ（同時に 1 つ）。ただし同じ main の回の 2 つ目は待たせず断るので、断ったことを完了で 1 回返すことをテストで固定する** / B: 列に積む | **A** | macOS のピッカーは popover で、2 つ目を出すと 1 つ目が閉じうる（測っていない。14 章の MM-5 で測る）。断る形は今と同じで、完了が来ない穴（SH-13）は「断ったときも完了を 1 回」で塞ぐ |
| SW-14 | `serviceName` を表示名で返すか（企画 1.4） | A: **表示名のまま（`NSSharingService.title`）。DocC に「地域化される。見分けに使わない」と書く** / B: 安定した名前に直す | **A** | AppKit は選ばれたサービスの安定した名前を公開していない（`NSSharingService.Name` は名指しの口だけ） |
| SW-15 | Clipboard の要求ごとの取り消し（iOS S-P22、D-5） | A: **時間のかかる読み込み（`detectValues`・`detectPatterns`・`detectMetadata` と、貼り付けのボタンの読み込み）に `requestBox:` を足し、`nonisolated cancelLoad(_ box:)` で取り消す。同期で終わる読み出し（`read`・`readData`・`snapshot`）は箱を受けない** / B: 全部に箱を足す | **A** | macOS の `MacClipboardManager` は `@MainActor` で、`read` などは main で同期に終わる（取り消す間が無い）。`detect*` は system の非同期の API で、確認の画面の間に待ちうる（決定の文書 8.6）。C ABI の取り消しは時間のかかるものだけに要る |
| SW-16 | Clipboard の監視の受け手（企画 1.1 の「受け手は 1 つ」） | A: **今の `startObserving(onEvent:)` は形を保ち（1 つの受け手を置き換える）、イベントの口の形（`ClipboardChangeHub`、足す・外す、登録を返す）を足す。両方を使うと同じイベントを 2 度受ける（DocC）** / B: 今の口を複数の受け手に変える | **A** | 通知のイベントの口（SW-19）と同じ形にすれば、C ABI の受け口は `add` / `remove` を写せる。今の口の意味は変えない |
| SW-17 | 通知の delegate を入れる口（D-4 A、D-7 B、iOS S-P8・S-P9・S-P20） | A: **`MacNotificationManager.installDelegate()`（`@MainActor`、冪等、`InstallResult` を返す）を足す。中身は iOS の proxy・router・印・1 回だけ通す包み・循環の防止・入れ直しを写し、UIKit の部分（`applicationState`、`didBecomeActiveNotification`）を AppKit に置き換える。`setup()` は `installDelegate()` を呼ぶだけにし deprecated に。manager の公開の `UNUserNotificationCenterDelegate` への準拠を外す（iOS S-P9）** / B: 今の上書きのまま | **A** | D-7 で B に決めた。router は UIKit も UserNotifications も見ないので、テストごと写せる（決定の文書 D-7） |
| SW-18 | 起動のきっかけの判定（D-7、1a-8） | A: **プロセスで最初の `didReceive` が、プロセスで最初の `NSApplication.didBecomeActiveNotification` より前なら起動のきっかけ（iOS P1-22 と同じ）。「入れた時点で既に起動が済んでいたか」は `NSApp.isActive` でなく、`NSApplication.didFinishLaunchingNotification` と `didBecomeActive` を一度でも受けたかで決める（入れた時点で `didBecomeActive` を既に受けていれば起動のきっかけは無い。それを知るために、ライブラリは framework が読まれた時点でなく `installDelegate()` の時点で受け手を登録し、`NSApp` が無い時期なら `NSApplication.willFinishLaunchingNotification` で始める）。前面に出さない後ろのアクションでの起動も、macOS では前面に出るので起動のきっかけにする（iOS の U-6 の絞り込みは写さない）** / B: iOS と同じく前面に出す応答だけ | **A** | 1a-8: 止まっている状態からは後ろのアクションとテキスト入力でも前面に出た。iOS の絞り込みは「前面に出ない起動」を除くためで、macOS には当たらない。`NSApp.isActive` は `willFinishLaunching` で既に true（1a-8） |
| SW-19 | 通知のイベントの口（iOS S-P10〜S-P12） | A: **iOS と同じ `@MainActor` の `NotificationEventHub<Event>`（受け手が 0 の間は 32 件を保つ、期限なし、受けた順、重複を除かない）。イベントは `response`（アクション・テキスト入力・本文のクリック、`isLaunchResponse` の印）と `openSettings`。`launchResponse()` で起動のきっかけを取れる。今の `onActionReceived`・`onTextInputActionReceived` は deprecated で残し、配るときに main で呼ぶ（iOS S-P8）** / B: 今の受け手のまま | **A**（写す） | C ABI の受け口が「最初の登録の中で保ったものを受け取る」（第 1 部 5.12.7）を満たす |
| SW-20 | イベントの userInfo の形（iOS S-P11 の macOS 版） | A: **ライブラリの通知の userInfo は `[String: String]`（今の `NotificationContent.userInfo`）なので、イベントも `[String: String]` で渡す。property list の値で `String` でないもの（1.x やホストの通知が届いた場合）は、イベントの `userInfo` から外し、外した件数だけをログに出す。印（`com.jonghyunkim.nativetoolkit`）は外す。JSON の文字列（今の `userInfoJson`）は deprecated の受け手にだけ渡す** / B: iOS の値の木を写す | **A** | macOS の公開の型はもともと `[String: String]` で、iOS のように任意の値を入れられない。値の木を足すと、利用者が入れられない形を受け取ることになる。ライブラリの通知でないものはホストに転送されるので、ライブラリのイベントに来るのは 1.x の通知だけ（SW-23） |
| SW-21 | ブリッジのためだけの公開（企画 1.2・4 章、知見 18） | A: **`BridgeError` は Domain から消す（使うのはブリッジだけ。ブリッジは D-22 で組まない）。`IconConfiguration.from(json:)` は deprecated にして残す（Swift の利用者が JSON から作っている恐れがある）。`Log` は `internal` に（`@objcMembers` も外す）。`ClipboardLog` は `internal` に。Clipboard の public の UseCase と Repository は残す（Clean Architecture の公開の port として 1.10.0 から出している）。Notification の public の UseCase と `NotificationRepositoryImpl` は deprecated にして残し、2.x の後で消す** / B: 全部残す / C: 全部消す | **A** | 消して害の無いものだけを消し、利用者が使っている恐れがあるものは deprecated で残す。`Log` は iOS の `Log` も `internal`（iOS P1-18）で、ライブラリのログの規則を変える（SW-24）ので公開のまま残すと二重になる。iOS は `ClipboardRedaction` を消せなかった（知見 18） |
| SW-22 | category の登録と削除（iOS S-P14・S-P28、知見 5） | A: **iOS の `NotificationCategoryQueue`（プロセスで 1 つの FIFO、`Mutex`、1 つずつ「OS の今の一覧を読む → 変える → 書く → 確かめる」）を写す。今のメモリの配列（0e で `Mutex` に入れた）をやめ、ホストの category と再起動の前の category を消さない。完了は反映の後に main で 1 回。`registerCategory`・`removeCategory` の `async` 版を足す** / B: 今のまま | **A**（写す） | 企画 1.4 の「全体を置き換える」「登録の前に成功を返す」を直す。iOS で actor の再入が古い集合を書き戻した（知見 5）ので、最初から FIFO にする |
| SW-23 | 1.x が OS に保存したもの（決定の文書 8.6、iOS S-P17） | A: **何もしない。1.x の通知（印が無い）は、取り消し・一覧で今と同じに扱い、クリックはホストの delegate が `didReceive` を持てばホスト、無ければライブラリのイベント（iOS 第 1 部 5.12.3 と同じ）。1.x が登録した category は SW-22 で OS から読み直すので残る。bundle id の変更（0g）はライブラリのコードが使わない** / B: 初めて入れたときに印を付け直す | **A**（写す） | 1.x の通知とホストの通知は見分けられない |
| SW-24 | ログの規則（企画 1.4・4 章、iOS S-P21） | A: **iOS と同じ: 呼ぶ所で `os.Logger` を直に呼び、補間ごとに `privacy:` を付ける。logger はファイルの `private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "<型名>")`（0g の subsystem）。関数名・識別子・件数・列挙・真偽値・エラーの case は `.public`、利用者の値は `.private`、秘密の値（Dialog の入力、通知の返信、クリップボードの本文、通知と Share の内容、パネルで選んだパス）は出さない。`mac.md` に `ios.md` と同じ例外の節を書いてから 1b に入る** / B: 今の `Log`（すべて `.public`）のまま | **A**（写す） | 企画 1.4 の「通知の返信や Dialog のファイルのパスを出している」を直す。`mac.md` の「全パラメータを出す」と秘密の値がぶつかる（企画 4 章の「`mac.md` に例外を書いてから」） |

### 3.3 1b で Swift の利用者に見える変更（移行ガイドの元）

0e・0f・0g の分は各段階の作業の記録の「2.0.0 の移行ガイドに書くこと」にある。1b の分:

| 変更 | 利用者がすること | 提案 |
|---|---|---|
| Dialog とパネルが開いている間も、`DispatchQueue.main.async` と `Task { @MainActor }` で積んだ仕事（ほかの機能の完了を含む）が走る（前は閉じるまで止まった） | 開いている間に main の仕事が走ることを前提にしないコードは直さなくてよい。「閉じるまで止まる」ことに頼っていたら直す（再入しうる） | SW-3 |
| Dialog の表示が、呼んだ回の後の run loop の回に始まる（前は main キューの次の回） | 表示の時機に頼るコードは無い見込み | SW-3 |
| 自分の Dialog が開いている間に呼んだ次の Dialog は、閉じるまで待ってから開く（前は入れ子に開いた見込み） | 何もしなくてよい | SW-3 |
| ヘルプのボタンを押しても完了は呼ばれない。`onHelp` で知らせる。`helpButtonPressed` は deprecated で常に `false` | ヘルプを完了で受けていたら `onHelp` に移す | SW-8 |
| 取り消されたとき・ホストが `abortModal` したときは `DialogError.cancelled` / `cancelledBySystem`（前は最初のボタンの成功） | 完了の失敗の分岐に足す | SW-5 |
| 4 つ目以降のボタンの番号が知らない戻り値で 0 に丸まらない（`executionFailed`） | 何もしなくてよい | SW-9 |
| `MacDialogManager` が `NSAlertDelegate` に準拠しなくなる（要求ごとの内部の delegate に移す） | manager を自分で alert の delegate に入れていたらやめる | 8.1.3 |
| `showSaveFileDialog` も空のタイトルを表示の前の失敗にする（前は確かめなかった） | 空のタイトルで呼んでいたら直す | 8.1.4 |
| `DialogError`・`ShareError`・`NotificationDomainError` の case が変わる（任意の `Error` を持たない、使われない case を消す、番号を足す） | `switch` の case を直す。`underlying` を読んでいたら `FailureDetail` を読む | 10 章 |
| 通知の delegate を `installDelegate()` で入れる。前の delegate に転送する。`setup()` は deprecated。manager は `UNUserNotificationCenterDelegate` に準拠しない | 起動の終わりまでに `installDelegate()` を呼ぶ。manager を自分で delegate に入れていたらやめる | SW-17 |
| 通知のイベントの口。`onActionReceived`・`onTextInputActionReceived` は deprecated | イベントの口に移す（両方使うと 2 度受ける） | SW-19 |
| category は OS の今の一覧を読んで変える（前はライブラリが登録したものだけで全体を置き換えた）。完了は反映の後 | ホストが自分の category を登録していても消えなくなる | SW-22 |
| `BridgeError` が消え、`Log`・`ClipboardLog` が internal になる。`IconConfiguration.from(json:)`・通知の public の UseCase と `NotificationRepositoryImpl`・`NotificationPermissionHelper` は deprecated | 使っていたら直す | SW-21 |
| ライブラリのログが秘密の値を出さなくなり、利用者の値は `.private` になる | ログを読んで処理していたら直す（そもそも契約ではない） | SW-24 |
| 通知の関数を bundle の無いプロセスから呼ぶと、落ちずに失敗を返す | 何もしなくてよい | 8.5.4 |

### 3.4 1b で直さないもの

| もの | 理由 |
|---|---|
| `cancel` と `cancelScheduled`、`cancelAll` と `cancelAllScheduled` が同じ処理 | iOS S-P16 と同じ。今の UI テストが今の動作を期待値にしている。DocC に書く |
| `update` が `identifier` を使わず `content.id` で追加する | 同上。DocC に書き、違うときはログに出す |
| 貼り付けのボタンの残る窓（view を main 以外で手放した瞬間の 1 回） | 0f の作業の記録 4.5。親の判断で致命的でないとした |
| Share のサービスを名指しする口の C の名前 | 第 2 部 |

### 3.5 不足前提

| ID | 不足している前提 | 扱い |
|---|---|---|
| G-1 | A' で入ったアラートとパネルが、全画面・別の Space・複数の画面でも今と同じに出るか | 1b の UI テストと VM で確かめる（14 章の MM-1） |
| G-2 | 同じ回に 2 つの Share を呼んだときの popover の振る舞い | 14 章の MM-5 |
| G-3 | sandbox のホストで、パネルで選んだファイルのパスを後から読めるか（1a-4） | 1b の前に 1a-4 を流す。パスで足りなければ、結果に security-scoped bookmark を足すかを決め直す（第 1 部 MP1-16） |
| G-4 | 通知の転送そのもの（前の delegate がいるとき） | 1b のテストと 2c の Unity で確かめる（D-7 の確定の注） |
| G-5 | `didReceive` が `installDelegate()` より前に来る構成（Unity が後から入れる場合など） | 第 1 部 1.4 の契約の外。1b で 1 回測って記録する |

## 4. 方針の適用の確かめ

### 4.1 共通の方針（`common.md`）

| 方針 | この設計での当て方 |
|---|---|
| Clean Architecture の層 | Dialog を Domain・Application・Presentation に分ける（企画 3 章）。AppKit は Presentation だけ |
| system の Delegate は 1 クラスだけが持つ | 通知の delegate は内部の proxy だけ（SW-17）。Share の delegate は `SharePickerPresenter` だけ（今のまま） |
| system の `Error` を Domain に保持しない | `FailureDetail` に正規化する（10 章） |
| 公開の入口は Manager | 取り消しも Manager の口（SW-2） |
| ロジックを重複させない | 表示の手順を 1 か所に（SW-3）、今の口を新しい芯の上に（SW-7） |

### 4.2 macOS の方針（`mac.md`）

| 方針 | 当て方 |
|---|---|
| ログ（全パラメータ） | SW-24 で秘密の値の例外を足す |
| callback 版と `async throws` 版 | 通知の操作に `async throws` 版を足す（8.5.2）。Dialog と Share も新しい口に両方 |
| Main Actor の分離 | AppKit を触るものは `@MainActor`。表示の口はどのスレッドから呼んでもよい（今と同じ） |
| Objective-C の節 | 段階 3 で外す（D-10） |

## 5. 既存実装の差分

### 5.1 ブリッジにしか無いもの（企画 1.2）と移す先

| 機能 | ブリッジにしか無いもの | 移す先 |
|---|---|---|
| 共通 | JSON の形式と解析・組み立て | 移さない（C ABI は型にする） |
| Clipboard | main actor への受け渡し、引数の欠落と不正の分け方、JSON にできないときの `unknown` | 受け渡しは C ABI の受け口（第 1 部 5.6）。分け方は `ClipboardError` の今の case で足りる。`unknown` は消える（JSON が無い） |
| Dialog | `alertStyle` の文字列の変換、結果の正規化（ヘルプで `buttonIndex = -1`、パネルのキャンセルで `fileCount = -1`）、エラーを文字列 1 つに | `DialogAnswer`（SW-6）が `buttonIndex`・選んだパス・キャンセルを型で持つ。ヘルプはイベント（SW-8）。文字列の変換は C ABI の列挙の変換（第 2 部） |
| Notification | 一覧の JSON 化（予約済みは trigger を落とす）、日時の ISO 8601 化、権限の状態の文字列化、`hasPermission`、`cancel` の別名 | 一覧は型のまま返す（今の `ScheduledNotification`・`ActiveNotification`）。`hasPermission()` を Manager に足す（authorized か provisional なら真、ephemeral は macOS に無い）。日時と文字列化は C ABI（第 2 部） |
| Share | 要素の種類の変換、知らない種類と値の無い要素を黙って捨てる | 変換は C ABI。黙って捨てるのはやめ、`ShareError.invalidItem` で拒む（AP-8 の「黙って変えない」） |

### 5.2 企画 1.4 の不備と、0e〜0f で 1b に回した項目

| 項目 | 出どころ | この設計での扱い |
|---|---|---|
| Dialog が main を塞ぐ | 企画 1.4、1a-6 | SW-3 |
| ヘルプで完了が 2 回 | 企画 1.4、0e の 6 章、0e レビューの Codex C-1 | SW-8 |
| ヘルプの受け手がシングルトンの 1 つのプロパティで片付けない | 企画 1.4 | `helpButtonHandler` をやめ、要求ごとの状態に持つ（8.1.3） |
| 4 つ目以降のボタンの番号 | 企画 1.4 | SW-9 |
| `abortModal` で最初のボタンの成功になる | 1a-6 の測り直しの M4 | SW-5 |
| `NotificationRepositoryImpl` の `[weak self]` で一時の repository から完了が届かない | 0e レビューの Claude B-2、0e の 6 章 | `[weak self]` をやめ `TAG` だけを捕まえる（状態を持たないので循環しない）。8.5.1 |
| category が全体を置き換える、登録の前に成功を返す、排他が無い | 企画 1.4 | SW-22 |
| delegate を無条件に上書き、前に転送しない、`willPresent` が全部に応える、manager が公開で準拠 | 企画 1.4 | SW-17 |
| userInfo を JSON にする前に `isValidJSONObject` で確かめない | 企画 1.4 | イベントは `[String: String]`（SW-20）。deprecated の受け手の JSON は確かめてから作る |
| bundle の無いプロセスで `UNUserNotificationCenter.current()` が落ちる | 企画 1.4、1a-5 | 8.5.4 |
| Share の mouseDown、基点の固定、`alreadyInProgress` の穴、`serviceName` が表示名 | 企画 1.4 | SW-10〜SW-14 |
| ログが秘密の値を出す | 企画 1.4 | SW-24 |
| エラーの case（任意の `Error`、Dialog に番号が無い） | 企画 1.2 | 10 章 |

## 6. 実装アーキテクチャ

### 6.1 足すファイルと可視性

| ファイル（`mac/MacLibrary/MacLibrary/` から） | 可視性 | 中身 |
|---|---|---|
| `Common/Domain/PresenterSelection.swift` | public | SW-1 |
| `Common/Domain/RequestBox.swift` | public | SW-2（iOS の写し） |
| `Common/Domain/FailureDetail.swift` | public | iOS S-P7 の写し |
| `Common/Presentation/PresenterResolver.swift` | internal | `PresenterSelection` を main で window に解く。前面の判定（第 1 部 5.13） |
| `Common/Presentation/ModalPresentationQueue.swift` | internal | SW-3・SW-4 の列と取り消し |
| `Common/Presentation/ReleaseWatch.swift` | internal | iOS の写し（UIKit を使わない） |
| `Dialog/Domain/DialogRequest.swift`、`DialogAnswer.swift`、`DialogError.swift` | public | SW-6、10 章。今の `MacDialogManager.swift` の中の型を移す |
| `Dialog/Presentation/AlertPresenter.swift`、`PanelPresenter.swift` | internal | 今の `executeDialog`・`executeOpenDialog`・`executeSaveDialog` を移す |
| `Notification/Presentation/Delegate/`（`NotificationDelegateProxy`、`NotificationDelegateRouter`、`NotificationDelegateInstaller`、`CompletionOnce`） | internal | iOS の写し。AppKit の置き換えは 8.3 |
| `Notification/Presentation/Events/NotificationEventHub.swift`、`NotificationEvent.swift` | public（hub の受け手の口と型） | SW-19 |
| `Notification/Data/NotificationCategoryQueue.swift` | internal | SW-22 |
| `Clipboard/Presentation/ClipboardChangeHub.swift` | public（口） | SW-16 |

### 6.2 スレッドの規則（Swift の API）

iOS の設計書 6.2 と同じ: 表示の口・操作の口はどのスレッドから呼んでもよい。完了・イベント・handler は main で、受け付けた後はいつも非同期に（呼んだ関数の中では呼ばない）。`@MainActor` の口（`installDelegate()`、イベントの口の足し外し、`launchResponse()`、Clipboard の全部）は main からだけ。

macOS で足す規則: **Dialog とパネルが開いている間も、完了とイベントは届く**（SW-3）。ライブラリの完了の中から次の Dialog を呼んでよい（列に積まれる）。

### 6.3 共通の部品

#### 6.3.1 `PresenterSelection` と `PresenterResolver`

`.keyOrMainWindow` は今の探し方（`NSApp.keyWindow ?? NSApp.mainWindow`）。window が無ければ表示の失敗（`noPresenter`）。`.foreground` は第 1 部 MP1-11 の定義（アプリが active で、key か main の window があり、その window が見えていて最小化されていない）。満たさなければ `notForeground`。`.window(_:)` は closure を main で 1 回呼ぶ。Dialog はアプリモーダルなので window は「表示の前の前面の確かめ」にだけ使い、アラートは window に付けない（シートにしない。D-8）。

#### 6.3.2 `RequestBox`

iOS の設計書 6.3.2 を写す。`Mutex` の状態（開・閉）と、閉じたときに main に積む処理の 1 つの枠。

#### 6.3.3 表示の手順（`ModalPresentationQueue`）

```
要求（どのスレッドからでも）
  → main に積む（DispatchQueue.main.async。受け付けは呼び出しの順）
  → 列の末尾に入れる
  → 自分のモーダルが開いていなければ、先頭を CFRunLoopPerformBlock(main, commonModes) で始める
      → 箱が閉じていれば始めずに cancelled で完了し、次へ
      → 表示元を解く（6.3.1）。失敗なら完了し、次へ
      → runModal()（ここで入れ子の run loop。main キューと main actor の仕事も走る）
      → 戻り値を DialogAnswer / DialogError に直す（SW-5、SW-9）
      → 完了を main に積む（runModal の戻りの中では呼ばない。いつも非同期）
      → 次の先頭を同じ形で始める
```

- 列は `@MainActor` の配列。受け付けと始めは main だけで行うので lock は要らない
- 取り消し（SW-4）は箱を閉じて main に積む。開いている要求なら `NSApp.modalWindow === 自分の window` のときだけ `abortModal()`
- 「前面に戻ったら閉じる」印（SW-4 の (c)）は、自分の上のモーダルが閉じた後の run loop の回（`NSApp.modalWindow` が自分に戻ったか）を、モーダルの run loop のモードで動く観測（`CFRunLoopObserver` の `beforeWaiting`）で見る。時間の Timer は使わない
- 1a-6 で測っていないもの（列の 2 つ目の始め方、(c) の観測）は 14 章の MM-2・MM-3 で測る

#### 6.3.4 解放の見張り

iOS の設計書 6.3.4 を写す。Share のピッカーとサービスに付ける（SW-12）。Dialog はライブラリが `runModal` の戻りを必ず受けるので要らない。

#### 6.3.5 `FailureDetail`

iOS S-P7 を写す（`domain` と `code`）。

## 7. 今のブリッジの約束の対応表

企画 6 章の振る舞いの集合（D-5）のうち、Swift の API に要るものを並べる。C の名前は第 2 部。

| ブリッジの約束 | Swift の API の口 |
|---|---|
| Dialog の alert（ボタン・スタイル・ヘルプ・抑止・アイコン） | `show(.alert(...))`、`onHelp` |
| ファイル・複数ファイル・フォルダー・複数フォルダーのパネル | `show(.openPanel(...))` |
| 保存のパネル | `show(.savePanel(...))` |
| Share（項目の種類の混ざった 1 回） | `share(content:presenter:anchor:completion:)` |
| 通知の表示・更新・予約・取り消し・一覧・バッジ・category・権限・状態・設定の画面 | 今の口と `async` 版（8.5） |
| 通知のアクションとテキスト入力 | `NotificationEventHub`（SW-19） |
| `NotificationHasPermission` | `hasPermission()`（5.1） |
| Clipboard の 15 関数 | 今の `MacClipboardManager` の口。監視は `ClipboardChangeHub`。取り消しは `cancelLoad` |

## 8. 機能別の詳細設計

### 8.1 Dialog

#### 8.1.1 層

| 層 | もの |
|---|---|
| Domain | `DialogRequest`、`DialogAnswer`、`DialogError`、`DialogButton`、`DialogOptions`、`OpenDialogOptions`、`IconConfiguration`（値だけ） |
| Application | `ShowDialogUseCase`（検査: タイトル、ボタン、既定のボタンの数、アイコン。今の `validateDialogOptions`） |
| Presentation | `AlertPresenter`・`PanelPresenter`（`NSAlert`・`NSOpenPanel`・`NSSavePanel` を作り `runModal`）、`ModalPresentationQueue`、`MacDialogManager`（口） |

#### 8.1.2 要求と答え

```swift
public enum DialogRequest: Sendable {
    case alert(title: String, message: String?, options: DialogOptions,
               onHelp: (@MainActor @Sendable () -> Void)?)
    case openPanel(title: String, message: String?, options: OpenDialogOptions)
    case savePanel(title: String, message: String?, nameFieldStringValue: String?,
                   allowedContentTypes: [String]?, directoryURL: URL?)
}

public enum DialogAnswer: Sendable, Equatable {
    case button(index: Int, title: String, suppressionChecked: Bool)
    case openPanel(paths: [String], directory: String)   // 空の配列は選ばずに閉じた
    case savePanel(path: String?)                        // nil は選ばずに閉じた
}
```

パネルの「キャンセル」は失敗でなく答え（今と同じく `isCancelled` の意味）。C ABI の `fileCount = -1` の扱いは第 2 部（ブリッジの食い違いを直す）。

#### 8.1.3 結果と完了

- 完了は 1 回。表示の前の失敗・取り消し・閉じた後の答えのどれか
- ヘルプは `onHelp`。押すたびに main で呼ぶ。完了とは別（SW-8）
- 要求ごとの状態（箱、`onHelp`、window）は列の要素が持つ。`NSAlertDelegate` は要求ごとの小さな delegate の型にし、`MacDialogManager` の準拠を外す（今は manager が `NSAlertDelegate`。公開の準拠の変更として 3.3 に足す）

#### 8.1.4 今の 7 つの口（SW-7）

| 口 | 載せ直した後 |
|---|---|
| `showDialog` | `show(.alert)` を呼び、答えを今の `DialogResult` に直す。ヘルプは `DialogOptions.onHelp`（足す）。`helpButtonPressed` は常に `false`（deprecated） |
| `showOpenDialog` と便利な 4 つ | `show(.openPanel)` を呼び `OpenDialogResult` に直す |
| `showSaveFileDialog` | `show(.savePanel)`。空のタイトルを確かめる（今は確かめない。3.3 に足す） |

### 8.2 Share

| 項目 | 設計 |
|---|---|
| 口 | SW-11。基点は SW-10。表示の前に前面を確かめる（`.foreground` のとき） |
| 表示 | 今の `SharePickerPresenter`（`@MainActor`）。`picker.show(relativeTo:of:preferredEdge:)` の基点を `ShareAnchor` から解く |
| 完了 | `didChoose(nil)` → 取り消し、サービスの `didShare` → 完了、`didFailToShare` → `NSUserCancelledError` なら取り消し、ほかは `presentationFailed(FailureDetail)` |
| 見張り | SW-12 |
| 同時 | SW-13 |
| 名指しのサービス | `shareViaService` は今のまま。結果の型は新しい口と同じ |

### 8.3 通知の delegate（SW-17・SW-18）

#### 8.3.1 入れる口

`installDelegate()`（`@MainActor`）: iOS の設計書 8.3.1 の手順（前の delegate を覚える → 初回の印 → `center.delegate = proxy`）を写す（知見 7）。戻り値は `installed` / `alreadyInstalled` / `reinstalled`。bundle の無いプロセスでは `UNUserNotificationCenter.current()` を呼ばずに `unavailable` を返す（8.5.4）。

#### 8.3.2 AppKit への置き換え

| iOS | macOS |
|---|---|
| `UIApplication.shared.applicationState` | 使わない（SW-18。`NSApp.isActive` は `willFinishLaunching` で既に true） |
| `UIApplication.didBecomeActiveNotification` | `NSApplication.didBecomeActiveNotification` |
| `UIApplication.shared` が無い時期（SwiftUI の `App.init`、知見 6） | `NSApp` が無い時期（`main` の中、`NSApplicationMain` / `PlayerMain` の前、SwiftUI の `App.init`）。`installDelegate()` は `NSApp` を見ずに delegate を入れ、起動の判定の受け手は `NotificationCenter.default` に登録する（`NSApp` が要らない）。1a-9 の M-5 の形 2 で、`NSApp` が無い時期に入れても動いた |
| `UIScene` の切断 | 無い |

#### 8.3.3 印

iOS P1-9 を写す（userInfo のキー `com.jonghyunkim.nativetoolkit`、値 `1`）。macOS の `NotificationContent.userInfo` は `[String: String]` なので、印の値は文字列 `"1"` にする（plist の型）。利用者の userInfo にこのキーがあれば `invalidUserInfo`。

### 8.4 通知のイベントの口（SW-19・SW-20）

iOS の設計書 8.4 を写す。違いは userInfo の型（SW-20）と起動の判定（SW-18）だけ。

### 8.5 通知の操作

#### 8.5.1 エラー

`NotificationDomainError` の `underlying: Error` の 7 つを `FailureDetail` に直す（10 章）。`NotificationRepositoryImpl` の `[weak self]` をやめる（5.2）。

#### 8.5.2 `async throws` 版

iOS S-P13・S-P26 を写す。名前は同じ（ソースの破壊的変更として 3.3 に書く。`async` の文脈で完了を書かずに呼んでいた所が組めなくなる）。

#### 8.5.3 userInfo の検査

macOS の userInfo は `[String: String]` なので property list にできないことは無い。印のキーの拒否だけ（8.3.3）。

#### 8.5.4 bundle の無いプロセス（1a-5）

全部の通知の口の入口で `Bundle.main.bundleIdentifier` が `nil` なら、`UNUserNotificationCenter.current()` を呼ばずに `NotificationDomainError.unavailableInProcess` で失敗する（完了は main で 1 回）。1a-5 で、`bundleIdentifier` で足りるか（`Bundle.main.bundleURL` が `.app` か）を確かめる。

#### 8.5.5 category

SW-22。`getNotificationCategories` で今の一覧を読み、変えて `setNotificationCategories`、読み直して確かめてから完了。

#### 8.5.6 `hasPermission()`

`getNotificationSettings` の `authorizationStatus` が authorized か provisional なら真（ブリッジと同じ）。

### 8.6 Clipboard

| 項目 | 設計 |
|---|---|
| 取り消し | SW-15。`detect*` は system の完了の前に箱が閉じたら、system の完了は捨て、`cancelled` で 1 回 |
| 監視 | SW-16 |
| 貼り付けのボタン | 今のまま（0f の 4.4・4.5 のゲート）。読み込みの取り消しは view の解放のまま |
| プライバシー | 第 1 部 5.15 の表（読み出しの種類ごとの確認と拒否）に従い、DocC に書く |

### 8.7 ログ（SW-24）

`mac.md` に足す規則は `ios.md` の「ログ」の節と同じ（subsystem だけ `com.jonghyunkim.nativetoolkit.MacLibrary`）。1b で直す今のログ: Dialog のタイトル・本文・パス（`.private` か出さない）、通知の content と返信（出さない）、Share の content（件数だけ）。Clipboard は今の `ClipboardLog` の伏せ方を `privacy:` に置き換える。

### 8.8 プライバシーマニフェスト（D-18）

入れない（D-18）。1b の終わりに理由の申告が要る API を棚卸しし（`UserDefaults`、ファイルの時刻、起動からの時間、ディスクの空き、キーボード）、使っていれば D-18 を決め直す（DoD）。

## 9. API の一覧と同期・非同期のレイヤー対応表

| 口 | 呼べるスレッド | 返し方 | Manager | UseCase | Repository / Presenter | system |
|---|---|---|---|---|---|---|
| Dialog `show(_:presenter:requestBox:completion:)` | どこでも | main で 1 回、非同期 | 非同期（列に積む） | 同期（検査） | main（`runModal` は同期、入れ子の run loop） | 同期のモーダル |
| Dialog `show(_:presenter:) async throws` | どこでも | `async` | `withCheckedThrowingContinuation` | 同期 | 同上 | 同上 |
| Dialog `cancel(_:)` | どこでも | なし（完了は要求の完了で） | 同期で箱を閉じ、main に積む | - | main | `abortModal` |
| Share `share(...)` | どこでも | main で 1 回 | 非同期 | `async` | `@MainActor` `async` | delegate |
| 通知 `installDelegate()` | main | 同期の戻り値 | `@MainActor` 同期 | - | - | delegate の代入 |
| 通知の操作（表示・予約・一覧・バッジ・権限・category） | どこでも | main で 1 回（callback）/ `async` | 非同期 | `@Sendable` の完了（今の形）と `async` | system の完了 | 非同期 |
| 通知のイベントの足し外し・`launchResponse()` | main | 同期 | `@MainActor` | - | - | - |
| Clipboard の読み書き | main（`@MainActor`） | 同期の `throws` か callback（main） | `@MainActor` | 同期 | 同期 | 同期 |
| Clipboard `detect*` | main | `async` / callback | `@MainActor` `async` | `async` | `async` | 非同期 |
| Clipboard `cancelLoad(_:)` | どこでも | なし | nonisolated | - | - | - |

## 10. ドメインエラーの一覧と C ABI への写しの規則

### 10.1 安定した case

| 型 | case（番号） | 変更 |
|---|---|---|
| `DialogError` | `invalidConfiguration`（1301）、`noButtons`（1302）、`noPresenter`（1303）、`notForeground`（1304）、`cancelled`（1305）、`cancelledBySystem`（1306）、`invalidRequest`（1307。箱の 2 回目の使用）、`executionFailed(FailureDetail?)`（1308） | `errorCode` を足す（今は無い）。範囲は機能ごとの今の範囲（通知 1001〜、Share 1401〜、Clipboard 1501〜）に合わせて 1301〜。`executionFailed(String)` の文字列を `FailureDetail` に。C の番号は別の表（`scripts/c_abi_error_numbers.json` の `dialog`: `INVALID_PARAMETER` 1、`CANCELED` 6、`CANCELED_BY_SYSTEM` 7、`NOT_FOREGROUND` 8、`SHOW_FAILED` 10 など）で、写しは 10.2 |
| `ShareError` | 今の 9 つ（1401〜1408、1499）から `presentationFailed(Error)` → `presentationFailed(FailureDetail)`、`unknown(Error)`（1499）を消す（使う所が無ければ。1b で `rg` で確かめる）。`invalidItem`（1409）と `notForeground`（1410）を足す（5.1、6.3.1） | 番号は今の `errorCode` を保つ |
| `NotificationDomainError` | `underlying: Error` の 7 つ（`permissionRequestFailed` 1003、`addFailed` 1201、`removeFailed` 1202、`queryFailed` 1203、`setBadgeFailed` 1204、`openSettingsFailed` 1205、`unknown` 1999）を `FailureDetail` に。今のライブラリの中で作る所が無い `removeFailed`・`queryFailed`・`unknown`（`rg` で定義のほかに 0 件。テストのモックは `unknown` を使う）と、`notificationNotFound`（1104）を、1b で確かめ直してから消す。`delegateNotInstalled`（1006）、`unavailableInProcess`（1007）、`invalidUserInfo`（1105）、`notForeground`（1008）を足す | 番号は今の値を保ち、足すものに新しい番号 |
| `ClipboardError` | 今のまま（1.10.0 で作り直した） | `cancelled` は今ある |

1b で実際に使われている case を `rg` で数えてから消す（iOS S-P7 の「使われない case を消す」と同じ手順）。

### 10.2 写しの規則

iOS の設計書 10.2 を写す: 1 つの case に 1 つの C の番号。`FailureDetail` は C に出さない（`ntk_last_system_code()` は 0。D-13）。

## 11. 第 1 部 9.1 の条件との照合

| 第 1 部が求めること | この設計 |
|---|---|
| 受け付けの時点で作る要求の箱と、どのスレッドからの取り消し | SW-2、SW-4、SW-15 |
| 前面の判定を `MacLibrary` に置き、受け口は方針を渡すだけ | SW-1、6.3.1 |
| 完了がちょうど 1 回（表示の失敗、取り消し、閉じた後、見張り） | 6.3.3、SW-12、SW-8 |
| Dialog が開いている間もほかの完了と取り消しが届く | SW-3 |
| 型のある結果とエラー（1 つの case に 1 つの値） | SW-6、10 章 |
| delegate を入れる口（main、冪等、`NSApp` が無い時期） | SW-17、8.3.2 |
| イベントの口（最初の登録の中で保ったものを渡す） | SW-19 |
| bundle の無いプロセスのエラー | 8.5.4 |

## 12. サンプルアプリ

iOS S-P23 と同じ形: 今のボタンと結果の行は残し（0c の UI テストの基準）、新しい口のボタンを機能ごとに足す。Dialog: `show(.alert)`（ヘルプ付き）・取り消しのボタン（開いて 1 秒後に取り消す）・開いている間に別の完了が届いたかの表示・続けて 2 つ。Share: 基点をボタンにした Share。通知: 起動の処理を `installDelegate()` とイベントの口に替え、今の受け手の経路を起動の引数で選べる形にする。足す識別子は UI テストの設計書 5.1 の一覧に足す。サンプルのログは自分の `os.Logger`（subsystem はサンプルの bundle id）。

## 13. テストの設計

### 13.1 単体テスト（`MacLibraryTests`）

| 対象 | 確かめること |
|---|---|
| `RequestBox`、`FailureDetail`、`PresenterSelection` | iOS の写しのテストを写す |
| `ModalPresentationQueue` | 表示の部分を差し替えて（AppKit を使わない偽の presenter）、FIFO、開いている間は次を始めない、閉じた箱は始めない、取り消しの (a)〜(c)、完了 1 回、完了が `runModal` の戻りの中で呼ばれない |
| Dialog の答えの直し | `runModal` の戻り値（ボタン 1〜n、n を越える値、`.abort`・`.stop`・`.cancel`）と、ライブラリが取り消したかの組み合わせ（SW-5・SW-9） |
| `NotificationDelegateRouter` | iOS の全組み合わせのテストを写す。起動の判定は SW-18（`didFinishLaunching` と `didBecomeActive` を受けたかの組み合わせ） |
| `NotificationEventHub` | iOS の写し |
| `NotificationCategoryQueue` | iOS の写し（偽の center で読み・書き・確かめの順） |
| Share の見張り | 偽のサービスの寿命で、解放されたら取り消しで 1 回 |
| bundle の無いプロセス | テストのプロセス（hostless）は bundle id を持つか分からないので、判定の関数を差し替えて確かめる |

新しいテストは単体テストの監査（U-29）を読み直してから表に載せる（`ModalPresentationQueue` の偽の presenter を使うものは載せられる見込み。本物の AppKit を使うものは `notListed`）。

### 13.2 UI テスト（`MacLibraryExampleUITests`）

UI テストの設計書に足す（UI テストの設計書の改訂として別に書く）。足す見込み: A' で開いている間に別の完了が届く、取り消しで閉じる（ホストのアラートの上では閉じない）、続けて 2 つが順に開く、ヘルプで完了が来ない、Share の基点、通知の転送（サンプルが前の delegate を持つ形）、コールドスタートの起動のきっかけ（後ろのアクションでの起動を含む）。VM の 15 と 26 で流す。

### 13.3 変える今の期待値

| テスト | 変わる理由 |
|---|---|
| Dialog のヘルプの UI テスト（D5） | 完了が来なくなる（SW-8） |
| Dialog の取り消し・閉じ方に頼るもの | SW-5 |
| 通知の起動の処理を `setup()` で行うもの | SW-17（サンプルの既定の経路が変わる） |

変えたテストは理由を記録する（DoD）。

### 13.4 全体の実行

1b の後に 15 と 26 の VM で全件を流し、0g の後の基準と比べる（企画の区切り）。

## 14. 1b で VM で測ること

| ID | 測ること | 決めるもの |
|---|---|---|
| MM-1 | A' のアラートとパネルが、全画面・別の Space・複数の画面で今と同じに出る | G-1 |
| MM-2 | 列の 2 つ目を `CFRunLoopPerformBlock` で始めたとき、1 つ目の `runModal` の戻りの後に始まる | SW-3 |
| MM-3 | 取り消しの (c)（ホストのモーダルが上にある）で、上が閉じた後に自分が閉じる | SW-4 |
| MM-4 | `abortModal` の戻り値と、ホストの `abortModal` との見分け | SW-5 |
| MM-5 | 同じ回の 2 つの Share | SW-13 |
| MM-6 | delegate を呼ばないサービスがあるか | SW-12 |
| MM-7 | 前の delegate への転送（サンプルが前の delegate を持つ形） | G-4 |
| MM-8 | `installDelegate()` を `NSApp` の無い時期（`main` の中）に呼ぶ | 8.3.2 |
| MM-9 | bundle の無いプロセス（コマンドラインのツールから通知の口を呼ぶ）で落ちない | 8.5.4 |
| MM-10 | `didReceive` が `installDelegate()` より前に来る構成 | G-5 |

## 15. 作業の順番とタスク

### 15.1 コミットの分け方

iOS S-P24 と同じ 7 つ（企画の 1b の行）: C1 共通（`PresenterSelection`、`RequestBox`、`FailureDetail`、`ModalPresentationQueue`、`ReleaseWatch`、ログの規則と `mac.md`）→ C2 Dialog → C3 Share → C4 Clipboard → C5 通知の delegate とイベント → C6 通知の操作 → C7 測りの記録と全体の実行。各コミットにライブラリ・単体テスト・サンプル・UI テスト。

### 15.2 タスク

| # | タスク | 依存 |
|---|---|---|
| T1 | `mac.md` にログの例外を書く（SW-24） | - |
| T2 | 1a-4・1a-5 を流す（G-3、8.5.4） | - |
| T3 | C1 | T1 |
| T4 | C2（MM-1〜MM-4 を含む） | T3 |
| T5 | C3（MM-5・MM-6） | T3 |
| T6 | C4 | T3 |
| T7 | C5（MM-7・MM-8・MM-10） | T3 |
| T8 | C6（MM-9） | T7 |
| T9 | C7。15・26 の VM の全件と基準の取り直し、理由の申告の棚卸し、単体テストの監査の読み直し | T4〜T8 |

## 16. リスクと緩和策

| リスク | 緩和策 |
|---|---|
| A' で開いている間に完了が走り、利用者のコードが再入する | 3.3 に書く。サンプルと UI テストで再入の形（完了の中から次の Dialog）を確かめる |
| `CFRunLoopPerformBlock` の common modes が、ホストが独自のモードで回す run loop で走らない | Unity は default のモード（1a-9 の M-8）。独自のモードのホストは契約の外として第 1 部 0.1 に書く |
| 取り消しの (c) の観測が漏れて、閉じない Dialog が残る | MM-3 で測る。漏れたら (c) を「完了だけ返して閉じない」（SW-4 の B）に下げ、DocC に書く |
| iOS の router を写すときに UIKit の前提が残る | 写す前に UIKit の参照を `rg` で 0 にし、テストを全部写す |
| category の FIFO で OS の読み書きが遅く、完了が遅れる | 完了は反映の後と約束する（今は登録の前に成功を返していた） |
| deprecated にした口を利用者が使い続ける | 移行ガイドと DocC に移り先を書く。2.x の後に消すかは別に決める |

## 17. Definition of Done

- [ ] SW-1〜SW-24 が決まり、実装が設計と一致する
- [ ] 1.2 のロジックがすべて `MacLibrary` にある（5.1）
- [ ] 5.2 の項目がすべて直っているか、直さない理由が記録されている
- [ ] Dialog が開いている間にほかの機能の完了が届き、取り消しが自分のモーダルだけを閉じ、同じ回の 2 つ目の完了がちょうど 1 回来る（VM の 15 と 26。DoD の D-8 の行）
- [ ] 通知の delegate が前の delegate に転送し、起動の終わりまでに入れる口でコールドスタートのクリックが届く
- [ ] エラー・警告 0（Xcode 26.6 と 26.3）、15 と 26 の VM で全件が通り、0g の後の基準との差は理由が記録されている
- [ ] 公開 API の差分（swiftinterface）を `results/swiftinterface/` に機能ごとに保存した
- [ ] 理由の申告が要る API の棚卸しをした
- [ ] 単体テストの監査を読み直し、別のモデルのレビューを通した

## 18. 決めること（まとめ）

SW-1〜SW-24 の 24 件。どれも推奨を置いた。とくに利用者に見てほしいもの:

| ID | 推奨 | 見てほしい理由 |
|---|---|---|
| SW-3 | ホストのモーダルの上には待たずに入れ子に開く | 待つと完了が来ないが、入れ子はホストのモーダルの上に出る |
| SW-4 | 前面が自分でないときの取り消しは、前面に戻ったら閉じる | 実装が観測に頼る（MM-3） |
| SW-8 | 今の `showDialog` もヘルプで完了を呼ばない | 今の口の振る舞いが変わる |
| SW-18 | 後ろのアクションでの起動も起動のきっかけにする | iOS と違う |
| SW-20 | イベントの userInfo は `[String: String]` | iOS は値の木 |
| SW-21 | `BridgeError` を消し、`Log`・`ClipboardLog` を internal に | 公開の削除 |
