# macOS ライブラリ C ABI 実装設計書（第 2 部: 関数・対応表・ヘッダー）

## 基本情報

| 項目 | 内容 |
|---|---|
| 対象企画書 | `artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md`（以下「企画」）と `plans/2026-11-22-macos-c-abi-decisions.md`（以下「決定の文書」） |
| 対象段階 | 段階 2（2a の機械照合、2b の実装、2c に渡す対応表）の前 |
| 対象 OS | macOS 15.0 以降（D-15）。スライスは `macos-arm64_x86_64` の 1 つ（D-11） |
| 作成日 | 2026-11-29（下書き。レビューの前） |
| 状態 | **下書き**。MP2-1〜MP2-18 は推奨案つきで、利用者の決めを待つ |
| ブランチ | `feature/NTKIT-19` |
| 前段階 | 第 1 部（`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`。以下「第 1 部」。提案は MP1-n）、段階 1b（Swift の API の補完。Swift の設計書 `designs/2026-11-30-macos-c-abi-swift-api-design.md`。以下「Swift の設計書」。提案は SW-n。作業の記録は `results/2026-11-30-macos-c-abi-stage1b-working-notes.md`。以下「1b の記録」。レビューは `reviews/2026-11-29-macos-c-abi-stage1b-review.md`） |
| 手本 | iOS の C ABI の設計書の第 2 部（`artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md`。以下「iOS 第 2 部」。提案は「iOS P2-n」）と、実物の `ios/IosLibraryCApi/`（ヘッダー、`IosLibraryCApi/Common/`、`IosLibraryCApi.exp`） |
| 元にした文書 | 今のブリッジ（`mac/UnityMacPlugin/`。44 関数）、公開 API（`results/swiftinterface/MacLibrary-after-1b-review-v1.swiftinterface`）、`scripts/c_abi_error_numbers.json` |
| 章立て | iOS 第 2 部と同じ番号にする（8.1 の操作、8.2 の関数の全体、10 章の振る舞いの集合、11 章のエラー、付録 A）。2a の機械照合が同じ見出しを読むため |

- **`PLANNED_SYMBOLS_EXEMPT`**: この設計書は、まだ書かれていない C ABI の名前（`ntk_*`）と受け口、`MacLibrary` に足す口（7 章）を定める。名前が実装にあるかの照合は 2a の機械照合と 2b の DoD が受け持つ
- **公開 API の数**: **公開 OP**: OP-01〜OP-43 の **43 件**。公開する関数は 104（8.2）。iOS は 46 と 134、Android は 56 と 155、Windows は 47 と 105

## 0. この設計書で決めること

ID は `MP2-n`（第 2 部）。第 1 部の `MP1-n` と Swift の設計書の `SW-n` は変えない（直す所は 7 章）。決めきれないものは推奨案つきで並べ、利用者に決めてもらう。

| ID | 決めること | 案と推奨 | 理由 |
|---|---|---|---|
| MP2-1 | 入口と表示元 | **推奨: 受け口は機能ごとの Manager だけを呼ぶ**（`MacClipboardManager`、`MacDialogManager`、`MacNotificationManager`、`MacShareManager`。MP1-2）。Dialog・パネル・Share は `PresenterSelection.foreground` を渡す（MP1-11）。権限の要求は前面を求めない（MP1-12）ので、新しい `requestPermission(options:presenter:)` に `.applicationModal` を渡す（前面を確かめない値）。設定の画面も前面を求めない。C から表示元と Share の基点を渡す口は設けない（MP1-18） | iOS P2-1 と同じ。前面の判定は `MacLibrary` の 1 か所（Swift の設計書 6.3.1） |
| MP2-2 | 同期と非同期の分け方 | **推奨: iOS P2-2 を写す**。main が要る操作はすべて完了のコールバックで返す。**同期は** `ntk_notification_install`、取り消し 2 つ（`ntk_dialog_cancel`、`ntk_clipboard_cancel_load`）、イベントの登録 3 つと解除 2 つ、読み取りと `_free`、ビルダーだけ | `MacClipboardManager` は `@MainActor`、Dialog とパネルは main の `runModal`、通知の操作は `async`。C は main を待たない（D-6） |
| MP2-3 | 名前の `_async` | **推奨: iOS P2-3 を写す**（完了で返す操作には例外なく `_async`） | 名前で同期か非同期かが分かる |
| MP2-4 | Dialog の種類と名前（第 1 部 8 章、DM-4） | **推奨: 3 つの表示と 1 つの取り消し**: `ntk_dialog_show_alert_async`（ボタンの配列・style・抑止・アイコン・ヘルプのイベント）、`ntk_dialog_show_open_panel_async`（開くパネル。ファイル・フォルダー・複数は選択肢）、`ntk_dialog_show_save_panel_async`、`ntk_dialog_cancel`。結果はハンドル `ntk_dialog_result` / B: 1.x のブリッジに合わせて開くパネルを 4 つの関数（ファイル・複数のファイル・フォルダー・複数のフォルダー）に分ける / C: Android・iOS の `_confirm_async` も足す | Swift の `DialogRequest`（alert・openPanel・savePanel。SW-6）にそのまま写る。B は同じ部品を 4 つの名前で出し、選択肢の組み合わせ（ファイルとフォルダーの両方）を表せない。C は alert のボタンの配列で足り、同じ名前に違う引数を持たせる（iOS の confirm はボタンの題を 2 つ受ける） |
| MP2-5 | ヘルプの形（SW-8） | **推奨: alert の要求ごとのイベントのコールバック `ntk_dialog_help_fn`**（引数で渡す。`NULL` ならヘルプのボタンを出さない）。押されるたびに main で呼ぶ。完了の後と取り消しの後は呼ばない。`user_data` は完了と同じものを渡す / B: イベントの受け手の登録（全 Dialog に共通） | Swift の `onHelp` は要求ごと。B は 1.x のブリッジの「受け手が 1 つだけ」の形に戻る（企画 6 章） |
| MP2-6 | 受け渡しの形（iOS P2-5） | **推奨: 通知の内容はビルダー、それ以外は `struct_size` 付きの構造体**（Clipboard の内容・書き込みの選択肢・scope・作成の要求、Dialog の 3 つの要求、Share の要求、通知の trigger と category）。**配列の要素（Clipboard の項目と表現、Dialog のボタン、Share の項目、通知のアクション）も `struct_size` を持ち、同じ配列の要素は同じ大きさでなければ `INVALID_PARAMETER`** | iOS と同じ形にし、2a の照合と受け口の `StructReader` を写せる |
| MP2-7 | Clipboard の内容の形 | **推奨: 項目の配列 × 表現の配列（型の文字列とバイト列）**。`ntk_clipboard_content` → `ntk_clipboard_item` → `ntk_clipboard_representation { type, data, size }`。iOS の 9 種の `kind` は写さない / B: iOS と同じ `kind` の形 | `MacLibrary` の `ClipboardContent` は表現の辞書（`[String: Data]`）で、1.x のブリッジも表現の JSON。iOS の `kind` は `UIPasteboard` の便利な型に合わせた形で、macOS の内容を表しきれない |
| MP2-8 | Clipboard の監視の口（SW-16） | **推奨: hub の登録だけを出す**（`ntk_clipboard_add_change_listener(scope, interval, ...)` と `ntk_clipboard_listener_remove`。登録の数に制限なし、scope ごとに最短の間隔で見る）。1.x の `startObserving`・`stopObserving` は C に出さない / B: iOS と同じく開始・停止と受け手の登録を別に出す | 1.x のブリッジの「受け手が 1 つ」をやめる（企画 6 章）。hub は登録と監視の開始が 1 つ。B は 2 つの状態（開始と登録）の組み合わせを C の利用者に持たせる |
| MP2-9 | `detectValues` と `detectMetadata` の結果の形（iOS P2-8） | **推奨: `detect_values` は JSON の文字列 1 つ（形は 6.1 の表で ABI として決める）。`detect_metadata` は種類のビットと内容の型の文字列**。`detect_patterns` はビットの組 | iOS と同じ考え。`detectMetadata` は値が 2 つだけ |
| MP2-10 | 戻り値の無い Notification の操作（iOS P2-6） | **推奨: すべて完了を持つ `_async`**（`ntk_notification_cancel_scheduled_async`、`_cancel_all_scheduled_async`、`_remove_delivered_async`、`_remove_all_delivered_async`）。**`MacNotificationManager` に完了を取る形を足す**（既定は `nil`。7 章。公開 API の追加） / B: 完了を持たない同期の関数（受け付けだけを返す） | iOS で、完了で順序を繋げないと `cancel_all` の直後の `schedule` が消えうると分かった（iOS P2-6）。B は Swift の公開 API を変えずに済むが、順序を確定できない |
| MP2-11 | userInfo の C での形 | **推奨: 入力はキーと値の組を 1 つずつ足すビルダーの関数（`ntk_notification_content_add_user_info`）、出力は JSON のオブジェクト（値はすべて文字列）**（`ntk_notification_interaction_user_info_json`）。予約のキー（`com.jonghyunkim.nativetoolkit`）はビルダーの関数の戻り値で `INVALID_PARAMETER` / B: iOS と同じく入力も JSON | `MacLibrary` の userInfo は `[String: String]`（SW-20）で、入れ子と型が無い。JSON を解く処理と、その失敗の場面が要らない。出力を JSON にするのは、キーの一覧の読み取りを足すより小さいため |
| MP2-12 | `ntk_last_system_code` と完了の `system_code` | **推奨: 完了の `system_code` は `FailureDetail.code` を `uint32_t` に写した値（負の値は 2 の補数）、無ければ 0。`ntk_last_system_code()` は同期の失敗のあと 0**（同期の関数は system の失敗を持たない）。domain は C に出さない / B: iOS と同じくいつも 0 | macOS の `MacLibrary` は 1b で system の失敗を `FailureDetail`（domain と code）で持つようになった（SW-21）。code だけでも問い合わせの手がかりになる。domain は後で読み取りを足せる |
| MP2-13 | 通知の表示の前の権限の確かめ（iOS P2-10） | **推奨: 確かめない**（`show_async`・`update_async`・`schedule_async` は `MacLibrary` の結果をそのまま返す）。VM で「未決・拒否のときの `add` の結果」を測り（6.3）、iOS と同じく黙って成功するなら iOS P2-10 の形（受け口が先に状態を確かめ、許されない状態なら `PERMISSION_DENIED`）に決め直す / B: 最初から iOS P2-10 を写す | macOS の `add` が権限なしでどう返るかは測っていない。測らずに受け口に判定を足すと、Swift の利用者と C の利用者で振る舞いが分かれる（K-9 と同じ） |
| MP2-14 | Share のサービスを名指しする口の名前（第 1 部 8 章） | **推奨: `ntk_share_with_service_async(service_name, request, ...)`**。`service_name` は `NSSharingService.Name` の生の値。結果のハンドルは `ntk_share_content_async` と同じ `ntk_share_result` / B: `ntk_share_via_service_async`（Swift の `shareViaService` に合わせる） | `with` は「このサービスで」を表し、Android・iOS に同じ意味の名前が無いので衝突しない。B でもよい（利用者が決める） |
| MP2-15 | Share の結果の読み取り | **推奨: `ntk_share_result_completed` と `ntk_share_result_service_name`**。iOS の `_activity_type` は写さない（意味が違う: iOS は activity の型、macOS はサービスの表示名） | 同じ名前は同じ意味（AP-5） |
| MP2-16 | エラーの番号（11 章） | **推奨: 11 章の表**。規則で決まらなかったものの案: (1) Clipboard の `writeRejected`・`appendRejected` は新しい名前 `WRITE_REJECTED`（30）、`ownershipLost` は `OWNERSHIP_LOST`（31）を Clipboard の表に足す。(2) `detectionDenied` は `READ_NOT_ALLOWED`（10。macOS の拒否は `NSCocoaErrorDomain` 67587 で頼れる。1a-11）。(3) Share の `presentationFailed`（サービスの失敗）は `ACTIVITY_FAILED`（21）、`alreadyInProgress`・`noPresenter`・`noAnchorView` は `SHOW_FAILED`（19。MP1-15）。(4) Notification の `invalidCategory` の `notReadBack`（書き込みは済み、読み直しで見えない）は `STORAGE_FAILED`（13）に写し、検査の失敗（`INVALID_PARAMETER`）と分ける。(5) `permissionRequestFailed` は `AUTHORIZATION_FAILED`（20） | 番号は一度出すと変えられない。(4) は 1b の記録 11.2 の N20 の測りの後に確定する |
| MP2-17 | 起動のきっかけの通知の取得（SW-18、iOS P2-19） | **推奨: `ntk_notification_get_launch_response_async`**（`launchResponse()` は `@MainActor` で、C は main を待たない）。決まっていなければ `NULL` のハンドルで `NONE`。install の前は `NOT_INITIALIZED` | iOS と同じ |
| MP2-18 | 前面でないときの Dialog・Share の番号 | **推奨: 機能ごとの `NOT_FOREGROUND`**（Dialog 8、Share 6。MP1-11）。Dialog の `noPresenter`（ホストのモーダルの window しか無い）は `SHOW_FAILED`（10） | 第 1 部 5.13.1 の表 |

### 0.1 あとで直す一覧（この下書きの外）

| もの | 直すこと |
|---|---|
| `designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`、`designs/2026-11-30-macos-c-abi-swift-api-design.md` | 作成日は 2026-11-29 で、ファイル名の 11-30 は誤り。名前を 11-29 に直し、参照する文書（作業の記録、レビューの記録、DoD、`agent-rules` の索引など）を合わせる。`results/2026-11-30-*` の作業の記録も同じ誤りかを確かめる |
| 第 1 部 8 章「第 2 部に送るもの」 | この設計書で受けた行を「第 2 部の MP2-n」に書き換える |
| `scripts/c_abi_error_numbers.json` | MP2-16 の (1) の 2 つの名前を Clipboard の表に足す（決まったら。TA-1） |

## 1. 設計目的

企画 6 章の振る舞いの集合（今のブリッジの 44 関数の操作、完了、イベント、登録と解除、iOS と同じ追加）を、C の関数・型・コールバック・寿命・スレッド・エラーの番号に落とす。1b で決まった Swift の API（表示の列、取り消し、Share の A'、通知の転送と起動のきっかけ、bundle の判定、Clipboard の取り消しと hub）と、第 1 部の契約（スレッド・寿命・前面・Dialog の状態機械）に合わせる。2a の照合と 2b の実装は、この設計書の 8.2・10 章・11 章・付録 A を入力にする。

## 2. スコープ

### 2.1 In scope

- 8.1 の 43 の操作と、結果の読み取り・ビルダー・共通の関数（8.2 の 104 の関数）
- 付録 A の 5 つの公開ヘッダー（`Common.h` は iOS と同じ宣言）
- `MacLibraryCApi` の作り（5.6）、2a の照合スクリプトの照らす項目（12.3）、2b のテストの段取り（12 章）
- `MacLibrary` に足す口（7 章。MP2-10 の完了を取る形）

### 2.2 Out of scope

- `MacLibrary` にあるがブリッジが公開していないもの（`makePasteButton`、`canPerform`、Share の基点、`accessoryView`、通知の添付）。D-5 のとおり 2.0.0 の C ABI には入れない
- C の関数の実装（2b）、`unity-native-plugin` の作り直し（2c）、マニュアル（段階 4）

## 3. 前提

### 3.1 企画書と第 1 部から

| 前提 | 出どころ |
|---|---|
| スレッド: どのスレッドからでも呼べ、main を待たない。完了・イベント・受け付けた `release` は main で届く。`ntk_notification_install` だけは main から | 第 1 部 1.3、MP1-8 |
| 例外: Dialog の取り消しの完了（`ntk_dialog_cancel`）は main の run loop の block（common modes）で届き、main キューの完了との順を約束しない | 第 1 部 MP1-8・MP1-14・5.7 |
| 寿命: `release` は受け付けた要求で完了の後に 1 回、受け付けなかった要求で戻る前に呼び出し元のスレッドで 1 回 | 第 1 部 5.7 |
| 前面: Dialog・パネル・Share は前面を求め、権限の要求と設定の画面は求めない | MP1-11、MP1-12 |
| bundle の無いプロセス: 全部の通知の関数が `NOT_SUPPORTED`（3）を戻り値で返す（判定は bundle id と `.app`） | MP1-7、Swift の設計書 8.5.4 |
| Share: 結果は要求の段階で受け、解放を合図にしない。結果を報告しないサービスは契約の外。同時の 2 つ目は受付の時点で `SHOW_FAILED` | MP1-19、MP1-15 |
| 公開シンボル: `_ntk_*` だけ（`EXPORTED_SYMBOLS_FILE`） | 第 1 部 5.4 |

### 3.2 不足前提

| ID | 不足している前提 | 扱い |
|---|---|---|
| G2-1 | 権限が未決・拒否のときの `UNUserNotificationCenter.add` の結果（macOS） | MP2-13。2b の前に VM で測る |
| G2-2 | 枠を返した後の Dialog とサービスの UI（Swift の設計書 20.4） | 1b の記録 11.1 の測りの結果で、Share の枠の扱いが変わりうる。C の契約（完了は 1 回）は変わらない |
| G2-3 | category の読み直しで OS が値を整えるか | 1b の記録 11.2。MP2-16 の (4) |
| G2-4 | `<NativeToolkitC/Common.h>` の書き方を macOS の framework で使えるか | 第 1 部 G-5。2b の smoke |

## 4. 実装方針の適用

### 4.1 common.md

| 規則 | この設計での適用 |
|---|---|
| 機能の公開の入口 | 受け口は Manager だけを呼ぶ（MP2-1） |
| 同期システム API を不必要に `async` で包まない | C の同期の関数は main を要らないものだけ（MP2-2） |
| 検査の書き方（守る対象を壊すと落ちる） | 12.5 |
| ログ | 受け口は `os.Logger`、subsystem は capi の bundle id（MP1-20）。秘密の値は出さない（`mac.md`） |

### 4.2 mac.md

| 規則 | この設計での適用 |
|---|---|
| Swift 6、strict concurrency complete | 受け口の新しいコードは最初から Swift 6（第 1 部 5.4） |
| ログの privacy | 受け口のログも `LibraryLogAuditTests` と同じ規則の監査に載せる（12.1） |
| テストの区分（D-23） | C ABI のテストは VM で流す。この Mac では純粋な検査だけを U-29 の監査に載せられるかを読む（MP1-22） |

## 5. 実装アーキテクチャ

### 5.1 受け口

iOS 第 2 部 5.1 を写す（MP1-1）。機能ごとに `<機能>Entry.swift`（`@_cdecl` の関数。引数の検査、構造体の読み取り、Manager の呼び出し）と `<機能>Receiver.swift`（完了とイベントを C のコールバックに渡す）。`MacLibraryCApi/Common/` は `IosLibraryCApi/Common/` の写し（`StructReader`、`CApiString`、`CApiBytes`、`Handle`、`Registry`、`MainQueue`、`EntryError`、`VersionCheck`、`CApiLog`、`CommonEntry`）。

### 5.2 操作の流れ

1. 入口で引数を検査する（`NULL`、UTF-8、`struct_size`、範囲）。失敗は戻り値で返し、`release` を戻る前に呼ぶ（AP-19）
2. 通知の関数は、bundle の確かめ（`NotificationProcess` と同じ判定）を入口で行い、無ければ `NOT_SUPPORTED`（MP1-7）
3. 受け付けたら要求の ID を振り（取り消せる操作だけ `out_request_id` に書く）、main に積む（`DispatchQueue.main.async`。MP1-8）
4. main で Manager を呼ぶ。完了は Manager の完了（main で 1 回）から `Receiver` が C のコールバックを呼び、そのあと `release` を 1 回

### 5.3 取り消し

| 操作 | 取り消し | 届き方 |
|---|---|---|
| Dialog（OP-17〜OP-19） | `ntk_dialog_cancel(request_id)` → `MacDialogManager.cancel(_:)`（どのスレッドからでも。SW-4） | 完了は `CANCELED`（6）で 1 回、main の run loop の block で。UI は `MacLibrary` が閉じる（ホストのモーダルが上なら、前面に戻ってから） |
| Clipboard の検出（OP-09〜OP-11） | `ntk_clipboard_cancel_load(request_id)` → `MacClipboardManager.cancelLoad(_:)`（`nonisolated`。SW-15） | `CANCELED`（27）で 1 回。受付の直後の取り消しでは検出を始めない（1b のレビュー v1 の Codex A-3） |
| ほかの操作 | 無い | - |

受け口は要求の ID と `RequestBox` の表（`Registry`）を持ち、完了で外す。知らない ID と完了の後の ID は `NONE` で何もしない（iOS と同じ）。

### 5.4 イベント

| イベント | 登録 | 解除 | `MacLibrary` の口 |
|---|---|---|---|
| Clipboard の変化 | `ntk_clipboard_add_change_listener` | `ntk_clipboard_listener_remove` | `ClipboardChangeHub.add`・`remove`（SW-16） |
| 通知の応答（アクション・テキスト入力・本文） | `ntk_notification_add_interaction_listener` | `ntk_notification_listener_remove` | `NotificationEventHub`（SW-19） |
| 通知の設定の要求（`openSettingsFor`） | `ntk_notification_add_settings_request_listener` | `ntk_notification_listener_remove` | 同上 |
| Dialog のヘルプ | 要求の引数（MP2-5） | 完了で終わる | `DialogRequest.alert` の `onHelp` |

登録は同期（main を待たない。受け口の帳簿に書き、`MacLibrary` への登録は main に積む）。通知のイベントは、`MacLibrary` が最初の受け手の前に保った 32 件を最初の登録に渡す（SW-19）。

### 5.5 どのスレッドで動くか

| 層 | スレッド |
|---|---|
| 入口の検査、要求の ID、帳簿 | 呼び出し元 |
| Manager の呼び出し | main（`DispatchQueue.main.async`） |
| 完了・イベント・`release` | main。Dialog の取り消しの完了だけ main の run loop の block |
| `ntk_notification_install` | main だけ（main 以外は戻り値で `WRONG_THREAD`（16）） |

### 5.6 `MacLibraryCApi` の作り

| 項目 | 値 | 出どころ |
|---|---|---|
| 種類 | 動的な framework（`MACH_O_TYPE = mh_dylib`）、版付きの構成（`Versions/A`） | D-11 |
| 公開シンボル | `EXPORTED_SYMBOLS_FILE = MacLibraryCApi.exp`。中身は `_ntk_*` の 1 行（iOS の `.exp` と同じ） | 第 1 部 5.4 |
| ヘッダー | `Versions/A/Headers/NativeToolkitC/*.h`。最上位の `Headers` のリンクをビルドの段で作る。include は `#include <MacLibraryCApi/NativeToolkitC/Common.h>` | MP1-3 |
| Swift のモジュール | 配らない（`SWIFT_INSTALL_MODULE=NO`、`SWIFT_INSTALL_OBJC_HEADER=NO`、`BUILD_LIBRARY_FOR_DISTRIBUTION=NO`） | MP1-21 |
| rpath | `@executable_path/../Frameworks @loader_path/../Frameworks @loader_path/../../..` | MP1-4 |
| 依存 | `@rpath/MacLibrary.framework/Versions/A/MacLibrary`、OS の framework、`/usr/lib/swift/*` だけ | 企画 7.3 |
| `Common/` の写し | `MacLibraryCApi/Common/` は `IosLibraryCApi/Common/` と同じ内容（名前の置き換えを除く）。違いは 2a の照合の許しの表に理由つきで書く（今の見込みでは差は無い。MP1-8 の例外は Dialog の受け口の中で、`Common/` の外） | D-1、第 1 部 5.5 |
| bundle id | `com.jonghyunkim.nativetoolkit.MacLibraryCApi` | D-12 |
| 版 | `CFBundleShortVersionString` 2.0.0、`NTK_VERSION` 0x020000。`MacLibrary` と同じ版 | MP1-21 |

## 6. サブ機能別詳細設計

### 6.1 Clipboard（`Clipboard.h`）

| 型 | 中身 |
|---|---|
| `ntk_clipboard_scope` | `struct_size`、`kind`（`GENERAL` 0・`NAMED` 1・`UNIQUE` 2）、`name`（`GENERAL` では `NULL`）。`NULL` の scope は一般の貼り付け板 |
| `ntk_clipboard_representation` | `struct_size`、`type`（UTI。`MacLibrary` の `ClipboardTypeIdentifierValidator` の規則）、`data`、`size` |
| `ntk_clipboard_item` | `struct_size`、`representations`、`representation_count`（1 以上。同じ項目の中の同じ `type` は `INVALID_PARAMETER`） |
| `ntk_clipboard_content` | `struct_size`、`items`、`item_count`（1 以上） |
| `ntk_clipboard_write_options` | `struct_size`、`local_only`（`uint8_t`）。`NULL` は既定（`local_only` = 0） |
| `ntk_clipboard_create_request` | `struct_size`、`kind`（`NAMED`・`UNIQUE`）、`name`（`NAMED` だけ） |
| `ntk_clipboard_patterns` | ビットの組（`PROBABLE_WEB_URL` から `MONEY_AMOUNTS` の 11。`ClipboardDetectionPattern` の宣言の順） |
| `ntk_clipboard_access_behavior` | `DEFAULT` 0・`ASK` 1・`ALWAYS_ALLOW` 2・`ALWAYS_DENY` 3・`UNAVAILABLE` 4 |

`detect_values` の JSON（ABI。足すのはよいが変えない）: オブジェクトの鍵は `ClipboardDetectedValues` の各欄（`probableWebURL`・`probableWebSearch`・`number`・`links`・`phoneNumbers`・`emailAddresses`・`postalAddresses`・`calendarEvents`・`shipmentTrackingNumbers`・`flightNumbers`・`moneyAmounts`）。日時は ISO 8601（UTC）。値の無い欄は出さない。ゴールデンのテストで守る。

貼り付け板のプライバシーは第 1 部 5.15 の表のとおり（確認が出うるのは `detect_values` と `read` の内容、拒否は `READ_NOT_ALLOWED`）。

### 6.2 Dialog（`Dialog.h`）

| 型 | 中身 |
|---|---|
| `ntk_dialog_button` | `struct_size`、`title`（必須）、`is_default`、`key_equivalent`（`NULL` は無し） |
| `ntk_dialog_alert_request` | `struct_size`、`title`、`message`、`style`（`INFORMATIONAL` 0・`WARNING` 1・`CRITICAL` 2）、`buttons`、`button_count`（1 以上）、`suppression_title`（`NULL` は抑止の欄なし）、`icon_kind`（`NONE` 0・`SYSTEM_SYMBOL` 1・`FILE_PATH` 2・`NAMED_IMAGE` 3・`APP_ICON` 4・`SYSTEM_IMAGE` 5）、`icon_value` |
| `ntk_dialog_open_panel_request` | `struct_size`、`title`、`message`、`flags`（`CHOOSE_FILES`・`CHOOSE_DIRECTORIES`・`MULTIPLE`・`SHOW_HIDDEN`・`CAN_CREATE_DIRECTORIES`・`TREAT_PACKAGES_AS_DIRECTORIES`・`RESOLVE_ALIASES`）、`allowed_types`、`allowed_type_count`、`directory`、`prompt` |
| `ntk_dialog_save_panel_request` | `struct_size`、`title`、`message`、`name_field`、`allowed_types`、`allowed_type_count`、`directory` |
| `ntk_dialog_result` | `_kind`（`BUTTON` 0・`OPEN_PANEL` 1・`SAVE_PANEL` 2）、`_button`（0 始まり）、`_button_title`、`_suppression_checked`、`_path_count`・`_path_at`、`_directory`、`_save_path`（選ばずに閉じたら `NULL`） |

- パネルの「選ばずに閉じた」は失敗でなく `NONE` で、開くパネルは `_path_count` = 0、保存のパネルは `_save_path` = `NULL`（Swift の `DialogAnswer`。1.x の `fileCount = -1` は写さない。第 1 部 8 章）
- 戻り値と箱の状態の表は Swift の設計書 8.1.5。ホストの `abortModal`・`stopModal` は `CANCELED_BY_SYSTEM`（7）
- パスは sandbox のホストでもプロセスの間は読み書きできる（MP1-16）

### 6.3 Notification（`Notification.h`）

| 型 | 中身 |
|---|---|
| ビルダー `ntk_notification_content` | `_create(id, title, out)`、`_set_body`、`_set_subtitle`、`_set_category`、`_add_user_info(key, value)`（MP2-11）、`_set_badge`（負は消す）、`_free` |
| `ntk_notification_trigger` | `struct_size`、`kind`（`IMMEDIATE` 0・`TIME_INTERVAL` 1・`CALENDAR` 2）、`seconds`、`repeats`、`calendar_fields`（ビット）と年・月・日・時・分・秒・曜日。`NULL` は `IMMEDIATE` |
| `ntk_notification_action` | `struct_size`、`id`、`title`、`is_foreground`、`is_text_input`、`text_input_placeholder` |
| `ntk_notification_category` | `struct_size`、`id`（1〜64 文字）、`actions`、`action_count` |
| `ntk_notification_authorization_status` | `NOT_DETERMINED` 0・`DENIED` 1・`AUTHORIZED` 2・`PROVISIONAL` 3・`UNSUPPORTED` 4 |
| 権限の要求の選択肢 | ビット（`ALERT`・`SOUND`・`BADGE`・`PROVISIONAL`・`PROVIDES_APP_SETTINGS`）。0 は既定（alert・sound・badge）。知らないビットは `INVALID_PARAMETER` |
| 一覧のハンドル `ntk_notification_list` | `_count`、`_identifier_at`、`_title_at`、`_body_at`、`_date_millis_at`（配信済みだけ。予約は -1） |
| 応答のハンドル `ntk_notification_interaction` | `_notification_id`、`_action_id`（本文は `com.apple.UNNotificationDefaultActionIdentifier`）、`_user_text`（テキスト入力だけ。ほかは `NULL`）、`_user_info_json`（印を除いた文字列の値）、`_is_launch` |

- **install**: `ntk_notification_install` は `installDelegate()` を呼ぶ（冪等、`NSApp` が無い時期も受け付ける。MP1-5）。前の delegate への転送と起動のきっかけの判定は `MacLibrary` が行う（SW-17・SW-18。判定は `didReceive` の lock の中）。戻り値は `NONE`（入れた・既に入っていた・入れ直した）、`NOT_SUPPORTED`（bundle なし）、`WRONG_THREAD`
- **権限の要求**: 拒否は `NONE` で `granted` = 0（新しい `requestPermission(options:presenter:)`。SW-26）
- **category**: 登録と削除は `MacLibrary` の FIFO（SW-22）。完了は読み直しで確かめた後。読み直しで見えないときは MP2-16 の (4)
- **権限の事前の確かめ**: MP2-13（測ってから）

### 6.4 Share（`Share.h`）

| 型 | 中身 |
|---|---|
| `ntk_share_item` | `struct_size`、`kind`（`TEXT` 0・`URL` 1・`IMAGE_FILE` 2・`FILE` 3）、`value`（文字列かパス） |
| `ntk_share_request` | `struct_size`、`items`、`item_count`（1 以上）、`excluded_service_titles`、`excluded_service_title_count`、`recipients`、`recipient_count`、`subject`（後の 3 つは `ntk_share_with_service_async` だけが使う） |
| `ntk_share_result` | `_completed`（利用者が閉じたら 0）、`_service_name`（`NSSharingService.title`、無ければ `NULL`） |

- 結果は要求の段階で受ける（A'）。結果を報告しないサービスは契約の外で、以後の Share は受付の時点で `SHOW_FAILED`（MP1-15、MP1-19）
- 基点はいつも前面の window の contentView（MP1-18）

## 7. 変える文書とコード

| もの | 変えること | 時期 |
|---|---|---|
| `MacNotificationManager` | MP2-10: `cancelScheduled(identifier:completion:)`・`cancelAllScheduled(completion:)`・`removeDelivered(identifier:completion:)`・`removeAllDelivered(completion:)` を足す（既定は `nil`、bundle の無いプロセスでは `unavailableInProcess`）。公開 API の追加なので swiftinterface の差を残す | 2b の前（TB-0） |
| 第 1 部 | 8 章の行を「第 2 部の MP2-n」に。1.1 と 8 章に Share の `CANCELED` が残っていれば直す | TB-0 |
| Swift の設計書 | 付録 A に MP2-10 の口を足す | TB-0 |
| `scripts/c_abi_error_numbers.json` | MP2-16 の (1) | TA-1 |
| 0.1 の一覧 | ファイル名の日付 | 別の回 |

## 8. API 設計

### 8.1 OP ごとの C 関数

| OP | C の関数 | 同期 / 非同期 | Swift の口 | 取り消し |
|---|---|---|---|---|
| OP-01 | `ntk_clipboard_copy_async` | 非同期 | `MacClipboardManager.copy(_:options:scope:completion:)` | - |
| OP-02 | `ntk_clipboard_append_async` | 非同期 | `append(_:options:scope:completion:)` | - |
| OP-03 | `ntk_clipboard_read_async` | 非同期 | `read(scope:completion:)` | - |
| OP-04 | `ntk_clipboard_read_data_async` | 非同期 | `readData(utType:scope:completion:)` | - |
| OP-05 | `ntk_clipboard_get_snapshot_async` | 非同期 | `snapshot(matchingTypes:scope:completion:)` | - |
| OP-06 | `ntk_clipboard_clear_async` | 非同期 | `clear(scope:completion:)` | - |
| OP-07 | `ntk_clipboard_create_pasteboard_async` | 非同期 | `createPasteboard(_:completion:)` | - |
| OP-08 | `ntk_clipboard_remove_pasteboard_async` | 非同期 | `removePasteboard(_:completion:)` | - |
| OP-09 | `ntk_clipboard_detect_patterns_async` | 非同期 | `detectPatterns(_:scope:requestBox:completion:)` | OP-14 |
| OP-10 | `ntk_clipboard_detect_values_async` | 非同期 | `detectValues(_:scope:requestBox:completion:)` | OP-14 |
| OP-11 | `ntk_clipboard_detect_metadata_async` | 非同期 | `detectMetadata(scope:requestBox:completion:)` | OP-14 |
| OP-12 | `ntk_clipboard_get_access_behavior_async` | 非同期 | `accessBehavior(scope:)` | - |
| OP-13 | `ntk_clipboard_check_foreground_change_async` | 非同期 | `checkForegroundChange(scope:)` | - |
| OP-14 | `ntk_clipboard_cancel_load` | 同期 | `cancelLoad(_:)` | - |
| OP-15 | `ntk_clipboard_add_change_listener` | 同期 | `changes.add(scope:interval:handler:)` | - |
| OP-16 | `ntk_clipboard_listener_remove` | 同期 | `changes.remove(_:)` | - |
| OP-17 | `ntk_dialog_show_alert_async` | 非同期 | `MacDialogManager.show(.alert(...), presenter: .foreground, requestBox:completion:)` | OP-20 |
| OP-18 | `ntk_dialog_show_open_panel_async` | 非同期 | `show(.openPanel(...), ...)` | OP-20 |
| OP-19 | `ntk_dialog_show_save_panel_async` | 非同期 | `show(.savePanel(...), ...)` | OP-20 |
| OP-20 | `ntk_dialog_cancel` | 同期 | `cancel(_:)` | - |
| OP-21 | `ntk_notification_install` | 同期（main） | `installDelegate()` | - |
| OP-22 | `ntk_notification_request_permission_async` | 非同期 | `requestPermission(options:presenter:completion:)` | - |
| OP-23 | `ntk_notification_get_authorization_status_async` | 非同期 | `getAuthorizationStatus(completion:)` | - |
| OP-24 | `ntk_notification_has_permission_async` | 非同期 | `hasPermission(completion:)` | - |
| OP-25 | `ntk_notification_open_settings_async` | 非同期 | `openNotificationSettings(completion:)` | - |
| OP-26 | `ntk_notification_show_async` | 非同期 | `show(content:trigger:completion:)` | - |
| OP-27 | `ntk_notification_update_async` | 非同期 | `update(identifier:content:trigger:completion:)` | - |
| OP-28 | `ntk_notification_schedule_async` | 非同期 | `schedule(content:trigger:completion:)` | - |
| OP-29 | `ntk_notification_cancel_scheduled_async` | 非同期 | `cancelScheduled(identifier:completion:)`（7 章で足す） | - |
| OP-30 | `ntk_notification_cancel_all_scheduled_async` | 非同期 | `cancelAllScheduled(completion:)`（7 章で足す） | - |
| OP-31 | `ntk_notification_get_scheduled_async` | 非同期 | `getScheduled(completion:)` | - |
| OP-32 | `ntk_notification_get_delivered_async` | 非同期 | `getDelivered(completion:)` | - |
| OP-33 | `ntk_notification_remove_delivered_async` | 非同期 | `removeDelivered(identifier:completion:)`（7 章で足す） | - |
| OP-34 | `ntk_notification_remove_all_delivered_async` | 非同期 | `removeAllDelivered(completion:)`（7 章で足す） | - |
| OP-35 | `ntk_notification_register_category_async` | 非同期 | `registerCategory(_:completion:)` | - |
| OP-36 | `ntk_notification_remove_category_async` | 非同期 | `removeCategory(identifier:completion:)` | - |
| OP-37 | `ntk_notification_set_badge_count_async` | 非同期 | `setBadgeCount(_:completion:)` | - |
| OP-38 | `ntk_notification_get_launch_response_async` | 非同期 | `launchResponse()` | - |
| OP-39 | `ntk_notification_add_interaction_listener` | 同期 | `events.add(_:)`（`.response`） | - |
| OP-40 | `ntk_notification_add_settings_request_listener` | 同期 | `events.add(_:)`（`.openSettings`） | - |
| OP-41 | `ntk_notification_listener_remove` | 同期 | `events.remove(_:)` | - |
| OP-42 | `ntk_share_content_async` | 非同期 | `MacShareManager.share(content:presenter: .foreground, anchor: .presenter, completion:)` | - |
| OP-43 | `ntk_share_with_service_async` | 非同期 | `shareViaService(content:serviceName:)` | - |

### 8.2 公開する関数の全体（104）

| ヘッダー | 数 | 関数 |
|---|---|---|
| `Common.h` | 11 | `ntk_version`、`ntk_last_system_code`、`ntk_string_data`、`ntk_string_size`、`ntk_string_free`、`ntk_bytes_data`、`ntk_bytes_size`、`ntk_bytes_free`、`ntk_string_list_count`、`ntk_string_list_at`、`ntk_string_list_free` |
| `Clipboard.h`（操作） | 16 | OP-01〜OP-16 の関数 |
| `Clipboard.h`（読み取り） | 17 | `ntk_clipboard_read_result_change_count`、`_item_count`、`_type_count`、`_type_at`、`_data`、`_free`（6）。`ntk_clipboard_snapshot_change_count`、`_item_count`、`_type_count`、`_type_at`、`_matching_count`、`_matching_at`、`_free`（7）。`ntk_clipboard_change_scope_kind`、`ntk_clipboard_change_scope_name`、`ntk_clipboard_change_count`、`ntk_clipboard_change_free`（4） |
| `Dialog.h` | 13 | OP-17〜OP-20 の 4 と、`ntk_dialog_result_kind`、`_button`、`_button_title`、`_suppression_checked`、`_path_count`、`_path_at`、`_directory`、`_save_path`、`_free`（9） |
| `Notification.h`（操作） | 21 | OP-21〜OP-41 の関数 |
| `Notification.h`（ビルダー） | 7 | `ntk_notification_content_create`、`_set_body`、`_set_subtitle`、`_set_category`、`_add_user_info`、`_set_badge`、`_free` |
| `Notification.h`（読み取り） | 14 | `ntk_notification_list_count`、`_identifier_at`、`_title_at`、`_body_at`、`_date_millis_at`、`_free`（6）。`ntk_notification_interaction_notification_id`、`_action_id`、`_user_text`、`_user_info_json`、`_is_launch`、`_free`（6）。`ntk_notification_settings_request_notification_id`、`_free`（2） |
| `Share.h` | 5 | OP-42、OP-43 と `ntk_share_result_completed`、`ntk_share_result_service_name`、`ntk_share_result_free` |
| 計 | 104 | |

### 8.3 今のブリッジの 44 関数との対応表

| ブリッジの関数 | C ABI | 振る舞いの差 |
|---|---|---|
| `clipboardCopy`・`clipboardAppend` | OP-01・OP-02 | JSON をやめ構造体（MP2-7） |
| `clipboardRead`・`clipboardReadData`・`clipboardSnapshot` | OP-03〜OP-05 | 結果はハンドル |
| `clipboardClear` | OP-06 | |
| `clipboardCreatePasteboard`・`clipboardRemovePasteboard` | OP-07・OP-08 | |
| `clipboardDetectPatterns`・`clipboardDetectValues`・`clipboardDetectMetadata` | OP-09〜OP-11 | 取り消せる（OP-14） |
| `clipboardAccessBehavior` | OP-12 | 完了で返す |
| `clipboardStartObserving`・`clipboardStopObserving` | OP-15・OP-16 | 受け手が複数、登録ごとの間隔（MP2-8） |
| `clipboardCheckForegroundChange` | OP-13 | |
| `showDialog` | OP-17 | ヘルプは完了でなくイベント（SW-8、MP2-5）。取り消せる |
| `showFileDialog`・`showMultiFileDialog`・`showFolderDialog`・`showMultiFolderDialog` | OP-18 | 選択肢のビットで 1 つに（MP2-4）。選ばずに閉じたら `NONE` で件数 0 |
| `showSaveFileDialog` | OP-19 | 選ばずに閉じたら `NONE` でパス `NULL` |
| `NotificationSetup` | OP-21 | 起動の終わりまでに main から（第 1 部 1.4）。前の delegate に転送 |
| `NotificationRequestPermission` | OP-22 | 拒否は `NONE` で `granted` = 0。選択肢を受ける |
| `NotificationGetAuthorizationStatus` | OP-23 | 列挙で返す（JSON をやめる） |
| `NotificationHasPermission` | OP-24 | |
| `NotificationOpenSettings` | OP-25 | |
| `NotificationShow`・`NotificationUpdate`・`NotificationSchedule` | OP-26〜OP-28 | ビルダーと trigger の構造体 |
| `NotificationCancelScheduled`・`NotificationCancel` | OP-29 | 同じ操作を 1 つに。完了を持つ（MP2-10） |
| `NotificationCancelAllScheduled`・`NotificationCancelAll` | OP-30 | 同上 |
| `NotificationGetScheduled`・`NotificationGetDelivered` | OP-31・OP-32 | 一覧はハンドル |
| `NotificationRemoveDelivered`・`NotificationRemoveAllDelivered` | OP-33・OP-34 | 完了を持つ |
| `NotificationRegisterCategory`・`NotificationRemoveCategory` | OP-35・OP-36 | ほかの category を消さない（SW-22） |
| `NotificationSetActionReceivedCallback`・`NotificationSetTextInputActionReceivedCallback` | OP-39 | 1 つの受け手で両方（`_user_text` で分ける）。複数の登録と解除 |
| `NotificationSetBadgeCount` | OP-37 | |
| `shareContent` | OP-42 | 同時の 2 つ目は `SHOW_FAILED`。結果はハンドル |
| `shareViaService` | OP-43 | 名前（MP2-14） |

数: Clipboard 15、Dialog 6、Notification 21、Share 2 の計 44 がすべて表にある。

### 8.4 ブリッジに無く、足すもの

| 足すもの | 理由 |
|---|---|
| OP-14（検出の取り消し）、OP-20（Dialog の取り消し） | 企画 6 章の「追加」 |
| OP-16、OP-41（受け手の解除） | 同上 |
| OP-38（起動のきっかけの取得）、OP-40（設定の要求のイベント） | 同上 |
| 結果のハンドルと読み取り、ビルダー | JSON をやめる（iOS と同じ） |

## 9. 同期・非同期レイヤー対応表

| OP | C | 受け口 | Manager | system |
|---|---|---|---|---|
| OP-01 | 非同期 | 検査 → main に積む | `@MainActor` 同期 | `NSPasteboard` 同期 |
| OP-02 | 非同期 | 同上 | 同上 | 同上 |
| OP-03 | 非同期 | 同上 | 同上 | 同上（確認が出うる） |
| OP-04 | 非同期 | 同上 | 同上 | 同上 |
| OP-05 | 非同期 | 同上 | 同上 | 同上 |
| OP-06 | 非同期 | 同上 | 同上 | 同上 |
| OP-07 | 非同期 | 同上 | 同上 | 同上 |
| OP-08 | 非同期 | 同上 | 同上 | 同上 |
| OP-09 | 非同期 | 検査、ID、箱 → main | `@MainActor`、task | `detectPatterns` 非同期 |
| OP-10 | 非同期 | 同上 | 同上 | `detectValues` 非同期（確認が出うる） |
| OP-11 | 非同期 | 同上 | 同上 | `detectMetadata` 非同期 |
| OP-12 | 非同期 | 検査 → main | `@MainActor` 同期 | `accessBehavior` |
| OP-13 | 非同期 | 同上 | 同上 | `changeCount` |
| OP-14 | 同期 | 箱を閉じる | `nonisolated` | - |
| OP-15 | 同期 | 帳簿 → main に登録を積む | `@MainActor` | 監視の task |
| OP-16 | 同期 | 帳簿 → main に解除を積む | `@MainActor` | - |
| OP-17 | 非同期 | 検査、ID、箱 → main | 列に積む（D-8 A'） | `runModal` |
| OP-18 | 非同期 | 同上 | 同上 | 同上 |
| OP-19 | 非同期 | 同上 | 同上 | 同上 |
| OP-20 | 同期 | 箱を閉じる | `nonisolated`。完了は run loop の block | `abortModal` |
| OP-21 | 同期（main） | main の確かめ、bundle の確かめ | `@MainActor` 同期 | delegate の代入 |
| OP-22 | 非同期 | bundle の確かめ → main | 非同期 | `requestAuthorization` |
| OP-23 | 非同期 | 同上 | 同上 | `getNotificationSettings` |
| OP-24 | 非同期 | 同上 | 同上 | 同上 |
| OP-25 | 非同期 | 同上 | main | `NSWorkspace.open` |
| OP-26 | 非同期 | 同上 | 非同期 | `add` |
| OP-27 | 非同期 | 同上 | 同上 | 同上 |
| OP-28 | 非同期 | 同上 | 同上 | 同上 |
| OP-29 | 非同期 | 同上 | 同上（7 章） | `removePending...` 同期 |
| OP-30 | 非同期 | 同上 | 同上 | 同上 |
| OP-31 | 非同期 | 同上 | 非同期 | `getPending...` |
| OP-32 | 非同期 | 同上 | 同上 | `getDelivered...` |
| OP-33 | 非同期 | 同上 | 同上（7 章） | `removeDelivered...` 同期 |
| OP-34 | 非同期 | 同上 | 同上 | 同上 |
| OP-35 | 非同期 | 同上 | FIFO | `get`・`set`・読み直し |
| OP-36 | 非同期 | 同上 | 同上 | 同上 |
| OP-37 | 非同期 | 同上 | 非同期 | `setBadgeCount` |
| OP-38 | 非同期 | 同上 | `@MainActor` 同期 | - |
| OP-39 | 同期 | bundle の確かめ、帳簿 → main | `@MainActor` | - |
| OP-40 | 同期 | 同上 | 同上 | - |
| OP-41 | 同期 | 帳簿 → main | 同上 | - |
| OP-42 | 非同期 | 検査 → main | 列（受付で 2 つ目を断る） | ピッカー |
| OP-43 | 非同期 | 検査 → main | `@MainActor` | `NSSharingService.perform` |

### 9.1 C ABI で加わる変換

| 変換 | 中身 |
|---|---|
| 構造体 → Swift の値 | `StructReader`（`struct_size`、配列の要素の大きさ、`reserved` の 0） |
| 文字列 | 厳密な UTF-8（第 1 部 5.8〜5.11）。出力は `ntk_string` か、ハンドルが持つ文字列 |
| エラー | 11 章の表（Swift の case → C の名前）。`system_code` は MP2-12 |
| userInfo | 入力はキーと値、出力は JSON（MP2-11） |
| 日時 | 一覧の `_date_millis_at` は UNIX 時刻のミリ秒 |

## 10. 振る舞いの集合との対応（企画 6 章）

| ID | 種類 | 振る舞い | OP |
|---|---|---|---|
| BH-01 | 操作 | Clipboard の書き込み（copy・append、local only、scope） | OP-01、OP-02 |
| BH-02 | 操作 | Clipboard の読み出し（read・readData・snapshot） | OP-03〜OP-05 |
| BH-03 | 操作 | 貼り付け板の消去・作成・削除 | OP-06〜OP-08 |
| BH-04 | 操作 | 内容を読まない検出（patterns・values・metadata）と、確認の状態・前面の変化 | OP-09〜OP-13 |
| BH-05 | 操作 | Dialog のアラートと 5 種のパネル（開く 4 種・保存） | OP-17〜OP-19 |
| BH-06 | 操作 | 通知の権限（要求・状態・有無）と設定の画面 | OP-22〜OP-25 |
| BH-07 | 操作 | 通知の表示・更新・予約・取り消し・一覧・削除 | OP-26〜OP-34 |
| BH-08 | 操作 | 通知の category とバッジ | OP-35〜OP-37 |
| BH-09 | 操作 | Share（ピッカーと名指しのサービス） | OP-42、OP-43 |
| EV-01 | イベント | Clipboard の変化 | OP-15 |
| EV-02 | イベント | 通知のアクションとテキスト入力のアクション（本文の押下を含む） | OP-39 |
| EV-03 | イベント | Dialog のヘルプ | OP-17 |
| RG-01 | 登録と解除 | Clipboard の受け手の登録と解除（監視の開始と停止を兼ねる） | OP-15、OP-16 |
| RG-02 | 登録と解除 | 通知の受け手の登録と解除 | OP-39〜OP-41 |
| RG-03 | 登録と解除 | delegate を入れる（`NotificationSetup` の置き換え） | OP-21 |
| PR-01 | 追加 | 起動のきっかけになった通知の取得 | OP-38 |
| PR-02 | 追加 | `openSettingsFor` のイベント | OP-40 |
| PR-03 | 追加 | Dialog の取り消しと Clipboard の読み込みの要求ごとの取り消し | OP-14、OP-20 |

区分の数: 操作 9、イベント 3、登録と解除 3、追加 3。2a の照合は、どの行にも OP があり、8.1 のどの OP もどれかの行にあることを照らす（Common の関数は振る舞いの集合の外）。

## 11. エラー

番号は `scripts/c_abi_error_numbers.json` の機能ごとの表（第 1 部 5.10、iOS P1-7）。Swift の case の数値（`errorCode`）は表の 2 列目に書く。

### 11.1 `ntk_dialog_error`

| Swift の case | `errorCode` | C の名前 | 番号 |
|---|---|---|---|
| `invalidConfiguration` | 1301 | `INVALID_PARAMETER` | 1 |
| `noButtons` | 1302 | `INVALID_PARAMETER` | 1 |
| `noPresenter` | 1303 | `SHOW_FAILED` | 10 |
| `notForeground` | 1304 | `NOT_FOREGROUND` | 8 |
| `cancelled` | 1305 | `CANCELED` | 6 |
| `cancelledBySystem` | 1306 | `CANCELED_BY_SYSTEM` | 7 |
| `invalidRequest` | 1307 | `INVALID_PARAMETER`（受け口は箱を使い回さないので起きない） | 1 |
| `executionFailed` | 1308 | `SHOW_FAILED` | 10 |

### 11.2 `ntk_notification_error`

| Swift の case | `errorCode` | C の名前 | 番号 |
|---|---|---|---|
| `unsupportedOS` | 1001 | `NOT_SUPPORTED` | 3 |
| `permissionDenied` | 1002 | `PERMISSION_DENIED`（新しい権限の要求は `NONE` で `granted` = 0。MP2-13 で使うかを決める） | 10 |
| `permissionRequestFailed` | 1003 | `AUTHORIZATION_FAILED` | 20 |
| `delegateNotInstalled` | 1006 | `NOT_INITIALIZED` | 2 |
| `unavailableInProcess` | 1007 | `NOT_SUPPORTED`（入口で戻り値として返すのが先） | 3 |
| `notForeground` | 1008 | `NOT_FOREGROUND`（C の経路では起きない: MP2-1） | 8 |
| `invalidContent` | 1101 | `INVALID_PARAMETER` | 1 |
| `invalidTrigger` | 1102 | `INVALID_PARAMETER` | 1 |
| `invalidCategory`（検査の失敗） | 1103 | `INVALID_PARAMETER` | 1 |
| `invalidCategory`（理由が `notReadBack`） | 1103 | `STORAGE_FAILED`（MP2-16 の (4)） | 13 |
| `invalidUserInfo` | 1105 | `INVALID_PARAMETER` | 1 |
| `addFailed` | 1201 | `ADD_REQUEST_FAILED` | 18 |
| `setBadgeFailed` | 1204 | `SET_BADGE_COUNT_FAILED` | 19 |
| `openSettingsFailed` | 1205 | `SETTINGS_NOT_OPENED` | 15 |
| （main 以外からの install） | - | `WRONG_THREAD` | 16 |

### 11.3 `ntk_clipboard_error`

| Swift の case | `errorCode` | C の名前 | 番号 |
|---|---|---|---|
| `emptyContent` | 1501 | `EMPTY_CONTENT` | 6 |
| `emptyRepresentations` | 1502 | `EMPTY_ITEMS` | 7 |
| `emptyDetectionPatterns` | 1503 | `EMPTY_PATTERNS` | 12 |
| `invalidTypeIdentifier` | 1504 | `INVALID_TYPE` | 13 |
| `invalidPasteboardName` | 1505 | `INVALID_NAME` | 14 |
| `contentTooLarge` | 1506 | `CONTENT_TOO_LARGE` | 18 |
| `pasteboardUnavailable` | 1507 | `UNAVAILABLE` | 9 |
| `cannotReleaseStandardPasteboard` | 1508 | `CANNOT_REMOVE_GENERAL` | 22 |
| `writeRejected` | 1509 | `WRITE_REJECTED`（新。MP2-16 の (1)） | 30 |
| `appendRejected` | 1510 | `WRITE_REJECTED`（新） | 30 |
| `ownershipLost` | 1511 | `OWNERSHIP_LOST`（新） | 31 |
| `emptyTypeFilter` | 1512 | `INVALID_PARAMETER` | 1 |
| `detectionUnavailable` | 1513 | `NOT_SUPPORTED` | 3 |
| `detectionDenied` | 1514 | `READ_NOT_ALLOWED` | 10 |
| `detectionFailed` | 1515 | `DETECTION_FAILED` | 29 |
| `pasteLoadFailed` | 1521 | `LOAD_FAILED`（C の経路では起きない: 貼り付けのボタンを出さない） | 24 |
| `pasteLoadTimedOut` | 1522 | `TIMED_OUT`（同上） | 28 |
| `invalidConfiguration` | 1523 | `INVALID_PARAMETER` | 1 |
| `cancelled` | 1524 | `CANCELED` | 27 |
| `unknown` | 1599 | `UNKNOWN` | 4 |

### 11.4 `ntk_share_error`

| Swift の case | `errorCode` | C の名前 | 番号 |
|---|---|---|---|
| `noValidItems` | 1401 | `EMPTY_CONTENT` | 7 |
| `invalidURL` | 1402 | `INVALID_URI` | 17 |
| `imageLoadFailed` | 1403 | `IMAGE_LOAD_FAILED` | 18 |
| `fileNotFound` | 1404 | `FILE_NOT_FOUND` | 9 |
| `noAnchorView` | 1405 | `SHOW_FAILED` | 19 |
| `serviceUnavailable` | 1406 | `NO_SHARE_TARGET` | 8 |
| `presentationFailed` | 1407 | `ACTIVITY_FAILED` | 21 |
| `alreadyInProgress` | 1408 | `SHOW_FAILED` | 19 |
| `invalidItem` | 1409 | `INVALID_PARAMETER` | 1 |
| `notForeground` | 1410 | `NOT_FOREGROUND` | 6 |
| `noPresenter` | 1411 | `SHOW_FAILED` | 19 |

### 11.5 番号の表（`scripts/c_abi_error_numbers.json`）

- 足すもの: Clipboard の表に `WRITE_REJECTED`（30）と `OWNERSHIP_LOST`（31）（MP2-16 の (1)。決まったら TA-1 で）。ほかの機能の表は変えない
- 2a の照合が、macOS のヘッダーの列挙の値 = この表 = Android・iOS のヘッダーの同じ名前の値であることを照らす
- `CANCELED_BY_SYSTEM`（Share の 20）は表に残り、macOS の Share は返さない（MP1-19）

## 12. テスト設計

### 12.1 C ABI のテスト（`MacLibraryCApiTests`。XCTest から C の関数を呼ぶ）

通常・ASan・TSan の 3 通りで、15 と 26 の VM で流す（MP1-22。`scripts/test_mac.sh --capi`）。ホストは権限を一度も求めない専用のアプリ（`MacLibraryCApiTestHost`）で、UI テスト用のアプリと bundle を分ける。

| 観点 | 中身 |
|---|---|
| 入口の検査 | 8.2 のすべての関数で、`NULL`（`callback` を含む）、厳密な UTF-8 の拒否、`struct_size`（小さい、上限、知らない部分の 0 と 0 以外、`reserved`）、配列の要素の `struct_size`、範囲（列挙とビット）。出力の引数に入口で `NULL` を書くこと。網羅は 2a で照らす |
| 入口と完了の分け方（AP-19） | 件数 0（`EMPTY_ITEMS`・`EMPTY_PATTERNS`・`EMPTY_CONTENT`）、ボタン 0、範囲外の trigger が戻り値で返り、完了は呼ばれず、`release` が戻る前に 1 回 |
| 写しの表 | 受け口の純粋な関数（Swift の case → C の名前）を `@testable import MacLibraryCApi` で、11 章の全行と比べる |
| 完了 | 非同期の OP がちょうど 1 回、main で、main から呼んだときは戻った後。`release` がちょうど 1 回 |
| main を待たない | main を止めた状態で `ntk_notification_install` のほかの全関数が待たずに戻る。受け付けたものは後で main で 1 回ずつ。通知センターと共有のサービスに届かないよう、受け口の中の口を偽物に差し替える |
| 取り消し | OP-20: `CANCELED` で 1 回（main の run loop の block で。main キューの完了との順を約束しないので、どちらの順でも `release` が 1 回で `user_data` に二度触れないことの組。第 1 部 5.7）。OP-14: `CANCELED` で 1 回、受付の直後の取り消しで検出を呼ばない。知らない ID と完了の後の ID は `NONE` |
| イベント | 同じ種類に 2 つの登録で両方に届く、解除の後に届かない、保っていたイベントが最初の登録に届く、配っている最中の解除と登録（AP-21） |
| bundle の無いプロセス | 全部の通知の関数が `NOT_SUPPORTED` を戻り値で返し、プロセスが落ちない（xctest は `.app` でないので、受け口の判定がそのまま確かめられる。MP1-7、Swift の設計書 8.5.4） |
| Share の同時の 2 つ目 | 受付の時点で `SHOW_FAILED`（受け口の中の口を偽物にして、1 つ目が結果を待っている間） |
| 構造体の配置 | 付録 A の各構造体の `sizeof` と `offsetof` を arm64 と x86_64 で |
| system_code | MP2-12 の写し（`FailureDetail` の code、無ければ 0） |
| 実行時のクラス | `@objc` で名前を固定したクラスが無い（D-11） |
| ログ | 受け口のソースを `LibraryLogAuditTests` と同じ規則で監査する（`.public` は件数・真偽値・case 名、秘密の値は出さない） |

### 12.2 VM の上の通しの確かめ

| 観点 | 中身 |
|---|---|
| 通知のイベント | C から出した通知を UI テストで押し、OP-39 の受け手に届く（本文・アクション・テキスト入力）。コールドスタートと `_is_launch`（install は `main` の中） |
| 前の delegate | ホストが先に入れた delegate に、印の無い通知が転送される（MM-7 の C 版） |
| Dialog | C から出したアラート・パネルを UI テストで押し、結果の値。ヘルプのイベント。取り消し（ホストのモーダルの上でも。D21 の C 版） |
| Share | C から開いたピッカーで Copy を選び `completed` と `service_name`。同時の 2 つ目が `SHOW_FAILED` |
| Clipboard | 名前付きの貼り付け板で書いて読む。一般の貼り付け板の確認は VM だけ |
| 権限の事前の確かめ | G2-1 の測り（MP2-13） |

### 12.3 機械照合（2a）

- `scripts/check_c_abi_contract_mac.py` を `scripts/c_abi_contract_common.py` の上に作る（iOS と同じ形）。入力: 付録 A、8.1、8.2、10 章、11 章、`mac/MacLibraryCApi/include/NativeToolkitC/*.h`
- 照らすもの:
  - 8.2 = ヘッダー = 付録 A の関数（合計 104）、宣言の一致
  - 10 章のどの行にも OP があり、8.1 のどの OP もどれかの行にある。区分の数
  - 11 章の値 = ヘッダーの列挙、`scripts/c_abi_error_numbers.json` = macOS・iOS・Android のヘッダー
  - `ClipboardError`・`ShareError`・`DialogError`・`NotificationDomainError` の全 case が 11 章の表にある（順は見ない）
  - 4 つの OS の `Common.h` の一致（コメントを除く）
  - **`IosLibraryCApi/Common/` と `MacLibraryCApi/Common/` の写しの一致**（名前の置き換えのあとで同じ。違ってよいファイルは理由つきの許しの表）
  - 名前の規則（`ntk_<機能>_`、`_async`、`_free`）、ASCII
  - 8.1 の「Swift の口」が swiftinterface にある
- ヘッダーだけのコンパイル（C99、C11、C++、Objective-C。`-Wall -Wextra -Werror`）
- ビルドの後: arm64 と x86_64 の `nm -gU` の `_ntk_*` = 8.2
- `scripts/check_manual_c_examples_mac.py`（マニュアルの C の例が付録 A の宣言で組める。例が無いときは SKIP）
- 自己テストで、各照合を 1 つずつ壊すと落ちる。iOS・Android・Windows の照合も今と同じに通る

### 12.4 smoke（`MacLibraryCApiSmoke`）

配布物の 2 つの xcframework だけで組む C / Objective-C のアプリ（Swift のコードを持たない）。Xcode 26.6 と 26.3 で組み、arm64 と Rosetta の x86_64 で動かす。`ntk_notification_install`、名前付きの貼り付け板の書き込みと読み取り、Dialog（表示の後に `ntk_dialog_cancel` で `CANCELED` まで）を通し、各要求の完了と `release` が main で 1 回ずつ来ることを数える。Hardened Runtime と sandbox の組み合わせ、同じ Team と Library Validation の正の例・ad-hoc の失敗の例（企画 7 章）。sandbox の C のホストでパネルのパスを後から読み、そのファイルを Share に渡す（決定の文書 8.6）。VM で流す。

### 12.5 配布物の照合（`check_mac_dist.py`）と変異

- `check_mac_dist.py` の項目は企画 7.3 の表のとおり（公開シンボル = 8.2、capi が Swift の API を出さない、依存、`__cxa_atexit` が無い、install name と rpath、版付きの構成の symlink、minos 15.0、版、署名、ヘッダー、スライス）
- 足した検査は、契約を保ったまま形を変える変異で壊して落ちることを確かめる（`common.md`「検査の書き方」）

## 13. 実装タスク分解

| ID | 内容 | 見積 | 依存 | 完了の条件 |
|---|---|---|---|---|
| TB-0 | 7 章の変更（MP2-10 の口と Swift のテスト、文書の直し） | 1.0日 | - | 足した口のテスト、swiftinterface の差、7 章のすべての行 |
| TA-1 | `check_c_abi_contract_mac.py`、番号の表、ほかの OS の照合を OS の数によらない形に | 1.0日 | TB-0 | 付録 A で通る（`--design-only`）。自己テストで壊すと落ちる。`Common/` の写しの照合 |
| TA-2 | `check_manual_c_examples_mac.py` | 0.5日 | TA-1 | 例が無いときは SKIP |
| TB-1 | `MacLibraryCApi` の本番の形（5.6）、5 つの公開ヘッダー、`ntk_notification_install` | 1.0日 | TB-0 | `--design-only` なしで通る。ヘッダーだけのコンパイル |
| TB-2 | `Common/` の写し、版の確かめ、テストのホストと UI テスト用のアプリ、`test_mac.sh` の区分 | 1.5日 | TB-1 | 第 1 部 5.7 の `release` と完了のテスト。`Common/` の照合が通る |
| TB-3 | Clipboard（OP-01〜OP-16） | 1.5日 | TB-2 | 12.1 の Clipboard と取り消し・イベントの行 |
| TB-4 | Dialog（OP-17〜OP-20） | 1.0日 | TB-2 | 12.1 の取り消しの行、12.2 の Dialog |
| TB-5 | 通知のビルダー・trigger・category（OP-26〜OP-28・OP-35・OP-36 の入力） | 1.0日 | TB-2 | 写しの関数まで |
| TB-6 | 通知の操作とイベント（OP-21〜OP-41） | 1.5日 | TB-5 | 12.1 の bundle の無いプロセスの行、12.2 の通知のイベント・前の delegate |
| TB-7 | Share（OP-42、OP-43） | 0.5日 | TB-2 | 12.1 の Share の行、12.2 の Share |
| TB-8 | main を待たないことのテスト、競合の再現、ASan・TSan | 1.0日 | TB-3〜TB-7 | 全関数。未実装の一覧が空（`--require-complete`） |
| TB-9 | dist、`check_mac_dist.py`、smoke | 1.5日 | TB-8 | 12.4、12.5 |
| TC-1 | `unity-native-plugin` に渡す対応表と移行の手引き（16 章） | 0.5日 | TB-9 | 8.3 と 16 章を渡した |

合計見積: 13.5 日（TA 1.5、TB 11.5、TC 0.5）。

## 14. リスクと緩和策

| リスク | 緩和策 |
|---|---|
| MP2-13 の測りで、権限なしの `add` が黙って成功すると分かる | iOS P2-10 の形に決め直す（受け口の事前の確かめ）。Swift の口は変えない |
| Share の枠の扱いが G2-2 で変わる | C の契約（完了 1 回、2 つ目は `SHOW_FAILED`）は変わらない。第 1 部 0.1 の弱点の行だけが変わる |
| Dialog の取り消しの完了の順（run loop） | 2b の状態機械のテストで、どちらの順でも `release` が 1 回（12.1） |
| ASan・TSan をこの Mac で流せない | VM で流す（MP1-22）。この Mac では純粋な検査だけを U-29 の監査に載せる |
| `Common/` の写しが iOS とずれる | 2a の照合（12.3）。違いは理由つきの許しの表 |

## 15. Definition of Done

### 15.1 機能

- 8.1 の 43 の操作が付録 A の宣言で実装され、10 章のどの振る舞いにも OP がある
- 11 章の写しが全 case で実装と一致する

### 15.2 品質

- 12.1 が 15 と 26 の VM で通常・ASan・TSan で通る。12.2 の UI テストが通る
- 12.3 の照合が `--library --require-complete` で通る。自己テストで壊すと落ちる
- エラー・警告 0（Xcode 26.6 と 26.3）

### 15.3 構成と文書

- `check_mac_dist.py` が最後の dist で通り、smoke が 26.6 と 26.3、arm64 と x86_64 で通る
- C ABI の Doxygen が付録 A の宣言から作れる

## 16. `unity-native-plugin` に渡す範囲

8.3 の対応表（ブリッジの 44 関数 → C の関数と振る舞いの差）、11 章の番号、付録 A のヘッダー、起動の終わりまでに main から `ntk_notification_install` を呼ぶ形（第 1 部 1.4、10 章）。EditMode と JSON のテストの数は、`unity-native-plugin` の実物で数えてから申し送りに書く（第 1 部 8 章）。

## 付録 A. 公開ヘッダーの宣言

この下書きでは宣言の形だけを置く（Doxygen の文は 2b でヘッダーに書き、2a の照合が付録 A と比べる）。各構造体は `uint32_t struct_size; uint32_t reserved0;` で始め、8 バイトの配置（`#pragma pack(push, 8)`）。

### A.1 `NativeToolkitC/Common.h`

iOS の `Common.h` と同じ宣言（`NTK_CALL`、`NTK_VERSION_*`、`ntk_release_fn`、`ntk_version`、`ntk_last_system_code`、`ntk_string`・`ntk_bytes`・`ntk_string_list` の読み取りと `_free`）。違うのはファイルの先頭のコメント（macOS の `ntk_last_system_code` の意味。MP2-12）だけで、2a の照合はコメントを除いて比べる。

### A.2 `NativeToolkitC/Clipboard.h`

```c
typedef uint32_t ntk_clipboard_error;
typedef uint32_t ntk_clipboard_scope_kind;      /* GENERAL 0, NAMED 1, UNIQUE 2 */
typedef uint32_t ntk_clipboard_patterns;        /* bits, ClipboardDetectionPattern order */
typedef uint32_t ntk_clipboard_metadata_types;  /* bits: CONTENT_TYPE */
typedef uint32_t ntk_clipboard_access_behavior; /* DEFAULT 0 .. UNAVAILABLE 4 */

typedef struct ntk_clipboard_read_result ntk_clipboard_read_result;
typedef struct ntk_clipboard_snapshot ntk_clipboard_snapshot;
typedef struct ntk_clipboard_change ntk_clipboard_change;

typedef struct ntk_clipboard_scope { uint32_t struct_size; uint32_t reserved0;
    ntk_clipboard_scope_kind kind; uint32_t reserved1; const char* name; } ntk_clipboard_scope;
typedef struct ntk_clipboard_representation { uint32_t struct_size; uint32_t reserved0;
    const char* type; const uint8_t* data; size_t size; } ntk_clipboard_representation;
typedef struct ntk_clipboard_item { uint32_t struct_size; uint32_t reserved0;
    const ntk_clipboard_representation* representations; size_t representation_count; } ntk_clipboard_item;
typedef struct ntk_clipboard_content { uint32_t struct_size; uint32_t reserved0;
    const ntk_clipboard_item* items; size_t item_count; } ntk_clipboard_content;
typedef struct ntk_clipboard_write_options { uint32_t struct_size; uint32_t reserved0;
    uint8_t local_only; uint8_t reserved1[7]; } ntk_clipboard_write_options;
typedef struct ntk_clipboard_create_request { uint32_t struct_size; uint32_t reserved0;
    ntk_clipboard_scope_kind kind; uint32_t reserved1; const char* name; } ntk_clipboard_create_request;

typedef void (NTK_CALL *ntk_clipboard_done_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code);
typedef void (NTK_CALL *ntk_clipboard_change_count_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count);
typedef void (NTK_CALL *ntk_clipboard_read_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_read_result* result);
typedef void (NTK_CALL *ntk_clipboard_bytes_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data);
typedef void (NTK_CALL *ntk_clipboard_snapshot_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_snapshot* snapshot);
typedef void (NTK_CALL *ntk_clipboard_scope_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_scope_kind kind, ntk_string* name);
typedef void (NTK_CALL *ntk_clipboard_patterns_fn)(void* user_data, uint64_t request_id, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_patterns patterns);
typedef void (NTK_CALL *ntk_clipboard_values_fn)(void* user_data, uint64_t request_id, ntk_clipboard_error error, uint32_t system_code, ntk_string* values_json);
typedef void (NTK_CALL *ntk_clipboard_metadata_fn)(void* user_data, uint64_t request_id, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_metadata_types types, ntk_string* content_type);
typedef void (NTK_CALL *ntk_clipboard_access_behavior_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_clipboard_access_behavior behavior);
typedef void (NTK_CALL *ntk_clipboard_bool_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, int changed);
typedef void (NTK_CALL *ntk_clipboard_change_fn)(void* user_data, ntk_clipboard_change* change);

ntk_clipboard_error NTK_CALL ntk_clipboard_copy_async(const ntk_clipboard_content* content, const ntk_clipboard_write_options* options, const ntk_clipboard_scope* scope, ntk_clipboard_change_count_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_append_async(const ntk_clipboard_content* content, const ntk_clipboard_write_options* options, const ntk_clipboard_scope* scope, ntk_clipboard_change_count_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_read_async(const ntk_clipboard_scope* scope, ntk_clipboard_read_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_read_data_async(const char* type, const ntk_clipboard_scope* scope, ntk_clipboard_bytes_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_get_snapshot_async(const char* const* matching_types, size_t matching_type_count, const ntk_clipboard_scope* scope, ntk_clipboard_snapshot_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_clear_async(const ntk_clipboard_scope* scope, ntk_clipboard_change_count_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_create_pasteboard_async(const ntk_clipboard_create_request* request, ntk_clipboard_scope_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_remove_pasteboard_async(const ntk_clipboard_scope* scope, ntk_clipboard_done_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_detect_patterns_async(ntk_clipboard_patterns patterns, const ntk_clipboard_scope* scope, ntk_clipboard_patterns_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_clipboard_error NTK_CALL ntk_clipboard_detect_values_async(ntk_clipboard_patterns patterns, const ntk_clipboard_scope* scope, ntk_clipboard_values_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_clipboard_error NTK_CALL ntk_clipboard_detect_metadata_async(const ntk_clipboard_scope* scope, ntk_clipboard_metadata_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_clipboard_error NTK_CALL ntk_clipboard_get_access_behavior_async(const ntk_clipboard_scope* scope, ntk_clipboard_access_behavior_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_check_foreground_change_async(const ntk_clipboard_scope* scope, ntk_clipboard_bool_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_cancel_load(uint64_t request_id);
ntk_clipboard_error NTK_CALL ntk_clipboard_add_change_listener(const ntk_clipboard_scope* scope, double interval_seconds, ntk_clipboard_change_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_registration);
ntk_clipboard_error NTK_CALL ntk_clipboard_listener_remove(uint64_t registration);

int64_t        NTK_CALL ntk_clipboard_read_result_change_count(const ntk_clipboard_read_result* result);
size_t         NTK_CALL ntk_clipboard_read_result_item_count(const ntk_clipboard_read_result* result);
size_t         NTK_CALL ntk_clipboard_read_result_type_count(const ntk_clipboard_read_result* result, size_t item);
const char*    NTK_CALL ntk_clipboard_read_result_type_at(const ntk_clipboard_read_result* result, size_t item, size_t index, size_t* out_size);
const uint8_t* NTK_CALL ntk_clipboard_read_result_data(const ntk_clipboard_read_result* result, size_t item, const char* type, size_t* out_size);
void           NTK_CALL ntk_clipboard_read_result_free(ntk_clipboard_read_result* result);
int64_t        NTK_CALL ntk_clipboard_snapshot_change_count(const ntk_clipboard_snapshot* snapshot);
size_t         NTK_CALL ntk_clipboard_snapshot_item_count(const ntk_clipboard_snapshot* snapshot);
size_t         NTK_CALL ntk_clipboard_snapshot_type_count(const ntk_clipboard_snapshot* snapshot, size_t item);
const char*    NTK_CALL ntk_clipboard_snapshot_type_at(const ntk_clipboard_snapshot* snapshot, size_t item, size_t index, size_t* out_size);
size_t         NTK_CALL ntk_clipboard_snapshot_matching_count(const ntk_clipboard_snapshot* snapshot);
int64_t        NTK_CALL ntk_clipboard_snapshot_matching_at(const ntk_clipboard_snapshot* snapshot, size_t index);
void           NTK_CALL ntk_clipboard_snapshot_free(ntk_clipboard_snapshot* snapshot);
ntk_clipboard_scope_kind NTK_CALL ntk_clipboard_change_scope_kind(const ntk_clipboard_change* change);
const char*    NTK_CALL ntk_clipboard_change_scope_name(const ntk_clipboard_change* change, size_t* out_size);
int64_t        NTK_CALL ntk_clipboard_change_count(const ntk_clipboard_change* change);
void           NTK_CALL ntk_clipboard_change_free(ntk_clipboard_change* change);
```

### A.3 `NativeToolkitC/Dialog.h`

```c
typedef uint32_t ntk_dialog_error;
typedef uint32_t ntk_dialog_style;        /* INFORMATIONAL 0, WARNING 1, CRITICAL 2 */
typedef uint32_t ntk_dialog_icon_kind;    /* NONE 0, SYSTEM_SYMBOL 1, FILE_PATH 2, NAMED_IMAGE 3, APP_ICON 4, SYSTEM_IMAGE 5 */
typedef uint32_t ntk_dialog_open_flags;   /* bits: CHOOSE_FILES, CHOOSE_DIRECTORIES, MULTIPLE, SHOW_HIDDEN, CAN_CREATE_DIRECTORIES, TREAT_PACKAGES_AS_DIRECTORIES, RESOLVE_ALIASES */
typedef uint32_t ntk_dialog_result_kind;  /* BUTTON 0, OPEN_PANEL 1, SAVE_PANEL 2 */
typedef struct ntk_dialog_result ntk_dialog_result;

typedef struct ntk_dialog_button { uint32_t struct_size; uint32_t reserved0;
    const char* title; const char* key_equivalent; uint8_t is_default; uint8_t reserved1[7]; } ntk_dialog_button;
typedef struct ntk_dialog_alert_request { uint32_t struct_size; uint32_t reserved0;
    const char* title; const char* message; ntk_dialog_style style; ntk_dialog_icon_kind icon_kind;
    const char* icon_value; const ntk_dialog_button* buttons; size_t button_count;
    const char* suppression_title; } ntk_dialog_alert_request;
typedef struct ntk_dialog_open_panel_request { uint32_t struct_size; uint32_t reserved0;
    const char* title; const char* message; ntk_dialog_open_flags flags; uint32_t reserved1;
    const char* const* allowed_types; size_t allowed_type_count; const char* directory; const char* prompt; } ntk_dialog_open_panel_request;
typedef struct ntk_dialog_save_panel_request { uint32_t struct_size; uint32_t reserved0;
    const char* title; const char* message; const char* name_field;
    const char* const* allowed_types; size_t allowed_type_count; const char* directory; } ntk_dialog_save_panel_request;

typedef void (NTK_CALL *ntk_dialog_result_fn)(void* user_data, uint64_t request_id, ntk_dialog_error error, uint32_t system_code, ntk_dialog_result* result);
typedef void (NTK_CALL *ntk_dialog_help_fn)(void* user_data, uint64_t request_id);

ntk_dialog_error NTK_CALL ntk_dialog_show_alert_async(const ntk_dialog_alert_request* request, ntk_dialog_help_fn help, ntk_dialog_result_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_dialog_error NTK_CALL ntk_dialog_show_open_panel_async(const ntk_dialog_open_panel_request* request, ntk_dialog_result_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_dialog_error NTK_CALL ntk_dialog_show_save_panel_async(const ntk_dialog_save_panel_request* request, ntk_dialog_result_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_dialog_error NTK_CALL ntk_dialog_cancel(uint64_t request_id);

ntk_dialog_result_kind NTK_CALL ntk_dialog_result_kind(const ntk_dialog_result* result);
int32_t     NTK_CALL ntk_dialog_result_button(const ntk_dialog_result* result);
const char* NTK_CALL ntk_dialog_result_button_title(const ntk_dialog_result* result, size_t* out_size);
int         NTK_CALL ntk_dialog_result_suppression_checked(const ntk_dialog_result* result);
size_t      NTK_CALL ntk_dialog_result_path_count(const ntk_dialog_result* result);
const char* NTK_CALL ntk_dialog_result_path_at(const ntk_dialog_result* result, size_t index, size_t* out_size);
const char* NTK_CALL ntk_dialog_result_directory(const ntk_dialog_result* result, size_t* out_size);
const char* NTK_CALL ntk_dialog_result_save_path(const ntk_dialog_result* result, size_t* out_size);
void        NTK_CALL ntk_dialog_result_free(ntk_dialog_result* result);
```

### A.4 `NativeToolkitC/Notification.h`

```c
typedef uint32_t ntk_notification_error;
typedef uint32_t ntk_notification_authorization_status; /* NOT_DETERMINED 0 .. UNSUPPORTED 4 */
typedef uint32_t ntk_notification_permission_options;   /* bits: ALERT, SOUND, BADGE, PROVISIONAL, PROVIDES_APP_SETTINGS; 0 = default */
typedef uint32_t ntk_notification_trigger_kind;         /* IMMEDIATE 0, TIME_INTERVAL 1, CALENDAR 2 */
typedef uint32_t ntk_notification_calendar_fields;      /* bits: YEAR, MONTH, DAY, HOUR, MINUTE, SECOND, WEEKDAY */
typedef struct ntk_notification_content ntk_notification_content;
typedef struct ntk_notification_list ntk_notification_list;
typedef struct ntk_notification_interaction ntk_notification_interaction;
typedef struct ntk_notification_settings_request ntk_notification_settings_request;

typedef struct ntk_notification_trigger { uint32_t struct_size; uint32_t reserved0;
    ntk_notification_trigger_kind kind; uint8_t repeats; uint8_t reserved1[3]; double seconds;
    ntk_notification_calendar_fields calendar_fields; int32_t year; int32_t month; int32_t day;
    int32_t hour; int32_t minute; int32_t second; int32_t weekday; } ntk_notification_trigger;
typedef struct ntk_notification_action { uint32_t struct_size; uint32_t reserved0;
    const char* id; const char* title; const char* text_input_placeholder;
    uint8_t is_foreground; uint8_t is_text_input; uint8_t reserved1[6]; } ntk_notification_action;
typedef struct ntk_notification_category { uint32_t struct_size; uint32_t reserved0;
    const char* id; const ntk_notification_action* actions; size_t action_count; } ntk_notification_category;

typedef void (NTK_CALL *ntk_notification_done_fn)(void* user_data, ntk_notification_error error, uint32_t system_code);
typedef void (NTK_CALL *ntk_notification_bool_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, int value);
typedef void (NTK_CALL *ntk_notification_status_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, ntk_notification_authorization_status status);
typedef void (NTK_CALL *ntk_notification_list_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, ntk_notification_list* list);
typedef void (NTK_CALL *ntk_notification_launch_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, ntk_notification_interaction* interaction);
typedef void (NTK_CALL *ntk_notification_interaction_fn)(void* user_data, ntk_notification_interaction* interaction);
typedef void (NTK_CALL *ntk_notification_settings_request_fn)(void* user_data, ntk_notification_settings_request* request);

ntk_notification_error NTK_CALL ntk_notification_install(void);
ntk_notification_error NTK_CALL ntk_notification_request_permission_async(ntk_notification_permission_options options, ntk_notification_bool_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_authorization_status_async(ntk_notification_status_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_has_permission_async(ntk_notification_bool_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_open_settings_async(ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_show_async(const ntk_notification_content* content, const ntk_notification_trigger* trigger, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_update_async(const char* identifier, const ntk_notification_content* content, const ntk_notification_trigger* trigger, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_schedule_async(const ntk_notification_content* content, const ntk_notification_trigger* trigger, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_cancel_scheduled_async(const char* identifier, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_cancel_all_scheduled_async(ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_scheduled_async(ntk_notification_list_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_delivered_async(ntk_notification_list_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_remove_delivered_async(const char* identifier, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_remove_all_delivered_async(ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_register_category_async(const ntk_notification_category* category, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_remove_category_async(const char* identifier, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_set_badge_count_async(int32_t count, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_launch_response_async(ntk_notification_launch_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_add_interaction_listener(ntk_notification_interaction_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_registration);
ntk_notification_error NTK_CALL ntk_notification_add_settings_request_listener(ntk_notification_settings_request_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_registration);
ntk_notification_error NTK_CALL ntk_notification_listener_remove(uint64_t registration);

ntk_notification_error NTK_CALL ntk_notification_content_create(const char* id, const char* title, ntk_notification_content** out_content);
ntk_notification_error NTK_CALL ntk_notification_content_set_body(ntk_notification_content* content, const char* body);
ntk_notification_error NTK_CALL ntk_notification_content_set_subtitle(ntk_notification_content* content, const char* subtitle);
ntk_notification_error NTK_CALL ntk_notification_content_set_category(ntk_notification_content* content, const char* category_id);
ntk_notification_error NTK_CALL ntk_notification_content_add_user_info(ntk_notification_content* content, const char* key, const char* value);
ntk_notification_error NTK_CALL ntk_notification_content_set_badge(ntk_notification_content* content, int32_t badge);
void                   NTK_CALL ntk_notification_content_free(ntk_notification_content* content);

size_t      NTK_CALL ntk_notification_list_count(const ntk_notification_list* list);
const char* NTK_CALL ntk_notification_list_identifier_at(const ntk_notification_list* list, size_t index, size_t* out_size);
const char* NTK_CALL ntk_notification_list_title_at(const ntk_notification_list* list, size_t index, size_t* out_size);
const char* NTK_CALL ntk_notification_list_body_at(const ntk_notification_list* list, size_t index, size_t* out_size);
int64_t     NTK_CALL ntk_notification_list_date_millis_at(const ntk_notification_list* list, size_t index);
void        NTK_CALL ntk_notification_list_free(ntk_notification_list* list);
const char* NTK_CALL ntk_notification_interaction_notification_id(const ntk_notification_interaction* interaction, size_t* out_size);
const char* NTK_CALL ntk_notification_interaction_action_id(const ntk_notification_interaction* interaction, size_t* out_size);
const char* NTK_CALL ntk_notification_interaction_user_text(const ntk_notification_interaction* interaction, size_t* out_size);
const char* NTK_CALL ntk_notification_interaction_user_info_json(const ntk_notification_interaction* interaction, size_t* out_size);
int         NTK_CALL ntk_notification_interaction_is_launch(const ntk_notification_interaction* interaction);
void        NTK_CALL ntk_notification_interaction_free(ntk_notification_interaction* interaction);
const char* NTK_CALL ntk_notification_settings_request_notification_id(const ntk_notification_settings_request* request, size_t* out_size);
void        NTK_CALL ntk_notification_settings_request_free(ntk_notification_settings_request* request);
```

### A.5 `NativeToolkitC/Share.h`

```c
typedef uint32_t ntk_share_error;
typedef uint32_t ntk_share_item_kind;   /* TEXT 0, URL 1, IMAGE_FILE 2, FILE 3 */
typedef struct ntk_share_result ntk_share_result;

typedef struct ntk_share_item { uint32_t struct_size; uint32_t reserved0;
    ntk_share_item_kind kind; uint32_t reserved1; const char* value; } ntk_share_item;
typedef struct ntk_share_request { uint32_t struct_size; uint32_t reserved0;
    const ntk_share_item* items; size_t item_count;
    const char* const* excluded_service_titles; size_t excluded_service_title_count;
    const char* const* recipients; size_t recipient_count; const char* subject; } ntk_share_request;

typedef void (NTK_CALL *ntk_share_result_fn)(void* user_data, ntk_share_error error, uint32_t system_code, ntk_share_result* result);

ntk_share_error NTK_CALL ntk_share_content_async(const ntk_share_request* request, ntk_share_result_fn callback, void* user_data, ntk_release_fn release);
ntk_share_error NTK_CALL ntk_share_with_service_async(const char* service_name, const ntk_share_request* request, ntk_share_result_fn callback, void* user_data, ntk_release_fn release);
int             NTK_CALL ntk_share_result_completed(const ntk_share_result* result);
const char*     NTK_CALL ntk_share_result_service_name(const ntk_share_result* result, size_t* out_size);
void            NTK_CALL ntk_share_result_free(ntk_share_result* result);
```
