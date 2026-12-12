# macOS ライブラリ Swift の API の補完 設計書（段階 1b）

## 基本情報

| 項目 | 内容 |
|---|---|
| 対象企画書 | `artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md`（以下「企画」）と `plans/2026-11-22-macos-c-abi-decisions.md`（以下「決定の文書」） |
| 対象段階 | 段階 1b（企画 5 章の 1b の行、4 章）。C ABI の設計書の第 1 部（`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`。以下「第 1 部」）と同じ時期に書き、第 1 部 9.1 の条件を満たすように書く |
| 対象 OS | macOS 15.0 以降（D-15）。確かめは 15 の VM（15.8.3）と 26 の VM（26.6.2）。この Mac ではビルドだけ（D-21 の見直し） |
| 作成日 | 2026-11-30（下書き） |
| 状態 | **決定（2026-11-30、利用者。SW-1〜SW-26 はすべて推奨のとおり。SW-18 は MM-12 の結果で親が推奨案で決め直して確定した）**。条件付きのもの（測ってから確定する）: SW-12 の保証の範囲（MM-6。1b の実装で測る）だけ。**SW-12 は MM-6 の結果（サービスの delegate は実行した object と別の object で来て、実行した object は結果の前に解放される）で前提が崩れたので、C6b（2026-11-29）で A' に決め直した（親。20.5）**。SW-4 の (c)（MM-3）、SW-13（MM-5・MM-11）、SW-26（MM-13）は 1b の前の測りで通り、確定した（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章。20.3）。レビューは v1（`reviews/2026-11-30-macos-c-abi-design-review-v1.md`。致命的 5 件を直した）と v2（`...-review-v2.md`。致命的 0 で閉じた）。指摘と直したことは 20 章 |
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
| 共通 | `PresenterSelection`（window を表示元にする）、`RequestBox`、表示の手順と待ちの列（Dialog・パネル・Share）、~~解放の見張り~~（C6b で外した。20.5）、`FailureDetail`、ログの規則（`mac.md`） |
| Dialog | A' の表示の手順、結果の型 `DialogAnswer`、要求の形 `DialogRequest`、要求ごとの取り消し（自分のモーダルだけを閉じる）、ヘルプのボタンをイベントに、エラーの番号、今の 7 つの口を新しい芯の上に載せ直す |
| Share | 基点（view と矩形）と `presenter` を受ける口、`Result<ShareResult, ShareError>` の口、要求の段階（結果は段階で受ける。20.5）、`ShareError` の安定した case |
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
| SW-1 | 表示元の選び方の型（iOS S-P1 の macOS 版。**v2 で Dialog の既定を直した**。レビュー v1 の Claude A-1・Codex A-4） | A: **`public struct PresenterSelection: Sendable`。値は `.applicationModal`（**Dialog とパネルの既定**。今と同じく window を探さず、確かめもせずに app-modal で出す）、`.keyOrMainWindow`（**Share の既定**。今の探し方: key window、無ければ main window。無ければ `noPresenter`）、`.foreground`（第 1 部 MP1-11 の前面。C ABI の受け口が渡す。Dialog でも window を求める）、`.window(_:)`（`@MainActor @Sendable () -> NSWindow?`）。Domain は AppKit を import しない（closure は `AnyObject` で持つ）** / B: 表示の口ごとに `window: NSWindow?` を足す | **A** | iOS と同じ形にすると、C ABI の受け口と移行ガイドを写せる。Dialog とパネルは app-modal で、親の window が要らない（`NSAlert.h` の `runModal`）。今の 7 つの口は window の無いアプリ（メニューバーだけ、`LSUIElement`、window を全部閉じた状態）でも出せるので、既定でそれを壊さない（企画の 1b の行の「既定は変えない」）。window を求めるのは、表示元が要る Share と、前面を確かめる C ABI の既定（`.foreground`）だけ |
| SW-2 | 要求の箱（iOS S-P2） | A: **iOS と同じ `public final class RequestBox: Sendable`（`init()` と `isClosed` だけを公開。取り消しは Manager の口）** / B: 箱に `cancel()` | **A**（写す） | 第 1 部 5.7 の手順（受け付けの時点で箱を作る）に合う |
| SW-3 | Dialog とパネルの表示の手順（D-8 A'） | A: **表示の手順を `Common/Presentation/ModalPresentationQueue`（`@MainActor`）の 1 か所に置く。要求は main に積まれた順（同じスレッドから呼んだ順。別のスレッドどうしの絶対的な順は約束しない）に FIFO に積み、先頭を `CFRunLoopPerformBlock(CFRunLoopGetMain(), kCFRunLoopCommonModes)` と `CFRunLoopWakeUp(CFRunLoopGetMain())` の対で始める（GCD のブロックの外から `runModal()` に入る。眠っている run loop を起こす）。自分のモーダルが開いている間は次を始めない（閉じたら次を同じ形で始める）。ホストのモーダルが開いているときは、その上に入れ子に開く（1a-6 の H1。待たない）** / B: ホストのモーダルが開いているときも待つ / C: Timer から入る | **A** | 1a-6 で A' の 2 つの入り方（run loop のブロック、Timer）はどちらも基準 (1) を満たした。ブロックは時間に頼らない。ホストのモーダルは、いつ閉じるか分からず長く待ちうるので待たない（1a-6 の H1 で、その上に入れ子に開いて自分だけを閉じられることを確かめた。v2 で理由を直した。Claude C-4）。自分のモーダルの間の列は、`runModal` を入れ子にすると先に閉じた外側が戻れない（AppKit の決まり）ために要る |
| SW-4 | Dialog の取り消し（D-8 の基準 (2)、iOS S-P2・P1-24。**v2 で完了と UI の終わりを分けた**。Codex B-1・A-5、Claude B-1） | A: **`cancel(_ box:)`（nonisolated）。箱を閉じ、main に積んで、完了を `DialogError.cancelled` でその場で 1 回返す（iOS と同じ。UI が閉じるのを待たない。C6b から、積む先は main の run loop の block（common modes）。20.4）。完了の後は、その要求の利用者の closure（`onHelp` を含む）を呼ばない。UI の終わりは別の内部の状態で行う: (a) まだ列の中なら始めずに外す、(b) 開いていて `NSApp.modalWindow` が自分の window なら `NSApp.abortModal()`、(c) 開いていて前面が自分でない（ホストのモーダルが上にある）なら、内部の「前面に戻ったら閉じる」印を付け、自分の上のモーダルが閉じた時点で閉じる。**どの場合もライブラリは自分の残ったモーダルを必ず閉じる責任を持つ**。決まり: **箱が閉じていれば、`runModal()` の戻り値にかかわらず結果は `cancelled`**（取り消しとボタンの戻りが重なっても、閉じた箱に当たるボタンは効かない。iOS P1-24 と同じ）** / B: (c) では閉じずに完了だけ返す（Dialog は残る） | **A** | 1a-6 の H2 は、前面が自分でないときに断ると取り消しが失われることを示した。A なら取り消しは失われず、ホストのモーダルも閉じない（基準 (2)）。B は取り消した Dialog がアプリの入力を塞ぎ続けるので許さない（v2 で、観測が漏れたら B に下げる代替案を消した。Codex A-5）。(c) の観測が MM-3 で成り立たなければ、MM-3 を未達として UI の終わり方を作り直す（B には下げない） |
| SW-5 | `runModal()` の戻り値と取り消しの結果（**v2 で表にした**。Codex B-2、Claude B-1） | A: **8.1.5 の表のとおり、alert・開くパネル・保存のパネルごとに、戻り値・箱の状態・ライブラリが閉じたか、から結果を決める。ライブラリが閉じていないのに `.abort`・`.stop` が返ったら（ホストの `abortModal`・`stopModal`）`DialogError.cancelledBySystem`。window を閉じても `runModal()` は終わらない（MM-4。閉じ方として扱わない）。パネルの `.cancel` は利用者の普通の答え（空の選択）で失敗ではない。パネルの `.abort` は `NSSavePanel.h` では「表示できなかった」の意味もあるので、`.abort` だけでホストの介入と言い切らず、区別の手がかりが無いときの既定を `cancelledBySystem` にする。ボタンの番号に直すのは `alertFirstButtonReturn` 以上でボタンの数の内の値だけ** / B: 今のまま（最初のボタンの成功） | **A** | 1a-6 の測り直しの M4 で、今は取り消しが「最初のボタン」の成功に化けると分かった。C ABI の `CANCELED` と `CANCELED_BY_SYSTEM` に写せる。MM-4（15・26）で、自分の `abortModal` もホストの `abortModal` も -1001、`stopModal` は -1000、`stopModal(withCode:)` はその値と分かった。自分とホストの `abortModal` は戻り値では分けられないので、箱の状態で分ける |
| SW-6 | 新しい Dialog の口の形（iOS S-P4。**v2 で Domain を純粋な値にした**。Codex B-8） | A: **`DialogRequest`（`alert`・`openPanel`・`savePanel` の enum）を 1 つ取る `show(_:presenter:requestBox:completion:)`（`Result<DialogAnswer, DialogError>`、main で 1 回。戻り値は無く、箱は呼ぶ側が作る）と `show(_:presenter:requestBox:) async throws -> DialogAnswer`、`cancel(_:)`。Domain の要求は AppKit の型を持たない純粋な値（`DialogStyle`（informational・warning・critical）、ボタン、抑止、アイコンの値）。今の `DialogOptions`（`NSAlert.Style`・`accessoryView: NSView?` を持つ）は Presentation に置いたまま公開を保ち、Presentation で Domain の要求に変える。`accessoryView` は Swift の今の口だけが受け、Presentation が直に alert に付ける（C ABI には出さない）。宣言は付録 A** / B: 種類ごとに口を足す | **A** | iOS と同じ形で、C ABI の Dialog の関数（第 2 部）を 1 つの口に写せる。common.md の「UI のオブジェクトをドメインの型に入れない」に合う |
| SW-7 | 今の 7 つの口（`showDialog`、`showOpenDialog`、便利な 4 つ、`showSaveFileDialog`）（iOS S-P5） | A: **形は今のまま、中を新しい芯（SW-3・SW-5）の上に載せ直す。表示元はいつも `.applicationModal`（今と同じく window を求めない。SW-1）**。表示の前の失敗は 0e のとおり main で非同期。保存のパネルも空のタイトルを確かめる / B: 今の実装のまま | **A** | 表示の手順を 1 か所にする（common.md の「ロジックを重複させない」）。A' で開いている間もほかの完了が届くことが、今の口の利用者にも効く（3.3 の変更）。window の無いアプリでも今と同じに出る（13.1 で確かめる） |
| SW-8 | ヘルプのボタン（D-8 の「ヘルプはイベントに」、0e の 6 章） | A: **新しい口: `DialogRequest.alert` に `onHelp: (@MainActor @Sendable () -> Void)?` を持たせ、ヘルプを押すたびに呼ぶ。完了は閉じたときの 1 回だけ。今の `showDialog`: ヘルプを押したときは完了を呼ばず（`helpButtonPressed == true` の成功を出さない）、`DialogOptions` に足す `onHelp` で知らせる。`helpButtonPressed` は deprecated にして常に `false`** / B: 今の `showDialog` だけは 2 回呼ぶまま | **A** | 完了がちょうど 1 回の約束（企画 1.4、0e のレビューの Codex C-1）を全部の口で守る。今の口の振る舞いが変わる（3.3） |
| SW-9 | 4 つ目以降のボタンの番号 | A: **`alertFirstButtonReturn.rawValue + n` を数えて写す（今と同じ計算）が、`n` がボタンの数を越えたら `executionFailed`。`max(0, …)` で 0 に丸めるのをやめる** / B: 今のまま | **A** | 今は 0 に丸めるので、知らない戻り値が最初のボタンに化ける（SW-5 と同じ種類） |
| SW-10 | Share の基点（企画 3.2、決定の文書 8.6。**v2 で解き方を決めた**。Codex B-4、Claude B-2） | A: **`ShareAnchor`（`.presenter`（既定。`PresenterSelection` で選んだ window の contentView 全体）か `.view(@MainActor @Sendable () -> NSView?, rect: CGRect?)`）を新しい口の引数にする。window の選び方は 6.3.1 の表（ライブラリのモーダルの window とパネルは基点にしない）。C ABI は既定だけを使う（第 2 部で矩形を足すかを決める）** / B: 基点は今の固定のまま | **A** | macOS のピッカーは基点の view が毎回要る（iOS は iPad だけ）。Swift の利用者はボタンの位置に出したい。C ABI は 2.0.0 では既定で足りる（1a-9 の M-10 で既定で出た） |
| SW-11 | Share の新しい口（iOS S-P18） | A: **`share(content:presenter:anchor:completion:)`（`Result<ShareResult, ShareError>`）と `async throws` 版。今の callback 版（4 つの値）は形を変えない** / B: 今の口に引数を足す | **A**（写す） | C ABI は型のあるエラーが要る |
| SW-12 | Share でサービスが delegate を呼ばないとき（企画 1.4。**v2 で型と段階を決めた**。Claude A-2・Codex A-2・Codex B-3。**決定（A'、2026-11-29）。C6b で MM-6 の結果により決め直した: 20.5**） | **A'（決定）: 結果は今の要求の段階（`performing`）で受け、サービスの object は照らさない。解放は合図にしない（見張りは無い）。時間では切らない。`ShareError.cancelledBySystem`（1412）は消す（作る合図が無い）。結果を報告しないサービスと、前の要求のサービスの 2 度目の報告は契約の外（20.5）** / ~~A: **要求ごとに ID と段階（`choosing`（ピッカーを出した）・`performing`（`delegateFor` でサービスを受けた）・`finished`）を持つ。見張り（iOS の `ReleaseWatch` を写す。UI を強く持たない）は `performing` のサービスの解放だけを見て、解放されたら箱だけを閉じ（nonisolated）、main で `ShareError.cancelledBySystem` で完了する。選んだ後のピッカーの解放だけでは終えない。今の要求に属さない古いサービスの delegate と解放は捨てる。時間では切らない。利用者が閉じた（`didChoose(nil)`、`NSUserCancelledError`）は今と同じ `completed: false` の成功。サービスが結果も解放も返さない経路があるかは仮説で、MM-6 の結果で保証の範囲を書く（無ければ契約の外）**~~ / B: 一定の時間で切る / C: 何もしない | **A'** | Swift の型で「利用者が閉じた」と「結果なしにサービスが消えた」を分ける（iOS の `ShareError.dismissedBySystem` と同じ考え）。C の受け口は公開の型だけで `NONE`（`completed=false`）と `CANCELED_BY_SYSTEM`（Share の表で 20）に写せる。iOS の知見 4（時間の見張りは本当の結果を上書きする）に従う |
| SW-13 | Share の同時の要求と、Dialog との順（iOS の SH-13、知見 2。**v2 で Dialog の間を、v3 で逆向きと列の進め方を決めた**。Codex B-3・v2 B-2、Claude B-2・v2 B-1） | A: **Dialog・パネル・Share を 1 つの表示の列（`ModalPresentationQueue`）で扱い、表示の枠は同時に 1 つ。枠を持つのは、Dialog とパネルは `runModal()` が戻るまで、Share はピッカーが閉じるまで（1b のレビュー v1 の Claude A-1 で直した: サービスが受けた時点（`delegateFor`）で枠を返し、結果は列の外で待つ。2 つ目の Share は列が受付の時点で `alreadyInProgress` で断る（1b のレビュー v2））か完了（選んだ・閉じた・失敗。見張りの終わりは C6b で外した）まで。枠が空いたら列の先頭を始める。Share は同時に 1 つで、受け付けて完了していない Share（列の中、ピッカーを表示中、枠を返した後にサービスが動いている間）があるときに来た 2 つ目の Share は、main での受付の時点で `alreadyInProgress` で完了を 1 回返す（1b のレビュー v2、Codex A-1: 枠とは別に「受け付けた Share」を列が持つ。同じ回でも。先に列に入った方だけを許す。呼んだ順は約束しない）。例: Dialog → Share → Dialog は、1 つ目の Dialog が閉じてから Share、Share のピッカーが閉じてから（サービスを選んだらその時点。1b のレビュー v1）2 つ目の Dialog。Dialog → Share1 → Share2 は Share2 が `alreadyInProgress`。**同時の 2 つの Share の完了は、それぞれちょうど 1 回来るが、どちらが先に来るかは保証しない**（MM-5: AppKit でも同じ回の 2 つのピッカーは 1 つしか見えず、先に `didChoose(nil)` が来る方は 15・26 の回で入れ替わった）。Share のピッカーが開いている間に呼んだ Dialog は、ピッカーが閉じるまで（サービスを選べばその時点。Share が先に完了すればその時点）待つ（ピッカーを外の操作で閉じて取り消しにしない）** / B: Share は列に入れず、Dialog の間だけ待たせる / C: Share の間の Dialog はその場で開き、ピッカーが閉じて取り消しになることを契約に書く | **A** | SH-13 の穴（2 つ目の完了が来ない）を「断っても完了を 1 回」で塞ぐ。A' で生まれる「Dialog の間の Share」と、その逆の「Share の間の Dialog」（popover は外の操作で閉じ、`didChoose(nil)` になる見込み）を同じ規則で決める。B は逆向きが決まらない。C は利用者の選びかけを黙って失う。待たせれば基点がアラートの window にならない（6.3.1）。MM-5・MM-11 で確かめた（20.3） |
| SW-14 | `serviceName` を表示名で返すか（企画 1.4） | A: **表示名のまま（`NSSharingService.title`）。DocC に「地域化される。見分けに使わない」と書く** / B: 安定した名前に直す | **A** | AppKit は選ばれたサービスの安定した名前を公開していない（`NSSharingService.Name` は名指しの口だけ） |
| SW-15 | Clipboard の要求ごとの取り消し（iOS S-P22、D-5。**v2 で貼り付けのボタンを外した**。Claude B-6、Codex B-9） | A: **時間のかかる読み込み（`detectValues`・`detectPatterns`・`detectMetadata`）に `requestBox:` を足し、`nonisolated cancelLoad(_ box:)` で取り消す。同期で終わる読み出し（`read`・`readData`・`snapshot`）は箱を受けない。貼り付けのボタンは箱を受けず、取り消しは今のまま view の寿命（0f の 4.4・4.5 のゲート）** / B: 全部に箱を足す | **A** | macOS の `MacClipboardManager` は `@MainActor` で、`read` などは main で同期に終わる（取り消す間が無い）。`detect*` は system の非同期の API で、確認の画面の間に待ちうる（決定の文書 8.6）。`makePasteButton` は C ABI の外（D-5）で、押すたびの取り消しが要る場面が無い |
| SW-16 | Clipboard の監視の受け手（企画 1.1 の「受け手は 1 つ」。**v2 で所有を決めた**。Codex B-9） | A: **`ClipboardChangeHub`（`@MainActor`）。登録は `add(scope:interval:handler:) -> ClipboardObservation`（外すと `remove`）。監視は scope ごとに 1 つで、間隔はその scope の登録の最小。最後の登録が外れたらその scope の監視を止める。今の `startObserving(scope:interval:onEvent:)` は hub の中の 1 つの「今の口の枠」の登録で、呼ぶたびにその枠だけを置き換える。`stopObserving()` はその枠だけを外す（hub のほかの登録は止めない）。両方を使うと同じイベントを 2 度受ける（DocC）** / B: 今の口を複数の受け手に変える | **A** | 通知のイベントの口（SW-19）と同じ形にすれば、C ABI の受け口は `add` / `remove` を写せる。今の口の意味（1 つの受け手を置き換える、止める）は今の口の利用者から見て変わらない |
| SW-17 | 通知の delegate を入れる口（D-4 A、D-7 B、iOS S-P8・S-P9・S-P20） | A: **`MacNotificationManager.installDelegate()`（`@MainActor`、冪等、`InstallResult` を返す）を足す。中身は iOS の proxy・router・印・1 回だけ通す包み・循環の防止・入れ直しを写し、UIKit の部分（`applicationState`、`didBecomeActiveNotification`）を AppKit に置き換える。`setup()` は `installDelegate()` を呼ぶだけにし deprecated に。manager の公開の `UNUserNotificationCenterDelegate` への準拠を外す（iOS S-P9）** / B: 今の上書きのまま | **A** | D-7 で B に決めた。router は UIKit も UserNotifications も見ないので、テストごと写せる（決定の文書 D-7） |
| SW-18 | 起動のきっかけの判定（D-7、1a-8。**v2 で起動の後の install を分け、v3 で条件付きにし、MM-12 の結果で保証の範囲を絞って確定した**。Claude B-3・v2 A-1、Codex B-5） | A: **プロセスで最初の `didReceive` が、プロセスで最初の `NSApplication.didBecomeActiveNotification` より前なら起動のきっかけ（iOS P1-22 と同じ）。`installDelegate()` の時点で `NSRunningApplication.current.isFinishedLaunching` を読み、(1) 偽（`main` の中、`NSApplication.shared` の直後、`willFinishLaunching` の中）なら、その場で `didBecomeActive` の受け手を登録して判定する。(2) 真（`didFinishLaunching` の中とその後）なら、起動のきっかけの分類は「無し」（`isLaunchResponse` はいつも偽、`launchResponse()` は `nil`）で、ふつうのイベントの配送は続ける。入れ直しは分類をやり直さない。**保証の範囲: コールドスタートの応答を起動のきっかけと分類することを保証するのは、`willFinishLaunching` まで（`main` を含む）に `installDelegate()` を呼んだときだけ**。`didFinishLaunching` 以降に入れても通知の応答は届くが、起動のきっかけとは分類しない（DocC とマニュアルに書く）。前面に出さない後ろのアクションでの起動も、macOS では止まっている状態から前面に出るので起動のきっかけにする（iOS の U-6 の絞り込みは写さない。C の印の意味が iOS と違うので `unity-native-plugin` に申し送る。第 1 部 10 章）** / B: iOS と同じく前面に出す応答だけ | **A（確定）** | 1a-8: 止まっている状態からは後ろのアクションとテキスト入力でも前面に出た。`NSApp.isActive` は `willFinishLaunching` で既に true なので使わない。**MM-12（15 の VM、9 回）: `isFinishedLaunching` は `main`・`NSApplication.shared` の直後・`willFinishLaunching` の中で偽、`didFinishLaunching` の中で 9 回とも真**（1b の前の測りの段取りの 7.1（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md`））。`didFinishLaunching` の中で入れたものを (1) と見分ける手がかりが無いので、保証を `willFinishLaunching` までに絞った（2026-11-30、親が推奨案で決め直した）。Unity の 1a-9 の形（`Main.cpp` の `PlayerMain` の前。形 1 は `willFinishLaunching` の受け手の中、形 2 は `main` で直接）はどちらも保証の内 |
| SW-19 | 通知のイベントの口（iOS S-P10〜S-P12） | A: **iOS と同じ `@MainActor` の `NotificationEventHub<Event>`（受け手が 0 の間は 32 件を保つ、期限なし、受けた順、重複を除かない）。イベントは `response`（アクション・テキスト入力・本文のクリック、`isLaunchResponse` の印）と `openSettings`。`launchResponse()` で起動のきっかけを取れる。今の `onActionReceived`・`onTextInputActionReceived` は deprecated で残し、配るときに main で呼ぶ（iOS S-P8）** / B: 今の受け手のまま | **A**（写す） | C ABI の受け口が「最初の登録の中で保ったものを受け取る」（第 1 部 5.12.7）を満たす |
| SW-20 | イベントの userInfo の形（iOS S-P11 の macOS 版。**v2 で印を外す出口と文を直した**。Claude C-2、Codex B-10） | A: **ライブラリの通知の userInfo は `[String: String]`（今の `NotificationContent.userInfo`）なので、イベントも `[String: String]` で渡す。`String` でない値が来うるのは印の無い通知（1.x の通知と、前の delegate が無いか `didReceive` を持たないときのホストの通知）だけで、その値はイベントの `userInfo` から外し、外した件数だけをログに出す（DocC と移行ガイドに書く）。印（`com.jonghyunkim.nativetoolkit`）は、すべての出口（イベント、予約済みの一覧、表示済みの一覧、deprecated の受け手の JSON）から外す。往復の条件: 一覧で得た userInfo をそのまま `show`・`update` に渡しても、予約したキーの拒否に当たらない** / B: iOS の値の木を写す | **A** | macOS の公開の型はもともと `[String: String]` で、iOS のように任意の値を入れられない。値の木を足すと、利用者が入れられない形を受け取ることになる。iOS の設計書 S-P11 と同じく、印は全部の出口から外す |
| SW-21 | ブリッジのためだけの公開（企画 1.2・4 章、知見 18。**v2 で `NotificationPermissionHelper` とサンプルのログを足した**。Claude C-1） | A: **`BridgeError` は Domain から消す（使うのはブリッジだけ。ブリッジは D-22 で組まない）。`IconConfiguration.from(json:)` は deprecated にして残す。`Log` は `internal` に（`@objcMembers` も外す）。`ClipboardLog` は `internal` に。Clipboard の public の UseCase と Repository は残す。Notification の public の UseCase、`NotificationRepositoryImpl`、`NotificationPermissionHelper` は deprecated にして残し、2.x の後で消す。サンプルは `Log` を使う 6 つのファイル（`DialogSampleView`、`ClipboardSampleView`、`MacLibraryExampleApp`、`NotificationEventLog`、`NotificationSampleView`、`ShareSampleView`）を C1 で自分の `os.Logger` に置き換える（UI テストが読む結果の行は変えない）** / B: 全部残す / C: 全部消す | **A** | 消して害の無いものだけを消し、利用者が使っている恐れがあるものは deprecated で残す。`Log` は iOS の `Log` も `internal`（iOS P1-18）で、ライブラリのログの規則を変える（SW-24）ので公開のまま残すと二重になる |
| SW-22 | category の登録と削除（iOS S-P14・S-P28、知見 5） | A: **iOS の `NotificationCategoryQueue`（プロセスで 1 つの FIFO、`Mutex`、1 つずつ「OS の今の一覧を読む → 変える → 書く → 確かめる」）を写す。（1b のレビュー v1、Codex B-1: 確かめは、ライブラリが設定するすべての値（category の id・options、action の id・題・options・テキスト入力の種類と文言）で比べ、合うまで 3 回読み直し、合わなければ成功にせず `invalidCategory`（理由つき）で失敗する。iOS はログだけ）今のメモリの配列（0e で `Mutex` に入れた）をやめ、ホストの category と再起動の前の category を消さない。完了は反映の後に main で 1 回。`registerCategory`・`removeCategory` の `async` 版を足す** / B: 今のまま | **A**（写す） | 企画 1.4 の「全体を置き換える」「登録の前に成功を返す」を直す。iOS で actor の再入が古い集合を書き戻した（知見 5）ので、最初から FIFO にする |
| SW-23 | 1.x が OS に保存したもの（決定の文書 8.6、iOS S-P17） | A: **何もしない。1.x の通知（印が無い）は、取り消し・一覧で今と同じに扱い、クリックはホストの delegate が `didReceive` を持てばホスト、無ければライブラリのイベント（iOS 第 1 部 5.12.3 と同じ）。1.x が登録した category は SW-22 で OS から読み直すので残る。bundle id の変更（0g）はライブラリのコードが使わない** / B: 初めて入れたときに印を付け直す | **A**（写す） | 1.x の通知とホストの通知は見分けられない |
| SW-24 | ログの規則（企画 1.4・4 章、iOS S-P21。**v2 で出さない値をそろえた**。Codex B-11） | A: **iOS と同じ: 呼ぶ所で `os.Logger` を直に呼び、補間ごとに `privacy:` を付ける。logger はファイルの `private let logger = Logger(subsystem: "com.jonghyunkim.nativetoolkit.MacLibrary", category: "<型名>")`（0g の subsystem）。関数名・識別子・件数・列挙・真偽値は `.public`。エラーは付随値を含まない case 名だけを `.public`（`error` 全体を補間しない。`ShareError.invalidURL(String)` などの付随値を出さない）。利用者の値（通知の identifier、category の名前）は `.private`。**出さない値**（全節で同じ）: Dialog の本文・タイトル・入力・選んだパスと保存のパス、通知の title・body・subtitle・userInfo・返信、クリップボードの本文、Share の content（件数だけ）、system の `localizedDescription`。`mac.md` に `ios.md` と同じ例外の節を書いてから 1b に入る。ログの監査のテスト（今の `ClipboardLogAuditTests`）を全機能のソースに広げる** / B: 今の `Log`（すべて `.public`）のまま | **A**（写す） | 企画 1.4 の「通知の返信や Dialog のファイルのパスを出している」を直す。`.private` で記録することと記録しないことは別の契約なので、出さない値を 1 つの集合にする |
| SW-25 | 通知の初期化で通知センターを取らない（**v2 で足し、v3 で初期化の形を直した**。Codex A-3・v2 A-1） | A: **`UNUserNotificationCenter.current()` を呼ぶのは、bundle の検査（8.5.4）を通った後の、使う時だけにする。`MacNotificationManager.shared` の初期化、use case と helper の生成、proxy と installer の生成（static を含む）は通知センターに触れない。`NotificationRepositoryImpl`（superclass の無い final class）は、通知センターを取らない**指定の** `public init()` を class の本体に置き、今の `init(center:)` は既定の引数を外して `@available(*, deprecated) public convenience init(center: UNUserNotificationCenter)` にし、中で `self.init()` に委ねる（引数は使わない）。manager は `init()` を使う。`NotificationRepositoryImpl()` と書く呼び出しは `init()` に決まり、組めたまま。MM-9 は `.shared` に初めて触れる所から確かめる** / B: 口の入口だけで確かめる | **A** | 今の `shared` は初期化で `NotificationRepositoryImpl()` を作り、既定の引数が `.current()` を評価するので、口の入口に着く前に bundle の無いプロセスで落ちる（企画 0 章の実測）。convenience の `init()` は指定の初期化（センターを要る `init(center:)`）に委ねるしかなく、センターを取らずに作れないので、指定の側をセンター無しにする（v2 の Codex A-1） |
| SW-26 | 通知の権限の要求の結果（**v2 で足し、v3 で失敗の型を今の case にした**。Codex B-6・v2 A-2） | A: **8.5.7 の表のとおり。新しい口（`requestPermission(options:presenter:completion:)` と `async throws` 版）は、拒否を `.success(false)`（失敗でない）、system の失敗を今の case `permissionRequestFailed(FailureDetail)`（1003。C の Notification の表の `AUTHORIZATION_FAILED` 20 に写す）で返す。新しい case は足さない。今の口と deprecated の helper は今の意味（拒否を `permissionDenied` の失敗）のまま。前面は求めない（第 1 部 MP1-12）。既に決まっていても要求を省かず system に渡す（後から足した options を要求できるように）** / B: iOS と同じく既決なら省く | **A** | 前面を求めないので、iOS の「既決なら要求を省く」最適化は要らない。新しい case（iOS の `authorizationFailed`）を足すと、同じ失敗に 2 つの case ができる。後ろからの要求も問い合わせが出て答えが届く（MM-13 で確かめた。20.3） |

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
| 通知の delegate を `installDelegate()` で入れる。前の delegate に転送する。`setup()` は deprecated。manager は `UNUserNotificationCenterDelegate` に準拠しない | `installDelegate()` は `applicationWillFinishLaunching` まで（`main` を含む）に呼ぶ。`applicationDidFinishLaunching` 以降に呼んでも通知の応答は届くが、コールドスタートの応答は起動のきっかけ（`isLaunchResponse`・`launchResponse()`）に分類されない。manager を自分で delegate に入れていたらやめる | SW-17、SW-18 |
| 通知のイベントの口。`onActionReceived`・`onTextInputActionReceived` は deprecated | イベントの口に移す（両方使うと 2 度受ける） | SW-19 |
| category は OS の今の一覧を読んで変える（前はライブラリが登録したものだけで全体を置き換えた）。完了は反映の後 | ホストが自分の category を登録していても消えなくなる | SW-22 |
| `BridgeError` が消え、`Log`・`ClipboardLog` が internal になる。`IconConfiguration.from(json:)`・通知の public の UseCase と `NotificationRepositoryImpl`・`NotificationPermissionHelper` は deprecated | 使っていたら直す | SW-21 |
| ライブラリのログが秘密の値を出さなくなり、利用者の値は `.private` になる | ログを読んで処理していたら直す（そもそも契約ではない） | SW-24 |
| 通知の関数を bundle の無いプロセスから呼ぶと、落ちずに失敗を返す。`MacNotificationManager.shared` に触れただけでは通知センターを取らない | 何もしなくてよい | 8.5.4、SW-25 |
| `NotificationRepositoryImpl` に通知センターを取らない指定の `init()` を足し、`init(center:)` は既定の引数を外して deprecated の convenience にする（中で `self.init()` に委ね、引数は使わない） | `NotificationRepositoryImpl()` はそのまま組める。`center:` を書いていたら外す | SW-25 |
| Dialog を取り消すと、完了は取り消した時点で `cancelled` で 1 回来る（UI が閉じるのを待たない）。完了の後は `onHelp` も呼ばれない | 完了の後に Dialog が少しの間見えることがある（ホストのモーダルが上にあるとき） | SW-4 |
| ライブラリの Dialog かパネルが開いている間に呼んだ Share は閉じてから始まり、Share のピッカーが開いている間に呼んだ Dialog はピッカーが閉じてから開く（サービスを選んだらその時点。サービスが動いている間も Dialog は開く） | 何もしなくてよい | SW-13 |
| Share の 2 つ目（同時の要求）は、同じ回でも `alreadyInProgress` で完了が 1 回来る。2 つの完了の順は保証しない | 順に頼らない | SW-13 |
| ホストのモーダルが開いている間に始めた Share は、ピッカーを出さずに `noPresenter` で完了する | ホストのモーダルを閉じてから呼ぶ | 6.3.1 |
| Share はサービスの結果を待つ（時間で切らない）。`ShareError.cancelledBySystem`（1412）は無い（C3 で足したが、作る合図が無いので C6b で消した。2.0.0 の前なので 1.x の利用者には関係ない）。弱点（契約の外）: 結果を報告しないサービスがあると、その Share は進んでいるままで以後の Share は `alreadyInProgress`。前のサービスの 2 度目の報告が次の Share のサービスが受けた後に来ると、次の Share の結果と見分けられない | 結果を待つ前提で書く。Share が長く終わらないときは、利用者に閉じてもらう | SW-12、20.5 |
| 通知の `cancelScheduled`・`cancelAllScheduled`・`removeDelivered`・`removeAllDelivered` に、完了を取る形を別の overload として足した（C ABI の第 2 部 MP2-10。2.0.0 の前に TB-0 で足した）。今の 4 つの口はそのまま残る | 何もしなくてよい（今の呼び出しも、`let f: () -> Void = manager.cancelAllScheduled` のような関数の参照もそのまま組める）。順を繋ぐなら完了を渡す形で | 第 2 部 MP2-10 |
| 時間の間隔の trigger で、0 以下・NaN・繰り返しの 60 秒未満は `invalidTrigger` で断る（前はシステムの例外でプロセスが止まった）。`NotificationTrigger.isValid` で前に確かめられる | 何もしなくてよい（今成功している呼び出しは変わらない） | 第 2 部 MP2-21 |
| `MacNotificationManager.isDelegateInstalled` を足した（どのスレッドからでも読める） | 何もしなくてよい | 第 2 部 MP2-22 |
| `NotificationDomainError.isCategoryNotReadBack` を足した（category の変更を書いたが、読み直しで見えなかった `invalidCategory` だけが真。検査の失敗は偽） | 何もしなくてよい。読み直しの失敗を分けたいときに使う（理由の文字列を比べない） | 第 2 部 MP2-23 |
| 名指しの Share に `shareViaService(content:serviceName:presenter:)`（と完了の形）を足し、前の 2 つの口（`async` の `shareViaService(content:serviceName:)` と、1.x の完了の形 `share(content:serviceName:completion:)`）を deprecated にした。新しい口は表示元を確かめ、ほかの Share が終わっていなければ `alreadyInProgress` | 新しい口に移る（表示元は `.keyOrMainWindow` か `.foreground`） | 第 2 部 MP2-20 |
| 新しい権限の要求の口は拒否を `.success(false)` で返す（今の口は今のまま失敗） | 新しい口に移るときに分岐を直す | SW-26 |
| Clipboard の監視の口（hub）を足す。今の `startObserving`・`stopObserving` は hub の 1 つの枠だけを扱う | 何もしなくてよい | SW-16 |
| 通知の一覧の userInfo から印のキーが外れる（前から外していたものは変わらない）。`String` でない値はイベントから外れる | 何もしなくてよい | SW-20 |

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
| G-6 | 未決の通知の権限を、アプリが後ろにいるときに要求したときの振る舞い | **解けた**（MM-13、15・26: 後ろでも問い合わせが通知センターに出て、許可・拒否が届き、options を足した 2 回目は問い合わせなしに system の答えがすぐ返る。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章） |
| G-7 | 別の Space・複数の画面での前面の定義（`isOnActiveSpace`） | MM-1 の期待値（6.3.1）を決めて測る |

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
| `Common/Presentation/PresenterSelection+AppKit.swift` | public | `PresenterSelection.window(_:)`（Domain から AppKit を外すため。iOS の `+UIKit` と同じ置き方。C1 で足した） |
| `Common/Presentation/PresenterResolver.swift` | internal | `PresenterSelection` を main で window に解く。前面の判定（第 1 部 5.13） |
| `Common/Presentation/ModalPresentationQueue.swift` | internal | SW-3・SW-4 の列と取り消し |
| ~~`Common/Presentation/ReleaseWatch.swift`~~ | internal | C6b で消した（使う所が無くなった。20.5） |
| `Common/Domain/MainRunLoop.swift` | internal | main の run loop の block（common modes）に積む 1 つの所（D-8 A'。C6b で足した。Dialog の取り消しの完了と列の取り消し、列の始め。20.4） |
| `Dialog/Domain/DialogRequest.swift`、`DialogAnswer.swift`、`DialogError.swift` | public | SW-6、10 章。今の `MacDialogManager.swift` の中の型を移す |
| `Dialog/Presentation/AlertPresenter.swift`、`PanelPresenter.swift` | internal | 今の `executeDialog`・`executeOpenDialog`・`executeSaveDialog` を移す |
| `Notification/Presentation/Delegate/`（`NotificationDelegateProxy`、`NotificationDelegateRouter`、`NotificationDelegateInstaller`、`CompletionOnce`） | internal | iOS の写し。AppKit の置き換えは 8.3 |
| `Notification/Presentation/Events/NotificationEventHub.swift`、`NotificationEvent.swift` | public（hub の受け手の口と型） | SW-19 |
| `Notification/Data/NotificationCategoryQueue.swift` | internal | SW-22 |
| `Clipboard/Presentation/ClipboardChangeHub.swift` | public（口） | SW-16 |

### 6.2 スレッドの規則（Swift の API）

iOS の設計書 6.2 と同じ: 表示の口・操作の口はどのスレッドから呼んでもよい。完了・イベント・handler は main で、受け付けた後はいつも非同期に（呼んだ関数の中では呼ばない）。`@MainActor` の口（`installDelegate()`、イベントの口の足し外し、`launchResponse()`、Clipboard の全部）は main からだけ。

macOS で足す規則:

1. **Dialog とパネルが開いている間も、完了とイベントは届く**（SW-3）。ライブラリの完了の中から次の Dialog を呼んでよい（列に積まれる）
2. **新しく足す `NSObject` の部分クラス（通知の proxy、要求ごとの `NSAlertDelegate`、Share の delegate の型）に `isolated deinit` を付けない。`deinit` で main actor の状態に触れない**（0f の知見: `isolated deinit` を持つ `NSObject` の部分クラスは、Swift 6 で `dealloc` の入口に main actor の検査が入り、main 以外の解放で止まる。レビュー v1 の Claude B-7）。後始末が要るなら、0f の `PasteCancellation` と同じく `NSObject` でない Swift のクラスの `isolated deinit` に置く。13.1 で main 以外で手放すテストを足す

### 6.3 共通の部品

#### 6.3.1 `PresenterSelection` と `PresenterResolver`

| 値 | 使う所 | window の解き方 | 解けないとき |
|---|---|---|---|
| `.applicationModal` | Dialog とパネルの既定（今の 7 つの口はいつもこれ） | Dialog とパネルは解かない（親の window を持たない app-modal）。**Share は受けない**（ピッカーは基点の window が要るので、黙って別の window を選ばない。2026-11-30、親が推奨案で決めた） | Dialog とパネルは失敗しない（今と同じ）。Share は表示の前に `noPresenter`（C は Share の `SHOW_FAILED` 19） |
| `.keyOrMainWindow` | Share の既定 | `NSApp.keyWindow`（ライブラリのモーダルの window とパネルでなく、`contentView` がある）→ 無ければ `NSApp.mainWindow`（同じ条件） | `noPresenter` |
| `.foreground` | C ABI の受け口が渡す（Dialog・パネル・Share） | 第 1 部 MP1-11: `NSApp.isActive` が真で、上と同じ順に選んだ window が `isVisible`・最小化されていない・`isOnActiveSpace` | アプリが active でなければ `notForeground`。active だが条件を満たす window が無ければ `notForeground` |
| `.window(_:)` | Swift の利用者 | closure を main で 1 回呼ぶ。返した window が `nil`、ライブラリのモーダルの window、`contentView` の無い window なら解けない | `noPresenter` |

- **モーダルの window を基点にしない**（MM-11b: アラートの間に出したピッカーは、key window がアラートの window で、そこを基点にしてアラートが閉じるときに `didChoose(nil)` で閉じた）。`.keyOrMainWindow`・`.foreground` は、`NSApp.modalWindow` と、`NSPanel`（アラートとパネルの window）を候補から外す。ライブラリの Dialog とパネルの間は、表示の列で Share が後ろに回るので起きない（SW-13）。**起きうるのは、ホストのモーダル（ホストが自分で `runModal` したアラートやパネル）が開いている間に Share を始めるとき**で、そのときは候補から外したうえで、`NSApp.modalWindow` があればピッカーを出さずに `noPresenter`（C は Share の `SHOW_FAILED` 19）で完了する（app-modal の間は出しても選べず、モーダルが閉じるときに取り消しになるため）
- `ShareAnchor.view(...)` で view を渡したときは、その view の `window` を表示元にし、上の表の条件（`.foreground` のときは前面の条件）を当てる。view の window と `presenter` で選んだ window が違うときは view の window を使う（基点の view が正しい）
- 別の Space・複数の画面の期待値（MM-1）: `.foreground` は `isOnActiveSpace` の window だけを選び、ほかの Space にしか window が無ければ `notForeground`。複数の画面では、key window がある画面に出す（画面を選ばない）

#### 6.3.2 `RequestBox`

iOS の設計書 6.3.2 を写す。`Mutex` の状態（開・閉）と、閉じたときに main に積む処理の 1 つの枠。Dialog の取り消し（`canceled`）だけは main キューでなく main の run loop の block（common modes）に積む（C6b。20.4）。

#### 6.3.3 表示の手順（`ModalPresentationQueue`）

```
要求（どのスレッドからでも）
  → main に積む（DispatchQueue.main.async。受け付けは main に積まれた順）
  → 列の末尾に入れる
  → 自分のモーダルが開いていなければ、先頭を CFRunLoopPerformBlock(main, commonModes) と CFRunLoopWakeUp(main) で始める
      → 箱が閉じていれば始めずに外し（完了は取り消しの時点で返してある）、次へ
      → 表示元を解く（6.3.1。`.applicationModal` なら解かない）。失敗なら完了し、次へ
      → runModal()（ここで入れ子の run loop。main キューと main actor の仕事も走る）
      → 戻り値を 8.1.5 の表で結果に直す（箱が閉じていれば結果は cancelled で、完了は返し済み）
      → 完了を main に積む（runModal の戻りの中では呼ばない。いつも非同期）
      → 次の先頭を同じ形で始める
  Share の要素: 先頭になったらピッカーを出し、ピッカーが閉じるまで（サービスが受けた時点、か選ばずに閉じた・失敗の完了）枠を持つ。枠を空けたら次の先頭を同じ形で始める。サービスの結果は列の外で待ち、完了するまで列は 2 つ目の Share を受付で断る（SW-13。1b のレビュー v1・v2）
```

- 列は `@MainActor` の配列で、Dialog・パネル・Share の要素を持つ。表示の枠は同時に 1 つ（SW-13）。受け付けと始めは main だけで行うので lock は要らない
- **取り消し（SW-4）は 2 つの状態に分ける**: (1) 論理の完了: 箱を閉じた時点で main に積んで `cancelled` で 1 回返す（C6b から、積む先は main キューでなく main の run loop の block（common modes）。ホストが main キューの block の中からモーダルに入っていても届く。20.4）。以後その要求の利用者の closure（`onHelp`、完了）は呼ばない。(2) UI の終わり: 内部の状態で、列の中なら外し、開いていて `NSApp.modalWindow === 自分の window` なら `abortModal()`、前面が自分でなければ「前面に戻ったら閉じる」印。要求ごとの delegate と observer の寿命は、その要求の `runModal` の戻りまでとする（完了の後も UI が閉じるまで内部で持つが、利用者の値は持たない）
- 「前面に戻ったら閉じる」印は、モーダルの run loop のモードで動く観測（`CFRunLoopObserver` の `beforeWaiting`、`NSModalPanelRunLoopMode` と common modes に登録）で、`NSApp.modalWindow` が自分に戻ったかを、閉じる直前にもう一度確かめてから閉じる。観測は要求ごとに付け、閉じたら外す。時間の Timer は使わない
- (c) の UI は、上のホストのモーダルが閉じるまで画面に残る（入力はホストのモーダルが受けている間なので、塞がれるのはホストのモーダルの間だけ）。第 1 部 5.13.2 と DocC に書く
- 1a-6 で測っていないもの（列の 2 つ目の始め方と始まるまでの時間、(c) の観測）は 14 章の MM-2・MM-3 で測り、どちらも通った（20.3）。(c) が成り立たなければ MM-3 を未達とし、UI の終わり方を作り直す（取り消した Dialog を残す形には下げない）

#### 6.3.4 解放の見張り

iOS の設計書 6.3.4 を写す。Share のピッカーとサービスに付ける（SW-12）。Dialog はライブラリが `runModal` の戻りを必ず受けるので要らない。

**C6b（2026-11-29）で外した**: macOS 26 では実行した service の object が結果の前に解放され、結果は別の object で来る（MM-6）ので、解放を「結果なしに終わった」合図にできない。使う所が無くなったので `ReleaseWatch` を消した（20.5）。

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
| Domain | `DialogRequest`、`DialogAnswer`、`DialogError`、`DialogStyle`、`DialogButton`（今の公開の型。もとから AppKit の型を持たない）、`DialogSuppression`、`OpenDialogOptions`（今の公開の型。もとから AppKit の型を持たない値だけなので Domain に移す。名前と形は変えない）、アイコンの値（`IconConfiguration` の値の部分）。AppKit を import しない |
| Application | `ShowDialogUseCase`（検査: タイトル、ボタン、既定のボタンの数、アイコン。今の `validateDialogOptions`） |
| Presentation | `AlertPresenter`・`PanelPresenter`（`NSAlert`・`NSOpenPanel`・`NSSavePanel` を作り `runModal`）、`ModalPresentationQueue`、要求ごとの `NSAlertDelegate`、今の公開の `DialogOptions`（`NSAlert.Style` と `accessoryView: NSView?` を持つので Presentation に置いたまま公開を保ち、`DialogRequest.alert` に変える。`accessoryView` は Presentation が直に alert に付ける） |
| Manager | `MacDialogManager`（口。Presentation と Application を組み合わせる） |

#### 8.1.2 要求と答え

宣言は 19 章（付録 A）と同じ（v3 で 1 つにそろえた。Codex v2 B-1）。

```swift
public enum DialogRequest: Sendable {
    case alert(title: String, message: String?, style: DialogStyle, buttons: [DialogButton],
               suppression: DialogSuppression?, icon: IconConfiguration?,
               onHelp: (@MainActor @Sendable () -> Void)?)
    case openPanel(title: String, message: String?, options: OpenDialogOptions)   // OpenDialogOptions は Domain の純粋な値
    case savePanel(title: String, message: String?, nameFieldStringValue: String?,
                   allowedContentTypes: [String]?, directoryURL: URL?)
}

public enum DialogAnswer: Sendable, Equatable {
    case button(index: Int, title: String, suppressionChecked: Bool)
    case openPanel(paths: [String], directory: String)   // 空の配列は選ばずに閉じた
    case savePanel(path: String?)                        // nil は選ばずに閉じた
}
```

今の `showDialog(title:message:options:completion:)` は、`DialogOptions` を Presentation で `DialogRequest.alert` に変える（`alertStyle` → `DialogStyle`、`accessoryView` は変えずに直に付ける）。パネルの「キャンセル」は失敗でなく答え（今と同じく `isCancelled` の意味）。C ABI の `fileCount = -1` の扱いは第 2 部（ブリッジの食い違いを直す）。

#### 8.1.3 結果と完了

- 完了は 1 回。表示の前の失敗・取り消し・閉じた後の答えのどれか
- ヘルプは `onHelp`。押すたびに main で呼ぶ。完了とは別（SW-8）
- 要求ごとの状態（箱、`onHelp`、window）は列の要素が持つ。`NSAlertDelegate` は要求ごとの小さな delegate の型にし、`MacDialogManager` の準拠を外す（今は manager が `NSAlertDelegate`。公開の準拠の変更として 3.3 に足す）

#### 8.1.4 今の 7 つの口（SW-7）

表示元はいつも `.applicationModal`（window を求めない）。

| 口 | 載せ直した後 |
|---|---|
| `showDialog` | `show(.alert)` を呼び、答えを今の `DialogResult` に直す。ヘルプは `DialogOptions.onHelp`（足す）。`helpButtonPressed` は常に `false`（deprecated） |
| `showOpenDialog` と便利な 4 つ | `show(.openPanel)` を呼び `OpenDialogResult` に直す |
| `showSaveFileDialog` | `show(.savePanel)`。空のタイトルを確かめる（今は確かめない。3.3 に足す） |

#### 8.1.5 `runModal()` の戻り値の表（SW-4・SW-5）

**箱が閉じていれば（ライブラリが取り消した。(b) の `abortModal` を含む）、戻り値にかかわらず結果は `cancelled`**（完了は取り消しの時点で返し済みで、ここでは何も返さない）。下の表は箱が開いているとき（v3 で「ライブラリが閉じた」の列を消し、この注にまとめた。Claude v2 C-1）。

| 部品 | 戻り値 | 結果 |
|---|---|---|
| alert | `alertFirstButtonReturn + n`（n がボタンの数の内） | `button(index: n, …)` |
| alert | `alertFirstButtonReturn + n`（n がボタンの数の外）・知らない値（ホストの `stopModal(withCode:)` の値を含む） | `executionFailed` |
| alert | `.abort`（-1001）・`.stop`（-1000）・`.cancel` | `cancelledBySystem`（ホストの `abortModal`・`stopModal`。window を閉じても `runModal` は終わらない（MM-4）ので、この行に入らない） |
| 開くパネル | `.OK` | `openPanel(paths:directory:)` |
| 開くパネル | `.cancel` | `openPanel(paths: [], …)`（利用者が選ばずに閉じた。失敗でない） |
| 保存のパネル | `.OK` | `savePanel(path:)`（`url` が無ければ `executionFailed`） |
| 保存のパネル | `.cancel` | `savePanel(path: nil)` |
| パネル | `.abort`（-1001）・`.stop`（-1000） | `cancelledBySystem`（`.abort` は「表示できなかった」の意味もある（`NSSavePanel.h`）が、区別の手がかりが無いので既定にする。表示できなかったと分かる場合（`runModal` に入る前に window が作れなかった、など）だけ `executionFailed`（C の `SHOW_FAILED`）。MM-4 で値を確かめた） |
| パネル | 知らない値（`stopModal(withCode:)` の値を含む） | `executionFailed` |

window を閉じる（`close()`）だけでは、alert・開くパネル・保存のパネルのどれも `runModal()` が終わらない（MM-4、15・26 の VM で 2 回とも）。ホストが window を閉じても Dialog はモーダルのまま残り、ライブラリの完了は来ない。これは契約の外として第 1 部 0.1 に書く（ホストは `abortModal`・`stopModal` で閉じる）。

### 8.2 Share

| 項目 | 設計 |
|---|---|
| 口 | SW-11。基点は SW-10。表示元は 6.3.1（既定 `.keyOrMainWindow`、C ABI は `.foreground`） |
| 表示 | 今の `SharePickerPresenter`（`@MainActor`）。`picker.show(relativeTo:of:preferredEdge:)` の基点を `ShareAnchor` から解く |
| 段階 | 要求ごとの ID と `choosing` → `performing` → `finished`（SW-12） |
| 完了 | `didChoose(nil)`（`choosing` の間）→ `completed: false` の成功、サービスの `didShare`（`performing` の間）→ `completed: true`、`didFailToShare`（`performing` の間）→ `NSUserCancelledError` なら `completed: false`、ほかは `presentationFailed(FailureDetail)`。~~見張り → `cancelledBySystem`~~（C6b。20.5） |
| 見張り | ~~SW-12。古い要求のサービスの delegate と解放は捨てる~~ C6b（20.5）: 見張りは無い。サービスの結果は object でなく今の要求の段階（`performing`）で受け、`performing` の要求が無いときの結果は捨てる。ピッカーの delegate は今の要求のピッカーのものだけを受ける |
| 同時 | SW-13。Dialog の間は列の後ろで待つ |
| 名指しのサービス | `shareViaService` は今のまま（段階は `performing` から）。結果の型は新しい口と同じ |

### 8.3 通知の delegate（SW-17・SW-18）

#### 8.3.1 入れる口

`installDelegate()`（`@MainActor`）: iOS の設計書 8.3.1 の手順（前の delegate を覚える → 初回の印 → `center.delegate = proxy`）を写す（知見 7）。戻り値は `installed` / `alreadyInstalled` / `reinstalled`。bundle の無いプロセスでは `UNUserNotificationCenter.current()` を呼ばずに `unavailable` を返す（8.5.4）。

#### 8.3.2 AppKit への置き換え

| iOS | macOS |
|---|---|
| `UIApplication.shared.applicationState` | 使わない（`NSApp.isActive` は `willFinishLaunching` で既に true）。起動が済んだかは `NSRunningApplication.current.isFinishedLaunching`（SW-18） |
| `UIApplication.didBecomeActiveNotification` | `NSApplication.didBecomeActiveNotification`（`NotificationCenter.default` に登録。`NSApp` が要らない） |
| `UIApplication.shared` が無い時期（SwiftUI の `App.init`、知見 6） | `NSApp` が無い時期（`main` の中、`NSApplicationMain` / `PlayerMain` の前、SwiftUI の `App.init`）。`installDelegate()` は `NSApp` を見ずに delegate を入れる。この時期は `isFinishedLaunching` が偽なので、その場で受け手を登録して判定する（SW-18 の (1)）。1a-9 の M-5 の形 2 で、`NSApp` が無い時期に入れても動いた |
| `didFinishLaunching` の中とその後に入れた（`isFinishedLaunching` が真。MM-12） | SW-18 の (2): 起動のきっかけの分類は「無し」。イベントの配送は続ける。**起動のきっかけの分類を保証するのは `willFinishLaunching` まで（`main` を含む）に入れたときだけ**（SW-18。DocC に書く） |
| `UIScene` の切断 | 無い |

#### 8.3.3 印

iOS P1-9 を写す（userInfo のキー `com.jonghyunkim.nativetoolkit`、値は文字列 `"1"`。macOS の `NotificationContent.userInfo` は `[String: String]` なので plist の文字列にする）。ライブラリが作るすべての要求（表示・予約・更新）に付ける。利用者の userInfo にこのキーがあれば `invalidUserInfo`。外す出口は SW-20 のとおり全部（イベント、予約済みの一覧、表示済みの一覧、deprecated の受け手）。往復（一覧 → `update`）で拒否に当たらないことを 13.1 で確かめる。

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

- 全部の通知の口の入口で、`Bundle.main.bundleIdentifier` が `nil` でなく、main bundle が `.app` であるかを確かめ（`NotificationProcess.hasAppBundle()`。1a-5 はふつうのコマンドラインのツールが `nil` と確かめたが、`Info.plist` を埋め込んだツールは bundle id を持つ: `xctest`（`com.apple.dt.xctest.tool`）は通知センターに触れて止まった（1b の C6b の VM）。1b の C7 で `.app` の確かめを足した。1b のレビュー v1、Claude B-2）、無ければ `UNUserNotificationCenter.current()` を呼ばずに `NotificationDomainError.unavailableInProcess` で失敗する（完了は main で 1 回。`async` 版は投げる）
- **確かめる前に通知センターを取る道を除く**（SW-25）: `MacNotificationManager.shared` の初期化、use case・helper・proxy・installer（static を含む）の生成は `.current()` を呼ばない。`NotificationRepositoryImpl` は通知センターを取らない指定の `init()` で作り、通知センターは各操作で検査の後に読む（0e で保持をやめ、計算プロパティで読む形にしてある）。`init(center:)` は既定の引数を外した deprecated の convenience で、`self.init()` に委ねる
- **入口の外の道も同じ確かめを通す**（1b のレビュー v1、Codex A-2）: deprecated の `NotificationPermissionHelper` は全部の入口で、`NotificationRepositoryImpl` は通知センターを取る直前に毎回（直に使っても、deprecated の use case を通しても）、category の queue の center（`ProvidedNotificationCategoryCenter`）も取る直前に確かめる。公開で残る道の棚卸し: Manager の口、helper の 3 つ、use case の 5 つ（repository を通る）、`NotificationRepositoryImpl` の 11 の操作。どれも bundle が無ければ通知センターに触れない
- MM-9 は、bundle の無いプロセスで `MacNotificationManager.shared` に初めて触れる所から、`installDelegate()` と全部の口を順に呼んで落ちないことを確かめる

#### 8.5.5 category

SW-22。`getNotificationCategories` で今の一覧を読み、変えて `setNotificationCategories`、読み直して確かめてから完了。

#### 8.5.7 権限の要求の結果（SW-26）

| 口 | 許可 | 拒否 | 既に決まっている | system の失敗 | bundle の無いプロセス |
|---|---|---|---|---|---|
| 新しい `requestPermission(options:presenter:completion:)` | `.success(true)` | `.success(false)`（system が「許可しない」を `granted == false` と `UNError.notificationsNotAllowed`（`UNErrorDomain` 1）の error の組で返す拒否も。2026-11-30、TB-6 の VM の CP1） | system に渡す（後から足した options を要求できる）。結果は system の答え | `.failure(.permissionRequestFailed(FailureDetail))`（1003。C は Notification の表の `AUTHORIZATION_FAILED` 20） | `.failure(.unavailableInProcess)`（C は `NOT_SUPPORTED` 3） |
| 新しい `async throws` 版 | `true` | `false` | 同上 | 投げる | 投げる |
| 今の `requestPermission(options:completion:)` | `.success(true)` | `.failure(.permissionDenied)`（今と同じ。system が error の組で返す拒否は 1.x と同じく `.failure(.permissionRequestFailed(FailureDetail))`） | 同上 | `.failure(.permissionRequestFailed(FailureDetail))` | `.failure(.unavailableInProcess)` |
| deprecated の `NotificationPermissionHelper` | 今と同じ | 今と同じ | 同上 | 今と同じ（付随値は `FailureDetail`） | 同上 |

前面は求めない（第 1 部 MP1-12）。後ろからの要求でも問い合わせが出て、許可・拒否が届く（G-6、MM-13 で確かめた）。

#### 8.5.8 `hasPermission()`

`getNotificationSettings` の `authorizationStatus` が authorized か provisional なら真（ブリッジと同じ）。

### 8.6 Clipboard

| 項目 | 設計 |
|---|---|
| 取り消し | SW-15。`detect*` は system の完了の前に箱が閉じたら、system の完了は捨て、`cancelled` で 1 回 |
| 監視 | SW-16（scope ごとに 1 つの監視、間隔は最小、最後の登録で止める、今の口は 1 つの枠） |
| 貼り付けのボタン | 今のまま（0f の 4.4・4.5 のゲート）。箱は受けない（SW-15） |
| プライバシー | 第 1 部 5.15 の表（1a-11 で確定。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章）に従い、DocC に書く。**拒否の写し方**: `detectValues`（と `detectPatterns`）で system が返す `NSCocoaErrorDomain` 67587 を `ClipboardError.detectionDenied` に写す（今の実装は `NSUserCancelledError` だけを拒否と見て、67587 を `detectionFailed` にしている。C4 で直す）。`detectMetadata` は確認なしに同じ 67587 を返した（合成の値に metadata が無いためか拒否かは分けられない）ので、`detectionDenied` と DocC に「metadata が無いときも同じ値になりうる」と書く。通常の読み出し（`read`・`readData`・`snapshot`）は拒否されるとエラーでなく値が無い（`string(forType:)` が `nil`）ので、「拒否は空と見分けられない」と DocC に書く。確認を保留している間も main は止まらない（1a-11 で 50 ms の Timer が動き続けた）ので、`detect*` の完了は利用者が答えるまで遅れうるが、ほかの完了は届く |

### 8.7 ログ（SW-24）

`mac.md` に足す規則は `ios.md` の「ログ」の節と同じ（subsystem だけ `com.jonghyunkim.nativetoolkit.MacLibrary`）。出さない値は SW-24 の集合で、全節で同じ（Dialog のタイトル・本文・入力・パスも出さない。`.private` にもしない）。エラーは付随値を含まない case 名だけ。1b で直す今のログ: Dialog（`[executeDialog] title: ...` などのタイトル・本文・パス）、通知（content と返信）、Share（content。件数だけに）、system の `localizedDescription` を補間している所。Clipboard は今の `ClipboardLog` の伏せ方を `privacy:` に置き換える。ログの監査のテストを全機能のソースに広げ、出さない値を補間していないことを照らす（0f の `ClipboardLogAuditTests` の数え方を写す）。DoD に入れる。

### 8.8 プライバシーマニフェスト（D-18）

入れない（D-18）。1b の終わりに理由の申告が要る API を棚卸しし（`UserDefaults`、ファイルの時刻、起動からの時間、ディスクの空き、キーボード）、使っていれば D-18 を決め直す（DoD）。

**1b の終わりの棚卸し（C7、2026-11-29）**: `MacLibrary` のソースと、組んだ framework（Release、arm64 と x86_64）の未定義の記号・Objective-C のクラスの参照・文字列のどれにも、5 つの種類の API は無かった（作業の記録 8.3）。D-18（入れない）のまま。

## 9. API の一覧と同期・非同期のレイヤー対応表

| 口 | 呼べるスレッド | 返し方 | Manager | UseCase | Repository / Presenter | system |
|---|---|---|---|---|---|---|
| Dialog `show(_:presenter:requestBox:completion:)` | どこでも | main で 1 回、非同期 | 非同期（列に積む） | 同期（検査） | main（`runModal` は同期、入れ子の run loop） | 同期のモーダル |
| Dialog `show(_:presenter:) async throws` | どこでも | `async` | `withCheckedThrowingContinuation` | 同期 | 同上 | 同上 |
| Dialog `cancel(_:)` | どこでも | なし（完了は要求の完了で） | 同期で箱を閉じ、main の run loop の block（common modes）に積む（C6b。完了も同じ所から） | - | main | `abortModal` |
| Share `share(...)` | どこでも | main で 1 回 | 非同期 | `async` | `@MainActor` `async` | delegate |
| 通知 `installDelegate()` | main | 同期の戻り値 | `@MainActor` 同期 | - | - | delegate の代入 |
| 通知の操作（表示・予約・一覧・バッジ・権限・category） | どこでも | main で 1 回（callback）/ `async throws`（一覧と状態の問い合わせも、bundle の検査で失敗しうるので `throws`。iOS の throws の無い問い合わせは写さない） | 非同期 | `@Sendable` の完了（今の形）と `async` | system の完了 | 非同期 |
| 通知のイベントの足し外し・`launchResponse()` | main | 同期 | `@MainActor` | - | - | - |
| Clipboard の読み書き | main（`@MainActor`） | 同期の `throws` か callback（main） | `@MainActor` | 同期 | 同期 | 同期 |
| Clipboard `detect*` | main | `async` / callback | `@MainActor` `async` | `async` | `async` | 非同期 |
| Clipboard `cancelLoad(_:)` | どこでも | なし | nonisolated | - | - | - |

## 10. ドメインエラーの一覧と C ABI への写しの規則

### 10.1 安定した case

| 型 | case（番号） | 変更 |
|---|---|---|
| `DialogError` | `invalidConfiguration`（1301）、`noButtons`（1302）、`noPresenter`（1303）、`notForeground`（1304）、`cancelled`（1305）、`cancelledBySystem`（1306）、`invalidRequest`（1307。箱の 2 回目の使用）、`executionFailed(FailureDetail?)`（1308） | `errorCode` を足す（今は無い）。範囲は機能ごとの今の範囲（通知 1001〜、Share 1401〜、Clipboard 1501〜）に合わせて 1301〜。`executionFailed(String)` の文字列を `FailureDetail` に。C の番号は別の表（`scripts/common/c_abi_error_numbers.json` の `dialog`: `INVALID_PARAMETER` 1、`CANCELED` 6、`CANCELED_BY_SYSTEM` 7、`NOT_FOREGROUND` 8、`SHOW_FAILED` 10 など）で、写しは 10.2 |
| `ShareError` | 今の 9 つ（1401〜1408、1499）から `presentationFailed(Error)` → `presentationFailed(FailureDetail)`、`unknown(Error)`（1499）を消す（使う所が無ければ。1b で `rg` で確かめる）。`invalidItem`（1409）、`notForeground`（1410）、`noPresenter`（1411）を足す（5.1、6.3.1）。~~`cancelledBySystem`（1412）~~ は C6b で消した（SW-12 の A'。20.5） | 番号は今の `errorCode` を保つ。C の番号は Share の表（`NOT_FOREGROUND` 6、`SHOW_FAILED` 19。`CANCELED_BY_SYSTEM` 20 は macOS では返さない。利用者の取り消しは `NONE` で `completed=false`。Share に `CANCELED` は無い） |
| `NotificationDomainError` | `underlying: Error` の 7 つ（`permissionRequestFailed` 1003、`addFailed` 1201、`removeFailed` 1202、`queryFailed` 1203、`setBadgeFailed` 1204、`openSettingsFailed` 1205、`unknown` 1999）を `FailureDetail` に。今のライブラリの中で作る所が無い `removeFailed`・`queryFailed`・`unknown`（`rg` で定義のほかに 0 件。テストのモックは `unknown` を使う）と、`notificationNotFound`（1104）を、1b で確かめ直してから消す。`delegateNotInstalled`（1006）、`unavailableInProcess`（1007）、`invalidUserInfo`（1105）、`notForeground`（1008）を足す | 番号は今の値を保ち、足すものに新しい番号 |
| `ClipboardError` | 今のまま（1.10.0 で作り直した） | `cancelled` は今ある |

1b で実際に使われている case を `rg` で数えてから消す（iOS S-P7 の「使われない case を消す」と同じ手順）。

### 10.2 写しの規則

iOS の設計書 10.2 を写す: 1 つの case に 1 つの C の番号。`FailureDetail` は C に出さない（`ntk_last_system_code()` は 0。D-13）。

例外（C ABI の第 2 部 MP2-16 の (4)・MP2-23、2026-11-30 に決定）: `NotificationDomainError.invalidCategory` は、読み直しで変更が見えなかった場合（書き込みは済み）だけ C の `STORAGE_FAILED`（13）に、検査の失敗は `INVALID_PARAMETER`（1）に写す。見分けは公開の読み取り `isCategoryNotReadBack`（第 2 部 TB-0b。1b の記録 11.2 の測りの後に足す）で行い、理由の文字列は比べない。

## 11. 第 1 部 9.1 の条件との照合

| 第 1 部が求めること | この設計 |
|---|---|
| 受け付けの時点で作る要求の箱と、どのスレッドからの取り消し | SW-2、SW-4、SW-15 |
| 前面の判定を `MacLibrary` に置き、受け口は方針を渡すだけ | SW-1、6.3.1 |
| 完了がちょうど 1 回（表示の失敗、取り消し、閉じた後。C6b で見張りを外した） | 6.3.3、SW-12、SW-8 |
| Dialog が開いている間もほかの完了と取り消しが届く | SW-3 |
| 型のある結果とエラー（1 つの case に 1 つの値） | SW-6、10 章 |
| delegate を入れる口（main、冪等、`NSApp` が無い時期） | SW-17、8.3.2 |
| イベントの口（最初の登録の中で保ったものを渡す） | SW-19 |
| bundle の無いプロセスのエラー | 8.5.4 |

## 12. サンプルアプリ

iOS S-P23 と同じ形: 今のボタンと結果の行は残し（0c の UI テストの基準）、新しい口のボタンを機能ごとに足す。Dialog: `show(.alert)`（ヘルプ付き）・取り消しのボタン（~~開いて 1 秒後に取り消す~~ C6b から、アラートのヘルプのボタンを押すと取り消す。20.4）・開いている間に別の完了が届いたかの表示・続けて 2 つ。Share: 基点をボタンにした Share。通知: 起動の処理を `installDelegate()` とイベントの口に替え、今の受け手の経路を起動の引数で選べる形にする。足す識別子は UI テストの設計書 5.1 の一覧に足す。サンプルのログは自分の `os.Logger`（subsystem はサンプルの bundle id）。

## 13. テストの設計

### 13.1 単体テスト（`MacLibraryTests`）

| 対象 | 確かめること |
|---|---|
| `RequestBox`、`FailureDetail`、`PresenterSelection` | iOS の写しのテストを写す |
| `ModalPresentationQueue` | 表示の部分を差し替えて（AppKit を使わない偽の presenter）、FIFO、開いている間は次を始めない、閉じた箱は始めない、取り消しの (a)〜(c)、完了 1 回、完了が `runModal` の戻りの中で呼ばれない |
| Dialog の答えの直し | `runModal` の戻り値（ボタン 1〜n、n を越える値、`.abort`・`.stop`・`.cancel`）と、ライブラリが取り消したかの組み合わせ（SW-5・SW-9） |
| `NotificationDelegateRouter` | iOS の全組み合わせのテストを写す。起動の判定は SW-18（install の時点の `isFinishedLaunching` と、その後に受けた `didBecomeActive` の組み合わせ。`isFinishedLaunching` が真なら分類は「無し」） |
| `NotificationEventHub` | iOS の写し |
| `NotificationCategoryQueue` | iOS の写し（偽の center で読み・書き・確かめの順） |
| Share の段階（C6b で見張りから替えた） | 実行した object と別の object の結果で終わる、実行した object の解放では終わらない、`choosing` の間の結果は捨てる、古い要求のピッカーの delegate は捨てる、結果の後の 2 度目の報告は捨てる（`ShareStageTests`） |
| bundle の無いプロセス | テストのプロセス（hostless）は bundle id を持つか分からないので、判定の関数を差し替えて確かめる。`MacNotificationManager` の初期化と use case の生成が通知センターに触れないこと（差し替えた取得の関数が呼ばれない）も確かめる（SW-25） |
| window の無い状態の Dialog | `.applicationModal` の要求が表示元を解かず、window が 1 つも無くても `noPresenter` にならない（偽の presenter で）。今の 7 つの口が `.applicationModal` を使うこと（SW-1・SW-7） |
| 取り消しと戻りの重なり | 箱が閉じた後に戻ったボタンの値が `cancelled` になる。完了が取り消しの時点で 1 回だけ来て、後の `runModal` の戻りで 2 回目が来ない。完了の後に `onHelp` が呼ばれない（SW-4、8.1.5） |
| 新しい `NSObject` の部分クラス | 通知の proxy、要求ごとの `NSAlertDelegate`、Share の delegate を main 以外で作って手放しても止まらない（0f の `SharePickerPresenterTests` と同じ形。6.2） |
| Share の同時の 2 つ | 2 つの完了がそれぞれちょうど 1 回来ることを確かめ、順は確かめない（MM-5。順は保証しない） |
| 印の往復 | 予約済みの一覧の userInfo に印が無く、それを `update` に渡しても `invalidUserInfo` にならない（SW-20） |
| Clipboard の hub | 2 つの登録の片方を外しても、もう片方が受け続ける。今の口の `stopObserving` が hub の登録を止めない（SW-16） |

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
| MM-1 | A' のアラートとパネルが、全画面・別の Space・複数の画面で今と同じに出る。`.foreground` の Share が 6.3.1 の期待値（別の Space だけに window があれば `notForeground`）になる | G-1、G-7 |
| MM-2 | 列の 2 つ目を `CFRunLoopPerformBlock` と `CFRunLoopWakeUp` で始めたとき、1 つ目の `runModal` の戻りの後に始まる。受け付けてから始まるまでの時間（別のスレッドから受け付けたとき、run loop が眠っているとき） | SW-3 |
| MM-3 | 取り消しの (c)（ホストのモーダルが上にある）で、上が閉じた後に自分が閉じる（**済み**: 完了は取り消しの時点、ホストが閉じた約 0.02 秒後に observer が閉じた。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章） | SW-4 |
| MM-4 | `abortModal` の戻り値と、ホストの `abortModal` との見分け（**済み**: どちらも -1001、`stopModal` は -1000、window を閉じても終わらない。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章） | SW-5 |
| MM-5 | 同じ回の 2 つの Share（**済み**: 見えるのは 1 つ、完了は 2 つとも来る、順は決まらない。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章） | SW-13 |
| MM-6 | delegate を呼ばないサービスがあるか。選んだ後のピッカーの解放、正常な結果の直後の解放、古い要求の遅い delegate、名指しのサービス、結果も解放も来ない経路（**26 で測った**（`results/probes/1b-mm6-share-services/`）: delegate は実行した object と別の object で来て、実行した object は 0.05〜0.25 秒で解放され、`didShare` はその後に来た。結果が来ない経路は見つからなかった。20.5） | SW-12 |
| MM-7 | 前の delegate への転送（サンプルが前の delegate を持つ形） | G-4 |
| MM-8 | `installDelegate()` を `NSApp` の無い時期（`main` の中）に呼ぶ | 8.3.2 |
| MM-9 | bundle の無いプロセス（コマンドラインのツールから通知の口を呼ぶ）で落ちない | 8.5.4 |
| MM-10 | `didReceive` が `installDelegate()` より前に来る構成 | G-5 |
| MM-11 | ライブラリの Dialog が開いている間に Share を呼ぶ（閉じてから始まり、基点がアラートの window にならない）。逆向き: Share のピッカーが開いている間に Dialog を呼ぶ（Share が終わってから開き、ピッカーが閉じて取り消しにならない）。混ざった順: Dialog → Share → Dialog、Dialog → Share1 → Share2（Share2 は `alreadyInProgress`） | SW-13 |
| MM-12 | `NSRunningApplication.current.isFinishedLaunching` を `main` の中・`willFinishLaunching` の中・`didFinishLaunching` の中・最初の `didBecomeActive` の後で読む（15 と 26。**15 は済んだ: `didFinishLaunching` の中で真。SW-18 はこれで保証の範囲を絞って確定した**。26 は同じ値かを確かめる）。起動の後に `installDelegate()` を呼んだとき、最初のふつうのクリックが起動のきっかけにならない。入れ直しで分類が変わらない。ふつうに起動して後ろにいる（非アクティブの）プロセスの最初の応答 | SW-18 |
| MM-13 | 未決の通知の権限を、アプリが後ろにいるときに要求する（**済み**: 後ろでも問い合わせが出て、許可・拒否が届く。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章） | SW-26、G-6 |

## 15. 作業の順番とタスク

### 15.1 コミットの分け方

iOS S-P24 と同じ 7 つ（企画の 1b の行）: C1 共通（`PresenterSelection`、`RequestBox`、`FailureDetail`、`ModalPresentationQueue`、`ReleaseWatch`、ログの規則と `mac.md`）→ C2 Dialog → C3 Share → C4 Clipboard → C5 通知の delegate とイベント → C6 通知の操作 → C7 測りの記録と全体の実行。各コミットにライブラリ・単体テスト・サンプル・UI テスト。

### 15.2 タスク

| # | タスク | 依存 |
|---|---|---|
| T1 | `mac.md` にログの例外を書く（SW-24） | - |
| T2 | 1b の前に 1a-4・1a-5 を流す（G-3、8.5.4）。**1a-11 は C4 の前に流す**（SW-15 と第 1 部 5.15 の表を決める）。1a-1・1a-2・1a-3 は 2b の前（配布の形。1b の新しい API の 26.6 → 26.3 の読み込みは C7 で確かめる） | - |
| T3 | C1（サンプルの `Log` を自分の `os.Logger` に置き換えることを含む。SW-21） | T1 |
| T4 | C2（MM-1〜MM-4 を含む） | T3 |
| T5 | C3（MM-5・MM-6） | T3 |
| T6 | C4 | T3、T2 の 1a-11 |
| T7 | C5（MM-7・MM-8・MM-10） | T3 |
| T8 | C6（MM-9） | T7 |
| T9 | C7。15・26 の VM の全件と基準の取り直し、理由の申告の棚卸し、単体テストの監査の読み直し | T4〜T8 |

## 16. リスクと緩和策

| リスク | 緩和策 |
|---|---|
| A' で開いている間に完了が走り、利用者のコードが再入する | 3.3 に書く。サンプルと UI テストで再入の形（完了の中から次の Dialog）を確かめる |
| `CFRunLoopPerformBlock` の common modes が、ホストが独自のモードで回す run loop で走らない | Unity は default のモード（1a-9 の M-8）。独自のモードのホストは契約の外として第 1 部 0.1 に書く |
| 取り消しの (c) の観測が漏れて、閉じない Dialog が残る | MM-3 で測り、通った（20.3）。1b の実装でも同じ観測を使う。成り立たなければ MM-3 を未達とし、UI の終わり方を作り直す（取り消した Dialog を残す形には下げない。レビュー v1 の Codex A-5） |
| iOS の router を写すときに UIKit の前提が残る | 写す前に UIKit の参照を `rg` で 0 にし、テストを全部写す |
| category の FIFO で OS の読み書きが遅く、完了が遅れる | 完了は反映の後と約束する（今は登録の前に成功を返していた） |
| deprecated にした口を利用者が使い続ける | 移行ガイドと DocC に移り先を書く。2.x の後に消すかは別に決める |

## 17. Definition of Done

欄の印は 2026-12-06 に付けた（中身はそれぞれの記録の日に済んでいた。欄の付け忘れ。DoD は `plans/2026-11-22-macos-c-abi-dod.md`）。

- [x] SW-1〜SW-26 が決まり、実装が設計と一致する（18 章: 2026-11-30 に利用者がすべて推奨のとおり決めた。20.4・20.5、1b の作業の記録 8.4、`results/swiftinterface/` の c1〜c6b）
- [x] 1.2 のロジックがすべて `MacLibrary` にある（5.1）（DoD の 28 行目）
- [x] 5.2 の項目がすべて直っているか、直さない理由が記録されている（1b の作業の記録 8.4。VM の全件は DoD の 22・28 行目）
- [x] Dialog が開いている間にほかの機能の完了が届き、取り消しが自分のモーダルだけを閉じ、同じ回の 2 つ目の完了がちょうど 1 回来る（VM の 15 と 26。DoD の D-8 の行）（DoD の 34 行目）
- [x] 通知の delegate が前の delegate に転送し、起動の終わりまでに入れる口でコールドスタートのクリックが届く（DoD の 31 行目）
- [x] エラー・警告 0（Xcode 26.6 と 26.3）、15 と 26 の VM で全件が通り、0g の後の基準との差は理由が記録されている（DoD の 21・22 行目。消した 10 件は `b624eed0` の許しの表）
- [x] 公開 API の差分（swiftinterface）を `results/swiftinterface/` に機能ごとに保存した（DoD の 21 行目、1b の c1〜c6b）
- [x] 理由の申告が要る API の棚卸しをした（DoD の 36 行目、1b の作業の記録 8.3）
- [x] 単体テストの監査を読み直し、別のモデルのレビューを通した（`reviews/2026-11-30-macos-c-abi-unit-audit-review-v6.md` で閉じ、最後は v12（`85ee9487`、Codex で A・B・C とも 0））

## 18. 決めること（まとめ）

SW-1〜SW-26 の 26 件。**2026-11-30 に利用者がすべて推奨のとおり決めた**（条件付きのものは基本情報の状態の行）。決めるときに見てほしかったもの:

| ID | 推奨 | 見てほしい理由 |
|---|---|---|
| SW-3 | ホストのモーダルの上には待たずに入れ子に開く | ホストのモーダルがいつ閉じるか分からず長く待ちうるので待たないが、入れ子はホストのモーダルの上に出る |
| SW-4 | 取り消しの完了はその場で返し、前面が自分でないときの UI は前面に戻ったら閉じる | 実装が観測に頼る（MM-3） |
| SW-1 | Dialog とパネルの既定は window を求めない（今と同じ） | v2 で直した |
| SW-25 | 通知の初期化で通知センターを取らない。`init(center:)` の既定を外す | 公開の宣言が変わる |
| SW-8 | 今の `showDialog` もヘルプで完了を呼ばない | 今の口の振る舞いが変わる |
| SW-18 | 後ろのアクションでの起動も起動のきっかけにする。起動のきっかけの分類を保証するのは `willFinishLaunching` まで（`main` を含む）に入れたときだけ | iOS と違う。MM-12 の結果で範囲を絞って確定した |
| SW-20 | イベントの userInfo は `[String: String]` | iOS は値の木 |
| SW-21 | `BridgeError` を消し、`Log`・`ClipboardLog` を internal に | 公開の削除 |
| SW-12（C6b の決め直し、20.5。**2026-11-29 に親が A' に決めた**） | A': 結果は段階で受け、解放を合図にしない。`ShareError.cancelledBySystem`（1412）を消し、C の Share は `CANCELED_BY_SYSTEM`（20）を返さない | 公開の case の削除。結果が来ないサービスは契約の外 |

## 19. 付録 A: 足す公開の宣言（v2 で足した。Codex B-7）

1b で実装する Swift の公開の境界。DocC の文は省く。既存の口の形は変えない（3.3 の変更を除く）。

```swift
// Common
public struct PresenterSelection: Sendable {
    public static let applicationModal: PresenterSelection   // Dialog とパネルの既定。window を求めない
    public static let keyOrMainWindow: PresenterSelection    // Share の既定
    public static let foreground: PresenterSelection         // C ABI の受け口が渡す
    public static func window(_ provider: @escaping @MainActor @Sendable () -> NSWindow?) -> PresenterSelection
}
public final class RequestBox: Sendable {
    public init()
    public var isClosed: Bool { get }                        // 1 つの箱は 1 つの要求だけ。2 回目は invalidRequest
}
public struct FailureDetail: Sendable, Equatable {
    public let domain: String
    public let code: Int
}

// Dialog
public enum DialogStyle: Sendable { case informational, warning, critical }
public enum DialogRequest: Sendable {
    case alert(title: String, message: String?, style: DialogStyle, buttons: [DialogButton],
               suppression: DialogSuppression?, icon: IconConfiguration?,
               onHelp: (@MainActor @Sendable () -> Void)?)
    case openPanel(title: String, message: String?, options: OpenDialogOptions)
    case savePanel(title: String, message: String?, nameFieldStringValue: String?,
                   allowedContentTypes: [String]?, directoryURL: URL?)
}
public struct DialogSuppression: Sendable { public init(title: String?) }
public enum DialogAnswer: Sendable, Equatable {
    case button(index: Int, title: String, suppressionChecked: Bool)
    case openPanel(paths: [String], directory: String)
    case savePanel(path: String?)
}
extension MacDialogManager {
    public func show(_ request: DialogRequest, presenter: PresenterSelection = .applicationModal,
                     requestBox: RequestBox = RequestBox(),
                     completion: @escaping @MainActor @Sendable (Result<DialogAnswer, DialogError>) -> Void)
    public func show(_ request: DialogRequest, presenter: PresenterSelection = .applicationModal,
                     requestBox: RequestBox = RequestBox()) async throws(DialogError) -> DialogAnswer
    nonisolated public func cancel(_ requestBox: RequestBox)
}
// 今の DialogOptions に足す（今の showDialog のヘルプ。SW-8）
extension DialogOptions { public var onHelp: (@MainActor @Sendable () -> Void)? { get set } }

// Share
public enum ShareAnchor: Sendable {
    case presenter
    case view(@MainActor @Sendable () -> NSView?, rect: CGRect?)
}
extension MacShareManager {
    public func share(content: ShareContent, presenter: PresenterSelection = .keyOrMainWindow,
                      anchor: ShareAnchor = .presenter,
                      completion: @escaping @MainActor @Sendable (Result<ShareResult, ShareError>) -> Void)
    public func share(content: ShareContent, presenter: PresenterSelection = .keyOrMainWindow,
                      anchor: ShareAnchor = .presenter) async throws(ShareError) -> ShareResult
    // 今の share(content:completion:)（4 つの値）は形を変えない。新しい callback 版は completion の型で呼び分ける
}

// Clipboard
extension MacClipboardManager {
    public func detectValues(_ patterns: Set<ClipboardDetectionPattern>, scope: PasteboardScope = .general,
                             requestBox: RequestBox) async throws -> ClipboardDetectedValues
    public func detectValues(_ patterns: Set<ClipboardDetectionPattern>, scope: PasteboardScope = .general,
                             requestBox: RequestBox,
                             completion: ClipboardCallbackResult<ClipboardDetectedValues>?)
    // detectPatterns・detectMetadata も同じ形
    nonisolated public func cancelLoad(_ requestBox: RequestBox)
    public var changes: ClipboardChangeHub { get }
}
@MainActor public final class ClipboardChangeHub {
    public func add(scope: PasteboardScope = .general, interval: TimeInterval = MacClipboardManager.defaultObservationInterval,
                    handler: @escaping @MainActor @Sendable (ClipboardChangeEvent) -> Void) throws -> ClipboardObservation
    public func remove(_ observation: ClipboardObservation)
}
public struct ClipboardObservation: Sendable, Hashable {}

// Notification
public enum NotificationInstallResult: Sendable { case installed, alreadyInstalled, reinstalled, unavailable }
public enum NotificationEvent: Sendable {
    case response(NotificationResponseEvent)
    case openSettings(notificationIdentifier: String?)
}
public struct NotificationResponseEvent: Sendable, Equatable {
    public let notificationIdentifier: String
    public let actionIdentifier: String
    public let userText: String?
    public let userInfo: [String: String]
    public let isLaunchResponse: Bool
}
@MainActor public final class NotificationEventHub {
    public func add(_ handler: @escaping @MainActor @Sendable (NotificationEvent) -> Void) throws(NotificationDomainError) -> NotificationEventRegistration
    public func remove(_ registration: NotificationEventRegistration)
}
public struct NotificationEventRegistration: Sendable, Hashable {}
extension MacNotificationManager {
    /// Call by `applicationWillFinishLaunching` (or earlier, in `main`) to have a cold-start response classified as the
    /// launch response. Installed later, responses are still delivered but never classified as the launch response (SW-18).
    @MainActor public func installDelegate() -> NotificationInstallResult
    @MainActor public var events: NotificationEventHub { get }
    @MainActor public func launchResponse() throws(NotificationDomainError) -> NotificationResponseEvent?
    public func hasPermission(completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void)
    public func requestPermission(options: UNAuthorizationOptions, presenter: PresenterSelection,
                                  completion: @escaping @MainActor @Sendable (Result<Bool, NotificationDomainError>) -> Void)
    // async throws 版: show・update・schedule・getScheduled・getDelivered・getAuthorizationStatus・hasPermission・
    // requestPermission・setBadgeCount・registerCategory・removeCategory（すべて throws。8.5.2、9 章）
}
// NotificationRepositoryImpl（superclass の無い final class）の本体に置く
public final class NotificationRepositoryImpl: NotificationRepository {
    public init()                                              // 指定の初期化。通知センターを取らない（SW-25）
    @available(*, deprecated, message: "The center is not used; call init().")
    public convenience init(center: UNUserNotificationCenter)  // 既定の引数を外した。self.init() に委ねる
}
// C ABI の第 2 部の TB-0 で足す（2026-11-30。第 2 部 7 章）
extension NotificationDomainError {
    public var isCategoryNotReadBack: Bool { get }  // MP2-23（TB-0b）。読み直しで見えなかった invalidCategory だけが真
}
extension MacNotificationManager {
    nonisolated public static var isDelegateInstalled: Bool { get }  // MP2-22。shared を作らない
    // MP2-10: 今の 4 つの口（完了なし）は残し、完了を取る形を別に足した（既定値なし。関数の参照を壊さない。
    // 完了を取る形は @_disfavoredOverload で、型の無い `manager.cancelAllScheduled` は今の口を指す。
    // 完了はシステムの同期の削除の呼び出しが戻った後に main で 1 回）
    @_disfavoredOverload
    public func cancelScheduled(identifier: String,
                                completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void)
    @_disfavoredOverload
    public func cancelAllScheduled(completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void)
    @_disfavoredOverload
    public func removeDelivered(identifier: String,
                                completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void)
    @_disfavoredOverload
    public func removeAllDelivered(completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void)
}
extension NotificationTrigger {
    public var isValid: Bool { get }  // MP2-21。落ちる時間の間隔（0 以下・NaN、繰り返しで 60 秒未満）だけ false
}
extension MacShareManager {
    // MP2-20: 表示元を確かめ、ピッカーと同じ受付の規則で列に入る名指しのサービス
    public func shareViaService(content: ShareContent, serviceName: String, presenter: PresenterSelection,
                                completion: @escaping @MainActor @Sendable (Result<ShareResult, ShareError>) -> Void)
    public func shareViaService(content: ShareContent, serviceName: String,
                                presenter: PresenterSelection) async throws(ShareError) -> ShareResult
    @available(*, deprecated, message: "Use shareViaService(content:serviceName:presenter:) or its completion form.")
    public func shareViaService(content: ShareContent, serviceName: String) async throws -> ShareResult
    @available(*, deprecated, message: "Use shareViaService(content:serviceName:presenter:completion:).")
    public func share(content: ShareContent, serviceName: String,
                      completion: (@MainActor @Sendable (Bool, Bool, String?, String?) -> Void)? = nil)
}
```

- `async` 版の throws は型のある throws（`throws(DialogError)` など）を推奨案にする。Xcode 26.3（Swift 6.2）で組め、C の受け口が case を取り違えない。Swift 5 の利用者は `catch` で `any Error` として受けられる
- `requestBox:` の既定（`RequestBox()`）は、取り消しの要らない呼び出しのため。取り消すなら呼ぶ側が作って渡す

## 20. レビュー v1 の指摘と直したこと

レビュー v1（`reviews/2026-11-30-macos-c-abi-design-review-v1.md`。Claude A 2（致命的 1）・B 7・C 4、Codex A 5（致命的 4）・B 11・C 2。両文書にまたがる）のうち、この文書で直したもの。

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Claude A-1 ＝ Codex A-4 | A（致命的） | SW-1・SW-7・6.3.1: Dialog とパネルの既定の表示元を `.applicationModal`（window を求めない。今と同じ）に戻した。window を求めるのは Share と `.foreground` だけ。13.1 に window の無い状態のテスト |
| Codex A-3 | A（致命的） | SW-25、8.5.4: bundle の検査の前に通知センターを取る道（`shared` の初期化、`init(center:)` の既定の引数）を除く指示を書いた。MM-9 を `.shared` から |
| Codex A-5 | A（致命的） | SW-4・6.3.3・16 章: 観測が漏れたら「完了だけ返して閉じない」に下げる代替案を消した。ライブラリは残ったモーダルを必ず閉じる |
| Claude A-2 ＝ Codex A-2 | A | SW-12、10.1: 見張りの終わりを `ShareError.cancelledBySystem` にし、利用者の取り消し（`completed: false`）と型で分けた（C6b で A' に替え、`cancelledBySystem` は消した。20.5） |
| Codex A-1 | A（致命的。第 1 部が主） | 10.1 の Share の C の番号を Share の表（6・19・20、`CANCELED` は無い）で書いた |
| Claude B-1、Codex B-1 | B | SW-4・6.3.3: 論理の完了（取り消しの時点で 1 回）と UI の終わりを分け、箱が閉じていれば戻り値にかかわらず `cancelled`、完了の後は利用者の closure を呼ばない |
| Codex B-2 | B | 8.1.5 に alert・開く・保存のパネルの戻り値の表 |
| Claude B-2 | B | SW-13・6.3.1: Dialog の間の Share は列の後ろで待つ。基点からモーダルの window を外す。MM-11 |
| Claude B-3、Codex B-5 | B | SW-18・8.3.2: 起動の後の `installDelegate()` は分類を「無し」に。`isFinishedLaunching` で分ける。iOS との印の意味の違いを申し送る。MM-12 |
| Claude B-4 | B | SW-3・6.3.3・MM-2: `CFRunLoopWakeUp` を対にする |
| Claude B-5、Codex C-2 | B / C | 15.2 の T2: 1a-11 を C4 の前に、1a-1〜1a-3 を 2b の前に |
| Claude B-6、Codex B-9 | B | SW-15・SW-16・8.6: 貼り付けのボタンを箱の対象から外し、hub の所有（scope ごと、最小の間隔、今の口の枠）を決めた |
| Claude B-7 | B | 6.2: 新しい `NSObject` の部分クラスに `isolated deinit` を付けない。13.1 に main 以外で手放すテスト |
| Codex B-3 | B | SW-12・8.2: 要求の ID と段階、古いサービスを捨てる、MM-6 を広げた |
| Codex B-4 | B | 6.3.1 の表（`isOnActiveSpace`、key window の条件、view の window）と MM-1 の期待値 |
| Codex B-6 | B | SW-26・8.5.7 の表、G-6・MM-13 |
| Codex B-7 | B | 19 章（付録 A）に公開の宣言。通知の問い合わせは `async throws` |
| Codex B-8 | B | SW-6・8.1.1: Domain を純粋な値に、今の `DialogOptions` は Presentation に置いて変換する。Manager の行を分けた |
| Codex B-10、Claude C-2 | B / C | SW-20・8.3.3: 印を全部の出口から外す、往復の条件、文を直した |
| Codex B-11 | B | SW-24・8.7: 出さない値の集合をそろえ、エラーは付随値なしの case 名だけ。ログの監査を全機能に |
| Claude C-1 | C | SW-21: `NotificationPermissionHelper` を足し、サンプルの `Log` の置き換えを C1 に |
| Claude C-4 | C | SW-3 の理由を直した |
| Claude C-3、Codex C-1 | C | 第 1 部で直した |

### 20.1 レビュー v2（確かめ）の指摘と直したこと

レビュー v2（`reviews/2026-11-30-macos-c-abi-design-review-v2.md`。Claude A 1（致命的でない）・B 1・C 1、Codex A 2（致命的 0）・B 3・C 2）。致命的な A が 0 なので、利用者の指示で v2 で閉じた。

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Claude A-1 | A | SW-18 を条件付きにし、MM-12 で `didFinishLaunching` の中の `isFinishedLaunching` を測ってから確定する。真なら手がかりを替えるか契約を絞る |
| Codex A-1 | A | SW-25・8.5.4・付録 A: 通知センターを取らない指定の `init()` を本体に置き、`init(center:)` を deprecated の convenience にして `self.init()` に委ねる（convenience の `init()` と書いた矛盾を直した） |
| Codex A-2 | A | SW-26・8.5.7: system の失敗は今の case `permissionRequestFailed(FailureDetail)`（1003、C の 20）。新しい case は足さない |
| Claude B-1、Codex B-2 | B | SW-13・6.3.3・MM-11: Dialog・パネル・Share を 1 つの表示の列で扱い、枠は同時に 1 つ（Dialog は `runModal` の戻りまで、Share は完了まで）。Share の間の Dialog は待つ。混ざった順の結果を決めた |
| Codex B-1 | B | 8.1.1・8.1.2: 宣言を付録 A と 1 つにそろえ、`OpenDialogOptions`・`DialogButton` を Domain に、`DialogOptions` だけを Presentation に |
| Codex B-3 | B | 付録 A: 新しい Share の口の `presenter` に既定 `.keyOrMainWindow` |
| Claude C-1 | C | 8.1.5: 「ライブラリが閉じた」の列を消し、箱が閉じているときの注にまとめた |
| Codex C-1 | C | 18 章の SW-3 の理由、13.1 の router の判定の文を、SW-3・SW-18 の本文にそろえた。第 1 部の要約も直した |
| Codex C-2 | C | 8.1.5 のパネルの `.abort`: 表示できなかったと分かる場合だけ `executionFailed`（C の `SHOW_FAILED`）。第 1 部 5.13.1 も同じに |

### 20.2 MM-12 の結果による SW-18 の確定（2026-11-30）

| こと | 直したこと |
|---|---|
| MM-12（15 の VM、9 回）で `didFinishLaunching` の中の `isFinishedLaunching` が 9 回とも真だった（1b の前の測りの段取りの 7.1（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md`）） | SW-18 を「起動のきっかけの分類を保証するのは `willFinishLaunching` まで（`main` を含む）に入れたときだけ」に絞って確定し、条件付きを外した（親が推奨案で決め直した）。8.3.2 の表、3.3 の移行の行、13.1、14 章の MM-12、18 章、付録 A の `installDelegate()` の文を合わせた。第 1 部 1.4・1.2・MP1-5・DM-7・5.12 も合わせた。決定の文書の D-4 に食い違いを 1 行で記録した |

### 20.3 1b の前の測りの反映（2026-11-30）

1b の前の測り（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章。15 と 26 の VM）の結果を反映した。

| 測り | 結果 | 反映 |
|---|---|---|
| MM-2 | 列の 2 つ目は 1 つ目の戻りの約 0.008 秒後に始まり、眠った後の受け付けも 0.0003 秒以内 | SW-3 のまま |
| MM-3 | 完了は取り消しの時点、ホストが閉じた約 0.02 秒後に observer が自分を閉じた（安全の Timer に頼らない）。ホストが先に閉じた変形はその場で閉じた | SW-4 の (c) を確定した（条件付きを外した） |
| MM-4 | 自分とホストの `abortModal` は -1001、`stopModal` は -1000、`stopModal(withCode:)` はその値。**window を閉じても `runModal` は終わらない** | SW-5 と 8.1.5 の表から「window を閉じた」を外し、閉じ方として扱わないと書いた |
| MM-5 | 同じ回の 2 つのピッカーは 1 つしか見えず、完了は 2 つとも来るが、先に来る方は決まらない | SW-13 に「2 つの完了の順は保証しない」、13.1 のテストは順を確かめない |
| MM-11 | 11a: ピッカーの間にアラートを出すとピッカーが閉じて `didChoose(nil)`。11b: アラートの間に出したピッカーの基点がアラートの window | SW-13（逆向きは待つ）の理由が成り立った。6.3.1 に「モーダルの window を基点にしない」と、起きうる場面（ホストのモーダルの間の Share）と扱い（`noPresenter`）を足した |
| MM-12 | `didFinishLaunching` の中で `isFinishedLaunching` が真（15・26） | 20.2 のとおり SW-18 を確定した |
| MM-13 | 後ろでも問い合わせが出て、許可・拒否が届く | SW-26 を確定し、G-6 を解いた |
| 1a-11 | 確認は `detectValues`・`string` だけ。拒否は `NSCocoaErrorDomain` 67587 と `nil`。`detectMetadata` は確認なしに 67587。保留の間も main は止まらない | 8.6 に拒否の写し方（67587 → `detectionDenied`、今の実装の直し）、通常の読み出しの拒否は空と見分けられないこと、保留の間の振る舞いを書いた |
| 1a-5 | コマンドラインのツールは `bundleIdentifier` が `nil` で、`UNUserNotificationCenter.current()` で止まる | 8.5.4 の見分け方を `bundleIdentifier` に決めた |

### 20.4 実装中に決めたこと（1b）

| 日 | 決めたこと | 反映 |
|---|---|---|
| 2026-11-30（C1 の後、親が推奨案で決めた） | Share に `.applicationModal` を渡したときは、表示の前に `noPresenter`（C は Share の `SHOW_FAILED` 19）で完了する。ピッカーは基点の window が要るので、黙って別の window を選ばない | 6.3.1 の表、`PresenterSelection` と `PresenterResolver` の DocC と実装（C2） |
| 2026-11-29（C6b。VM の D21 の原因から。親の指示） | Dialog の取り消しの完了（`RequestBox` の `canceled`）と、列の取り消し（`ModalPresentationQueue.cancel`）は、main キューでなく main の run loop の block（`CFRunLoopPerformBlock` の common modes と `CFRunLoopWakeUp`。`MainRunLoop`）で返す。ホストが main キューの block の中から `runModal` に入ると、閉じるまで main キューが動かず、取り消しの完了がホストのモーダルの後に遅れた（26 で 4.5 秒）。D-8 A' と同じ考え。ほかの結果（ボタン・失敗）と Clipboard の取り消しは今のまま main キュー | 6.3.2、6.3.3、SW-4、9 章の表、`RequestBox.attach(cancellationOnMainRunLoop:_:)`、`MacDialogManager.cancel(_:)` の DocC、第 1 部 MP1-14 |
| 2026-11-29（C6b。VM の D19 の原因から。親の指示） | D19 のサンプルは固定の 1 秒で取り消さず、アラートのヘルプのボタンで取り消す（テストがアラートを見てから押す）。ライブラリは変えない | 12 章、サンプルの `ShowDialogThenCancel`、UI テストの D19 |
| 2026-11-29（1b の C7 の VM の直し） | 通知の bundle の確かめに「main bundle が `.app`」を足し（`NotificationProcess`）、category の center も通知センターを取る直前に確かめる。テストの初期化が黙って本物の center を選ばないよう、category のテストは偽の center を渡す | 8.5.4、第 1 部 0.1 |
| 2026-11-29（1b のレビュー v1） | Share はピッカーが閉じた時点で表示の枠を返す（Claude A-1）。起動のきっかけの判定は `didReceive` の lock の中で確定（Codex B-2）。category の確かめは全部の値で、未反映は `invalidCategory`（Codex B-1）。通知の公開の道すべてに bundle の確かめ（Codex A-2）。Clipboard の取り消しは task の始めにも確かめる（Codex A-3）、間隔の変更は見た数を保つ（Codex A-4）。ログ: pasteboard の名前は hash、UTI は `.private` か件数、Dialog のアイコンのパスは長さだけ（Codex A-1・B-3・B-4） | SW-13、SW-18、SW-22、8.5.4、8.6、SW-24、第 1 部 MP1-8・MP1-14・5.7 |
| 2026-11-29（1b のレビュー v2） | 2 つ目の Share は枠とは別に「受け付けて完了していない Share」で受付の時点で断る（Codex A-1）。**枠をピッカーが閉じた時点で返す形は、測ってから決める**（Claude B-1）: サービスがアプリの中に作成の UI（シート・popover。Messages・Notes など）を出すとき、待っていた Dialog がその上に開いて作成中の UI を塞ぐか閉じるおそれがある。VM で測り（手順は作業の記録 11 章）、壊すと分かれば枠を完了まで持つ形に戻し、そのときの弱点（結果の来ないサービスがあると Dialog・パネルも開かず完了が来ない）を第 1 部 0.1 の契約の外の行に書く。category の読み直しが合わないときの失敗は `invalidCategory` の理由 `notReadBack: ...` で、書き込みの前の検査の失敗と見分ける（Claude B-2。DocC は N20 で OS が値を整えて返さないかを測ってから）。比べ方は型付きの値で（Codex B-1）。DI の category center は必須（Codex B-2） | SW-13、6.3.3、SW-22、第 1 部 MP1-15 |
| 2026-11-30（C ABI の第 2 部の TB-0） | 第 2 部 7 章の口を足した: MP2-10（削除の 4 つの口に、完了を取る overload。今の口は残す。TB-0 の Codex v1 A-1 で、既定値の付け足しから overload に直した）、MP2-20（表示元つきの名指しの Share。前の 2 つの口（`async` と 1.x の完了の形）は deprecated）、MP2-21（`NotificationTrigger.isValid`。repository が trigger を作る前に確かめるので、Manager・deprecated の use case・repository のどの道でも断る）、MP2-22（`isDelegateInstalled`。installer の状態を `NotificationInstallState.process` に置き、`shared` を作らずに読む） | 3.3、10.2、付録 A。差は `results/swiftinterface/2026-11-30-stage2-tb0.diff` |
| 2026-11-30（TB-6 の VM の CP1。ライブラリの誤り） | 新しい権限の要求で、system が「許可しない」を `granted == false` と `UNError.notificationsNotAllowed` の error の組で返すため、拒否が `permissionRequestFailed`（C の 20）になっていた。新しい口だけ、この組（`permissionRequestFailed` の `UNErrorDomain` 1）を `.success(false)` にした。ほかの error は今のまま。今の口と deprecated の helper は 1.x と同じ（1.x の repository も error を先に見て、この組を `permissionRequestFailed` で返していた。`0e78cb5f` で確かめた。K-9）。公開の口は変わらない | 8.5.7 |
| 2026-11-30（C ABI の第 2 部の TB-0b） | MP2-23: `NotificationDomainError.isCategoryNotReadBack` を足した（`NotificationCategoryQueue` の読み直しの失敗の理由と同じとき真）。C ABI はこれで `STORAGE_FAILED` と `INVALID_PARAMETER` を分ける | 3.3、付録 A。差は `results/swiftinterface/2026-11-30-stage2-tb0b.diff` |

### 20.5 SW-12 の決め直し（C6b、MM-6 の結果。2026-11-29。**A' に決定（親）**）

**分かったこと**（26 の VM。`results/2026-11-30-macos-c-abi-stage1b-working-notes.md` の「26 で落ちた Share と Dialog の原因」と `results/probes/1b-mm6-share-services/`）:

- ピッカーで Copy を選ぶと、`delegateFor` で受けた service の object が同じ ms に解放され、解放の見張りが要求を `cancelledBySystem` で閉じた。15 ms 後に正しい `didShareItems`（Copy）が来たが捨てられた（S2・S4）
- 名指しの Mail では、`didShareItems` は実行した object と**別の object** で来て、object の同一性が合わずに捨てられた。実行した object の解放の見張りも働かず、完了が来なかった（S11）
- 名指しの Mail を 3 回: `willShare`・`didShare` はどちらも実行した object と別の object（`willShare` の object とも別）。実行した object は 0.05〜0.25 秒で解放され、`didShare` はその後に来た。結果が来ない経路は見つからなかった
- 測ったのは Mail（名指し）と Copy（ピッカー）だけ。ほかのサービス（Messages・Notes・Freeform・Journal・Reminders・AirDrop）と、利用者がサービスを取り消したときの `didFailToShare` は UI の操作が要るので測っていない（保証の範囲は「測ったサービスでは結果が来た」まで）

つまり SW-12 の A の前提（「サービスの object の解放は、結果なしに終わった合図」「古いサービスは object の同一性で見分けられる」）が macOS 26 で成り立たない。

| 案 | 中身 | 良い所 | 悪い所 |
|---|---|---|---|
| **A'（推奨）** | 結果は今の要求の**段階**で受ける: `performing` の間に来た `didShare`・`didFailToShare` を、object によらずその要求の結果にする。`choosing` の間（サービスがまだ受けていない）と、要求が無いときの結果は捨てる。ピッカーの delegate（`didChoose`・`delegateFor`）は今の要求のピッカーのものだけを受ける（ピッカーの object は同じものが来る）。**解放は合図にしない**（`ReleaseWatch` を消す）。時間では切らない。結果が来ないサービスは**契約の外**（要求は残り、以後の Share は `alreadyInProgress`）。macOS には「サービスが結果なしに終わった」と分かる合図が無いので、`ShareError.cancelledBySystem`（1412）を公開の型から**消す**。C の Share の表（Android・iOS と共通の `scripts/common/c_abi_error_numbers.json`）の `CANCELED_BY_SYSTEM`（20）は表に残るが、macOS の Share は返さない（第 1 部 MP1-19 と 5.13.1 の表を合わせる） | 正しい結果を捨てない（S2・S4・S11 が直る）。作られない case を公開しない（C6 で通知の作られない case を消したのと同じ考え）。2.0.0 は出ていないので消しても移行の負担が無い | 結果が来ないサービスがあれば以後の Share が止まる（MM-6 では見つからなかった）。前の要求のサービスが結果の後に 2 度目の報告をし、それが次の要求の `performing` の間に来ると、見分けられない（object で分けられないため。契約の外） |
| A'' | A' と同じだが、`cancelledBySystem` を型に残し、今は作らない（将来、合図が見つかったときのため） | 将来の足し算が要らない | 作られない case を利用者が扱う。DocC に「作られない」と書くことになる |
| B | 一定の時間で切り、`cancelledBySystem` にする | 止まらない | iOS の知見 4（時間の見張りは本当の結果を上書きする）に反する。Mail の作成のように長く開くサービスで正しい結果を失う |
| C | 新しい Share が来たら、`performing` の要求を `cancelledBySystem` で終えて新しい方を始める | 止まらない | 前のサービスの遅い結果が、新しい要求の結果に化ける（object で見分けられない） |

**決定（2026-11-29、親）**: A'。理由: iOS の知見 4（時間の見張りは本当の結果を上書きする。B を採らない）と、C の「遅い結果が次の要求に化ける」を避ける。結果を報告しないサービスは契約の外とし、そのとき以後の Share が `alreadyInProgress` になること（Dialog とパネルは止まらない: ピッカーが閉じた時点で枠を返す。1b のレビュー v1、Claude A-1）と、前のサービスの 2 度目の報告を見分けられないことを、弱点として DocC（`MacShareManager` の「When the service reports nothing」）、移行ガイドの元（3.3）、第 1 部の契約の外の行（0.1）に書いた。

**実装（C6b）**: 結果は段階で受け、解放を合図にしない（`ReleaseWatch` を消した）。`ShareError.cancelledBySystem`（1412）を消した。`ShareItemResult.of` の、Share では起きない箱の閉じ方（`canceled`・`presentationFailed`・`dismissedBySystem`、Share の結果でない `completed`）の写し先は `presentationFailed(FailureDetail(domain: "MacLibrary.Share", code: 0))`（`ShareItemResult.unexpectedOutcome`）。

**合わせて直した所**: 基本情報の状態、2.1、SW-12・SW-13 の行、3.3 の移行の行（弱点を含む）、5 章のファイル表、6.3.3・6.3.4、8.2 の表、10.1 の `ShareError` の行、11 章、13.1、14 章の MM-6、18 章、20 章のレビュー v1 の指摘の行に注。付録 A に `ShareError` の case は無いので変えていない。第 1 部: 0.1 の契約の外の 2 行（弱点）と、ホストのモーダルの行（Dialog の取り消しは届く）、MP1-19、5.13.1 の Share の表
