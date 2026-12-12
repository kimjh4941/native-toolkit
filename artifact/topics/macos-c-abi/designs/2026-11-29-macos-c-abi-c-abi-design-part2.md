# macOS ライブラリ C ABI 実装設計書（第 2 部: 関数・対応表・ヘッダー）

## 基本情報

| 項目 | 内容 |
|---|---|
| 対象企画書 | `artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md`（以下「企画」）と `plans/2026-11-22-macos-c-abi-decisions.md`（以下「決定の文書」） |
| 対象段階 | 段階 2（2a の機械照合、2b の実装、2c に渡す対応表）の前 |
| 対象 OS | macOS 15.0 以降（D-15）。スライスは `macos-arm64_x86_64` の 1 つ（D-11） |
| 作成日 | 2026-11-29（第 3 版、2026-11-30。レビュー v1・v2 を反映。17 章） |
| 状態 | **決定（2026-11-30）**。MP2-1〜MP2-24 はすべて推奨のとおり（親の判断。v2 のレビューの後、v3 は回さない。`reviews/2026-11-30-macos-c-abi-c-abi-design-part2-review-v2.md`）。測ってから確かめるもの（MP2-10・MP2-13・MP2-16 の (4)・MP2-21・MP2-23 と Share の枠）は TM-1 の結果で見直す。**TM-1 の後（2026-11-30）: MP2-13 を iOS P2-10 の形に決め直した（17.2）**。**2026-12-01: iOS と同じ名前で値・型・意味が違った宣言を iOS に合わせ、OS をまたぐ照らしを足した（17.5、16 章、12.3）** |
| ブランチ | `feature/NTKIT-19` |
| 前段階 | 第 1 部（`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`。以下「第 1 部」。提案は MP1-n）、段階 1b（Swift の API の補完。Swift の設計書 `designs/2026-11-30-macos-c-abi-swift-api-design.md`。以下「Swift の設計書」。提案は SW-n。作業の記録は `results/2026-11-30-macos-c-abi-stage1b-working-notes.md`。以下「1b の記録」。レビューは `reviews/2026-11-29-macos-c-abi-stage1b-review.md`） |
| 手本 | iOS の C ABI の設計書の第 2 部（`artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md`。以下「iOS 第 2 部」。提案は「iOS P2-n」）と、実物の `ios/IosLibraryCApi/`（ヘッダー、`IosLibraryCApi/Common/`、`IosLibraryCApi.exp`） |
| 元にした文書 | 今のブリッジ（`mac/UnityMacPlugin/`。44 関数）、公開 API（`results/swiftinterface/MacLibrary-after-1b-review-v1.swiftinterface`）、`scripts/common/c_abi_error_numbers.json` |
| レビュー | v1（Claude: A 3・B 7・C 6、Codex: A 8（致命的 7）・B 11・C 2）と v2（Claude: A 1・B 2・C 5、Codex: A 2・B 3・C 1。親の判定で致命的 0）。全文は scratchpad の `review/part2-claude-v1.md`・`-v2.md`、`review/part2-codex-v1.md`・`-v2.md`。指摘と直したことは 17 章 |
| 章立て | iOS 第 2 部と同じ番号にする（8.1 の操作、8.2 の関数の全体、10 章の振る舞いの集合、11 章のエラー、付録 A）。2a の機械照合が同じ見出しを読むため |

- **`PLANNED_SYMBOLS_EXEMPT`**: この設計書は、まだ書かれていない C ABI の名前（`ntk_*`）と受け口、`MacLibrary` に足す口（7 章）を定める。名前が実装にあるかの照合は 2a の機械照合と 2b の DoD が受け持つ
- **公開 API の数**: **公開 OP**: OP-01〜OP-43 の **43 件**。公開する関数は 104（8.2）。iOS は 46 と 134、Android は 56 と 155、Windows は 47 と 105

## 0. この設計書で決めること

ID は `MP2-n`（第 2 部）。第 1 部の `MP1-n` と Swift の設計書の `SW-n` は変えない（直す所は 7 章）。**2026-11-30 にすべて推奨のとおり決めた**（親の判断）。

| ID | 決めること | 案と推奨 | 理由 |
|---|---|---|---|
| MP2-1 | 入口と表示元 | **推奨: 受け口は機能ごとの Manager だけを呼ぶ**（`MacClipboardManager`、`MacDialogManager`、`MacNotificationManager`、`MacShareManager`。MP1-2）。Dialog・パネル・Share（名指しのサービスを含む。MP2-20）は `PresenterSelection.foreground` を渡す（MP1-11）。権限の要求は前面を求めない（MP1-12）ので、`requestPermission(options:presenter:)` に `.applicationModal`（前面を確かめない値）を渡す。設定の画面も前面を求めない。C から表示元と Share の基点を渡す口は設けない（MP1-18） | iOS P2-1 と同じ。前面の判定は `MacLibrary` の 1 か所（Swift の設計書 6.3.1） |
| MP2-2 | 同期と非同期の分け方 | **推奨: iOS P2-2 を写す**。main が要る操作はすべて完了のコールバックで返す。**同期は** `ntk_notification_install`、取り消し 2 つ、通知の受け手の登録 2 つと解除、Clipboard の受け手の解除、読み取りと `_free`、ビルダーだけ。Clipboard の受け手の登録は監視の開始を兼ね、main で失敗しうるので `_async`（MP2-8） | `MacClipboardManager` は `@MainActor`、Dialog とパネルは main の `runModal`、通知の操作は `async`。C は main を待たない（D-6） |
| MP2-3 | 名前の `_async` | **推奨: iOS P2-3 を写す**（完了で返す操作には例外なく `_async`） | 名前で同期か非同期かが分かる |
| MP2-4 | Dialog の種類と名前（第 1 部 8 章、DM-4） | **推奨: 3 つの表示と 1 つの取り消し**: `ntk_dialog_show_alert_async`、`ntk_dialog_show_open_panel_async`、`ntk_dialog_show_save_panel_async`、`ntk_dialog_cancel`。開くパネルの選択肢は D-5 に合わせて 1.x のブリッジが表せたもの（ファイルかフォルダーか、複数か）だけ。0 で埋めた要求は「ファイルを 1 つ」（1.x の `showFileDialog`、Swift の既定）。`resolvesAliases` などは Swift の既定のまま / B: 1.x のブリッジに合わせて開くパネルを 4 つの関数に分ける / C: Android・iOS の `_confirm_async` も足す | Swift の `DialogRequest`（SW-6）にそのまま写る。B は同じ部品を 4 つの名前で出す。C は alert のボタンの配列で足りる。D-5 は `showOpenDialog` の汎用の形を 2.0.0 の後にした |
| MP2-5 | ヘルプの形（SW-8） | **推奨: alert の要求ごとのイベントのコールバック `ntk_dialog_help_fn`**（引数。`NULL` ならヘルプのボタンを出さない）。alert の `runModal` の中で main で同期に呼ばれ、呼ばれている間 alert は待つ。中で `ntk_dialog_cancel(request_id)` を呼んでよく、その完了は後で届く。中で頼んだ Dialog は列で待つ。完了の後と取り消しの後は呼ばない。`user_data` は完了と同じ / B: イベントの受け手の登録（全 Dialog に共通） | Swift の `onHelp` は要求ごと。B は 1.x の「受け手が 1 つだけ」に戻る（企画 6 章） |
| MP2-6 | 受け渡しの形（iOS P2-5） | **推奨: 通知の内容はビルダー、それ以外は `struct_size` 付きの構造体**。配列の要素も `struct_size` を持ち、同じ配列の要素は同じ大きさでなければ `INVALID_PARAMETER`。**0 で埋めた構造体と `NULL` は Swift の既定と 1.x の既定に合わせる**（名前を反転させる。iOS E-9） | iOS と同じ形にし、2a の照合と受け口の `StructReader` を写せる |
| MP2-7 | Clipboard の内容と所有権の形 | **推奨: 項目の配列 × 表現の配列（型の文字列とバイト列）**。書き込みは `copy_async`（scope と選択肢）と `append_async`（所有権 `ntk_clipboard_ownership` = scope と期待する change count。`copy` の完了で受けた値）。`append` は選択肢を取らない（Swift の `append(_:ownership:)`）。**書き込みの選択肢の既定は端末の外へ出さない**（`not_local_only` が 0 なら local only。Swift の `ClipboardCopyOptions.default` と 1.x のブリッジと同じ） / B: iOS と同じ `kind` の形 | `ClipboardContent` は表現の辞書。所有権は、ほかのアプリが書いた後に足さない守り（`ownershipLost`）。受け口が今の change count を読んで所有権を作ると守りが働かない |
| MP2-8 | Clipboard の監視の口（SW-16） | **推奨: hub の登録だけを出し、登録を `_async` にする**: `ntk_clipboard_add_change_listener_async(scope, interval, event_fn, done_fn, user_data, release, out_listener)`。受付で間隔の範囲と scope の形を確かめ、main で `ClipboardChangeHub.add` が投げたら（scope を読めない、など）`done_fn` に失敗を返す。`done_fn` は受け付けた登録にちょうど 1 回、最初のイベントより前。`out_listener` は `ntk_clipboard_listener_remove` を呼ぶまで有効で、受け付けた登録には成否によらず解除を 1 回呼ぶ（6.1 の状態の表）。成功の `done_fn` では `release` せず、解除まで同じ `user_data` を保つ。`interval` が 0 なら既定の 0.5 秒 / B: iOS と同じく開始・停止と受け手の登録を分ける | 同期の登録は main の失敗を返せない（Claude v1 A-2）。iOS は開始を完了で返した（iOS P2-16）。hub は登録と開始が 1 つなので、登録を完了つきにすれば足りる。ハンドルを解除まで持つのは、失敗の後の後片付けの解除で解放済みの領域を読まないため（v2 の Codex B-2・Claude B-2） |
| MP2-9 | `detectValues` と `detectMetadata` の結果の形（iOS P2-8） | **推奨: `detect_values` は 1.x のブリッジと同じ JSON**（6.1 の表。`patterns` を含む。値の無い欄は `null`）。`detect_metadata` は種類のビットと内容の型の文字列。`detect_patterns` はビットの組 | 1.x と同じ形なら `unity-native-plugin` の解き方を変えない。形を ABI として固定し、1.x の結果との欄ごとの比較でゴールデンを作る |
| MP2-10 | 戻り値の無い Notification の操作（iOS P2-6） | **推奨: すべて完了を持つ `_async`**。**`MacNotificationManager` に完了を取る形を足す**（7 章の宣言。完了は system の同期の削除の呼び出しが戻った後に main で 1 回。約束するのは呼び出しの順で、OS の反映ではない） / B: 完了を持たない同期の関数 | 完了で順序を繋げる（iOS P2-6）。macOS での順序は TM-1 で 20 回測る |
| MP2-11 | userInfo の C での形 | **推奨: 入力はキーと値の組を足すビルダーの関数（同じキーは後の値で置き換える）、出力は JSON のオブジェクト（値はすべて文字列）**。予約のキーはビルダーの関数の戻り値で `INVALID_PARAMETER` / B: 入力も JSON | `MacLibrary` の userInfo は `[String: String]`（SW-20） |
| MP2-12 | `ntk_last_system_code` と完了の `system_code`（D-13） | **推奨: A（D-13 のとおり、どちらも常に 0）**。`FailureDetail` は C に出さない（Swift の設計書 10.2） / B: 完了の `system_code` に `FailureDetail.code` を出す（**D-13 の決め直しが要る**。domain が無いと code の意味が決まらず、32 ビットを超える値は切れ、iOS と同じ関数の意味が分かれる） | 決定の文書 D-13、第 1 部 4.1 |
| MP2-13 | 通知の表示の前の権限の確かめ（iOS P2-10） | **決定（TM-1 の G2-1 の後、2026-11-30。14 章の緩和策のとおり）: iOS P2-10 の形**。`ntk_notification_show_async`・`_update_async`・`_schedule_async`（OP-26〜OP-28）は、受け口が先に権限の状態を確かめ、`authorized`・`provisional` のどちらでもなければ（`notDetermined`・`denied`・知らない値）`add` を呼ばずに `PERMISSION_DENIED`（10）で完了する。確かめは入口の検査の後、main で `add` の前に行い、前の予約を消さない（更新は確かめてから置き換える）。確かめた後に状態が変わった場合は守らない（最善の努力。iOS P2-10・Android AP-16 と同じ限り）。権限の要求の拒否は今のまま `NONE` で `granted` = 0。**`MacLibrary` の Swift の口は変えない**（K-9。今成功している Swift の呼び出しを失敗に変えない。Swift の利用者には DocC で知らせる）。実装は TB-5・TB-6 / 測る前の推奨: TM-1 で測ってから決める | TM-1 の G2-1（`results/2026-11-30-macos-c-abi-stage2-working-notes.md` の「TM-1」）: 26.6.2 で、権限が未決でも拒否でも `add` は即時・5 秒後・同じ id の更新のどれも黙って成功し、予約は pending に入って発火し、配信済みの一覧にも載った（許可のときと区別がつかない）。設計の「黙って成功すると分かる」の条件に当たる。iOS（M2）と違い予約は消えないが、利用者に見えない通知を成功として返すことは同じ |
| MP2-14 | Share のサービスを名指しする口の名前 | **推奨: `ntk_share_with_service_async(service_name, request, ...)`**。要求は `ntk_share_service_request`（項目・受け手・件名）で、ピッカーの `ntk_share_request`（項目・除くサービス）と分ける / B: `ntk_share_via_service_async` | 使わない欄を持たない（Claude B-7）。名前は利用者が決める |
| MP2-15 | Share の結果の読み取り | **推奨: `ntk_share_result_completed` と `ntk_share_result_service_name`**。iOS の `_activity_type` は写さない | 同じ名前は同じ意味（AP-5） |
| MP2-16 | エラーの番号（11 章） | **推奨: 11 章の表**。(1) Clipboard の `writeRejected`・`appendRejected` は新しい `WRITE_REJECTED`（30）、`ownershipLost` は `OWNERSHIP_LOST`（31）。(2) `detectionDenied` は `READ_NOT_ALLOWED`（10）。(3) Share の `presentationFailed` は `ACTIVITY_FAILED`（21）、`alreadyInProgress`・`noPresenter`・`noAnchorView` は `SHOW_FAILED`（19）。(4) `invalidCategory` の読み直しで見えない場合は `STORAGE_FAILED`（13）で、検査の失敗（`INVALID_PARAMETER`）と分ける。**「1 つの case に 1 つの番号」（Swift の設計書 10.2）の例外**として 7 章で基準に書き、見分けは公開の読み取り（MP2-23）で行う。TM-1 の N20 の測りの後に確定。(5) `permissionRequestFailed` は `AUTHORIZATION_FAILED`（20） | 番号は一度出すと変えられない |
| MP2-17 | 起動のきっかけの通知の取得（SW-18、iOS P2-19） | **推奨: `ntk_notification_get_launch_response_async`**。install の前は**入口の戻り値**で `NOT_INITIALIZED`（MP2-22 の照会）。決まっていなければ完了で `NONE` と `NULL` | iOS と同じ |
| MP2-18 | 前面でないときの番号 | **推奨: 機能ごとの `NOT_FOREGROUND`**（Dialog 8、Share 6）。Dialog の `noPresenter` は `SHOW_FAILED`（10） | 第 1 部 5.13.1 |
| MP2-19 | Dialog の取り消しの届き方と `Common/` の写し（第 1 部 MP1-8 の例外、1b の D21） | **推奨: B**: macOS の `MacLibraryCApi/Common/Registry.swift` だけに、**印を付けた追加の block**として 2 つの明示の選び方（opt-in）を足す: (1) 受け付けを main に積まず呼び出し元で始める（`MacDialogManager.show(_:presenter:requestBox:completion:)` は main を要らず、箱をその場で結ぶ。**箱を結んでから要求の ID を公開する**）、(2) ライブラリの完了を待つ（`cancel` は `MacDialogManager.cancel(_:)` を呼ぶだけで、`Registry` の状態を変えない＝`cancelRequested` に進めず、削除も積まない）。この登録では完了と `release` は `complete` の `.active` の行だけを通り、取り消しの完了（`CANCELED`、run loop の block）もその行で届く。既定は今のまま（main で開始、`Registry` が削除を積む）で、既存の呼び出しは変わらない。2a の照合は、印の block を除いて iOS の `Registry.swift` と一致することを照らす / A: 同じ選び方を iOS の `Common/` にも足し、写しを全部同じに保つ（iOS は使わない） | **B を推奨する理由**: 決定の文書 D-1 は「iOS の出荷済みの土台に触らない」ことを写しの理由にし、OS ごとの理由つきの差を許している。A は 1.14.0 で出した `IosLibraryCApi` の `Registry`（全部の要求の寿命の心臓部）を変え、iOS の回帰（シミュレーターの全件・ASan・TSan、照合、配布物、版）を TB-0 に足すことになる。B は iOS に触らず、差は追加の block だけで照合できる。**状態を変えない理由**（v2 の Codex A-1）: iOS の `Registry.cancel` は完了のコールバックの最中でも `cancelRequested` に進め、そのとき `complete` の後の `tryRelease(expected: .active)`（コピー元 `Registry.swift` の 190 行）は失敗し、`release` は取り消しが積んだ削除（282 行の `enqueueRemoval`、212 行の `runRemoval`）が行う。削除を積まないなら状態も変えないことで、`release` は `complete` の 1 つの道に残り、完了中・完了と並ぶ・結ぶ前の取り消しのどれでも 1 回になる（`startIfActive`（155 行）はこの登録では使わない） |
| MP2-20 | 名指しの Share の道（Codex A-6） | **推奨: `MacShareManager` に `shareViaService(content:serviceName:presenter:completion:)` と `async` 版を足す**（7 章）。表示元を解き（`.foreground` で前面）、ピッカーと同じ受付の規則（受け付けて完了していない Share があれば `alreadyInProgress`）で列に入り、サービスを始めた時点で枠を返す。OP-43 はこの口を呼ぶ。**今の名指しの 2 つの口（`shareViaService(content:serviceName:) async throws` と 1.x の完了の形 `share(content:serviceName:completion:)`）は deprecated にし**（後者は TB-0 で親が決めた）、DocC に「列に入らず前面も見ない」違いを書く（v2 の Claude C-5） / B: 名指しの Share は前面を求めず列にも入らない、と例外として書く | 今の `shareViaService(content:serviceName:)` は表示元が無く列に入らないので、第 2 部の前面・受付の契約が通らない。前面の判定を C に写すのは避ける |
| MP2-21 | 通知の trigger の落ちる入力（Codex v1 A-8、iOS P2-26） | **推奨: iOS P2-26 を写す**: `MacLibrary` に公開の `NotificationTrigger.isValid` を足し、**偽になるのはプロセスが落ちる入力だけ**（NaN、繰り返しで 60 秒未満。macOS でも落ちることを TM-1 で確かめる）。`.calendar` はいつも真。Swift の口は、repository が system の trigger を作る前の共通の検査でこの `isValid` を確かめる（show・update・schedule と deprecated の use case のどの道も通る。TB-0 の Codex v1 C-1）。schedule の use case の今の検査（`immediate`、1 秒未満）はそのまま。**今成功している Swift の呼び出しは失敗に変えない**（K-9）。落ちないが C の入力の形として誤りのもの（無限大、項目なしの calendar、範囲外の値、知らないビット、`schedule` の `IMMEDIATE`）は **C の入口だけ**で `INVALID_PARAMETER`（6.3 の表。Swift と C で結果が違う行がある）。**trigger の種類の値は iOS と同じ**（`TIME_INTERVAL` 0・`CALENDAR` 1。iOS の `LOCATION` の 2 は使わず、macOS だけの `IMMEDIATE` は 3。2026-12-01、17.5）。0 で埋めた trigger は「秒数 0 の時間の間隔」なので入口で `INVALID_PARAMETER`、`NULL` の trigger は show・update で `IMMEDIATE`、schedule で `INVALID_PARAMETER` | system が例外で止まりうる入力は Swift と C の両方で止め、それ以外は Swift の利用者の今の振る舞いを変えない（v2 の Claude A-1。iOS の `isValid` も calendar を拒まない） |
| MP2-22 | install の照会（Codex A-5） | **推奨: `MacNotificationManager.isDelegateInstalled`（`nonisolated static`、このプロセスで一度でも入ったか）を足す**。値は installer と共有する static の `Atomic`（単調）から読み、`MacNotificationManager.shared` の初期化を main 以外で起こさない（SW-25。v2 の Claude C-4）。C の通知の受け手の登録（OP-39・OP-40）と OP-38 は入口でこれを読み、まだなら `NOT_INITIALIZED` を戻り値で返す。Swift の口で入れた場合も C の install と同じ状態を読む | iOS の `IosNotificationManager.isDelegateInstalled` と同じ。受け口だけの印では Swift で入れたホストを拒む |
| MP2-23 | `notReadBack` の見分け（Claude B-3） | **推奨: `NotificationDomainError` に公開の読み取り `isCategoryNotReadBack` を足す**（TM-1 の N20 の測りの後）。受け口は理由の文字列を比べない | 文字列の一致は `MacLibrary` の文言の変更で黙って崩れる |
| MP2-24 | 受け手の登録の形（Claude B-2、Codex B-8） | **推奨: iOS と同じ不透明なポインター**（`ntk_clipboard_listener*`・`ntk_notification_listener*` と `void ntk_*_listener_remove(...)`）。エラーの型も iOS と同じ `int32_t`。**解除は iOS と同じ契約: `NULL` だけ何もしない。解除の後の同じポインターの再利用と、種類の違う解除は契約の外**（コピー元 `Registry.removeListener` は渡されたアドレスを読むので、安全に何もしないことは約束できない。v2 の Codex A-2） / B: `uint64_t` の番号 | 同じ名前の関数を OS で同じ型にし、`unity-native-plugin` の解除の宣言を分けない。`Common/Registry` の listener の扱いをそのまま使える |

### 0.1 あとで直す一覧（この下書きの外）

| もの | 直すこと |
|---|---|
| `designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`、`designs/2026-11-30-macos-c-abi-swift-api-design.md` | 作成日は 2026-11-29 で、ファイル名の 11-30 は誤り。名前を 11-29 に直し、参照する文書を合わせる。`results/2026-11-30-*` の作業の記録も同じ誤りかを確かめる |
| 第 1 部 8 章「第 2 部に送るもの」 | この設計書で受けた行を「第 2 部の MP2-n」に書き換える |
| `scripts/common/c_abi_error_numbers.json` | MP2-16 の (1) の 2 つの名前を Clipboard の表に足す（決まったら。TA-1） |

## 1. 設計目的

企画 6 章の振る舞いの集合（今のブリッジの 44 関数の操作、操作の完了、自発のイベント、登録と解除、iOS と同じ追加）を、C の関数・型・コールバック・寿命・スレッド・エラーの番号に落とす。1b で決まった Swift の API（表示の列、取り消し、Share の A'、通知の転送と起動のきっかけ、bundle の判定、Clipboard の取り消しと hub）と、第 1 部の契約（スレッド・寿命・前面・Dialog の状態機械）に合わせる。2a の照合と 2b の実装は、この設計書の 8.2・10 章・11 章・付録 A を入力にする。

## 2. スコープ

### 2.1 In scope

- 8.1 の 43 の操作と、結果の読み取り・ビルダー・共通の関数（8.2 の 104 の関数）
- 付録 A の 5 つの公開ヘッダー（2a の照合が読む完全な C の形。`Common.h` は iOS と同じ宣言）
- `MacLibraryCApi` の作り（5.6）、2a の照合スクリプトの照らす項目（12.3）、2b のテストの段取り（12 章）
- `MacLibrary` と `IosLibraryCApi/Common` に足す口（7 章）

### 2.2 Out of scope

- `MacLibrary` にあるがブリッジが公開していないもの（`makePasteButton`、`canPerform`、Share の基点、`accessoryView`、通知の添付、開くパネルの汎用の選択肢）。D-5 のとおり 2.0.0 の C ABI には入れない
- C の関数の実装（2b）、`unity-native-plugin` の作り直し（2c）、マニュアル（段階 4）

## 3. 前提

### 3.1 企画書と第 1 部から

| 前提 | 出どころ |
|---|---|
| スレッド: どのスレッドからでも呼べ、main を待たない。完了・イベント・受け付けた `release` は main で届く。`ntk_notification_install` だけは main から | 第 1 部 1.3、MP1-8 |
| 例外: Dialog の取り消しの完了は main の run loop の block（common modes）で届き、main キューの完了との順を約束しない | 第 1 部 MP1-8・MP1-14・5.7 |
| 寿命: `release` は受け付けた要求で完了の後に 1 回、受け付けなかった要求で戻る前に呼び出し元のスレッドで 1 回 | 第 1 部 5.7 |
| 前面: Dialog・パネル・Share は前面を求め、権限の要求と設定の画面は求めない | MP1-11、MP1-12 |
| bundle の無いプロセス: 通知センターに届きうる通知の関数（6.3 の表）が `NOT_SUPPORTED`（3）を戻り値で返す。判定は bundle id と `.app` | MP1-7、Swift の設計書 8.5.4 |
| Share: 結果は要求の段階で受け、解放を合図にしない。結果を報告しないサービスは契約の外。同時の 2 つ目は受付の時点で `SHOW_FAILED` | MP1-19、MP1-15 |
| `ntk_last_system_code` と完了の `system_code` は常に 0 | D-13（MP2-12） |
| 公開シンボル: `_ntk_*` だけ（`EXPORTED_SYMBOLS_FILE`） | 第 1 部 5.4 |
| 入口: `@c @implementation` | D-10、企画 3.2 |
| 組む Xcode: capi と C ABI のテストは 26.6 だけ（`@c` が Swift 6.3 を要る。決定の文書 8.3）。26.3 は配布物を使う C / Objective-C の smoke と、`MacLibrary` の interface の読み込み | 決定の文書 8.3、D-16 |

### 3.2 不足前提

| ID | 不足している前提 | 扱い |
|---|---|---|
| G2-1 | 権限が未決・拒否のときの `UNUserNotificationCenter.add` の結果（macOS） | MP2-13。TM-1 で測った（2026-11-30）: どちらも黙って成功し、予約は発火して配信済みに載る。MP2-13 を iOS P2-10 の形に決め直した |
| G2-2 | 枠を返した後の Dialog とサービスの UI（Swift の設計書 20.4） | 1b の記録 11.1。TM-1 の結果を待つ。C の契約（完了は 1 回）は変わらない |
| G2-3 | category の読み直しで OS が値を整えるか | 1b の記録 11.2。TM-1。MP2-16 の (4)、MP2-23 |
| G2-4 | 戻り値の無い削除の直後の予約の順（macOS） | MP2-10。TM-1 で 20 回 |
| G2-5 | 配布物の include の形（`<MacLibraryCApi/NativeToolkitC/Common.h>`）は 1a-1 で確かめた。ばらのヘッダー（`include/NativeToolkitC/`）を使う `<NativeToolkitC/Common.h>` の形は最後の dist の smoke で確かめ直す | 第 1 部 G-5 |

## 4. 実装方針の適用

### 4.1 common.md

| 規則 | この設計での適用 |
|---|---|
| 機能の公開の入口 | 受け口は Manager だけを呼ぶ（MP2-1） |
| 同期システム API を不必要に `async` で包まない | MP2-10 の完了つきの削除も、system の同期の削除をそのまま呼んでから完了する（`Task` に積まない） |
| 検査の書き方（守る対象を壊すと落ちる） | 12.6 |
| ログ | 受け口は `os.Logger`、subsystem は capi の bundle id（MP1-20）。秘密の値は出さない（`mac.md`） |

### 4.2 mac.md

| 規則 | この設計での適用 |
|---|---|
| Swift 6、strict concurrency complete | 受け口の新しいコードは最初から Swift 6（第 1 部 5.4） |
| ログの privacy | 受け口のログも `LibraryLogAuditTests` と同じ規則の監査に載せる（12.1） |
| テストの区分（D-23） | C ABI のテストは VM で流す。この Mac では純粋な検査だけを U-29 の監査に載せられるかを読む（MP1-22） |

## 5. 実装アーキテクチャ

### 5.1 受け口

iOS 第 2 部 5.1 を写す（MP1-1）。機能ごとに `<機能>Entry.swift`（`@c @implementation` の関数。引数の検査、構造体の読み取り、Manager の呼び出し）と `<機能>Receiver.swift`（完了とイベントを C のコールバックに渡す）。`MacLibraryCApi/Common/` は `IosLibraryCApi/Common/` の写し（`StructReader`、`CApiString`、`CApiBytes`、`Handle`、`Registry`、`MainQueue`、`EntryError`、`VersionCheck`、`CApiLog`、`CommonEntry`）。macOS で要る選び方（MP2-19）は、macOS の `Registry.swift` に印を付けた追加の block として持つ（iOS には触らない。D-1）。

### 5.2 操作の流れ

1. 入口で引数を検査する（`NULL`、UTF-8、`struct_size`、範囲、6.x の表）。失敗は戻り値で返し、`release` を戻る前に呼ぶ（AP-19）
2. 通知の関数は、bundle の確かめ（`NotificationProcess` と同じ判定）を入口で行い、無ければ `NOT_SUPPORTED`（MP1-7。6.3 の表の関数だけ）
3. 受け付けたら `Registry` に登録し（取り消せる操作は `out_request_id` に書く）、main に積む（`DispatchQueue.main.async`。MP1-8）。**Dialog だけは、`MacDialogManager.show` を呼び出し元のスレッドで呼び、箱を結んでから `out_request_id` に書く**（MP2-19）
4. main で Manager を呼ぶ。完了は Manager の完了から `Receiver` が C のコールバックを呼び、そのあと `release` を 1 回（`Registry` の `callbackDepth` と唯一の `tryRelease`）

### 5.3 取り消し

| 操作 | 取り消し | 届き方 |
|---|---|---|
| Dialog（OP-17〜OP-19） | `ntk_dialog_cancel(request_id)` → `MacDialogManager.cancel(_:)` だけ（どのスレッドからでも。SW-4）。`Registry` は状態を変えず、削除も積まず、ライブラリの完了を待つ（MP2-19） | 完了は `CANCELED`（6）で 1 回、main の run loop の block で。始まる前（main キューの開始の block がホストのモーダルで止まっていても）、列の中、表示中のどれでも届く。UI は `MacLibrary` が閉じる |
| Clipboard の検出（OP-09〜OP-11） | `ntk_clipboard_cancel_detection(request_id)` → `MacClipboardManager.cancelLoad(_:)`（`nonisolated`。SW-15） | `CANCELED`（27）で 1 回（main キュー）。受付の直後の取り消しでは検出を始めない |
| ほかの操作 | 無い | - |

知らない ID と完了の後の ID は `NONE` で何もしない（iOS と同じ）。

### 5.4 イベント

| イベント | 登録 | 解除 | `MacLibrary` の口 |
|---|---|---|---|
| Clipboard の変化 | `ntk_clipboard_add_change_listener_async`（完了で開始の成否。MP2-8） | `ntk_clipboard_listener_remove` | `ClipboardChangeHub.add`・`remove`（SW-16）。C の受け手 1 つに hub の登録 1 つ |
| 通知の応答 | `ntk_notification_add_interaction_listener`（install の前は `NOT_INITIALIZED`。MP2-22） | `ntk_notification_listener_remove` | `NotificationEventHub`（SW-19） |
| 通知の設定の要求 | `ntk_notification_add_settings_request_listener`（同上） | 同上 | 同上 |
| Dialog のヘルプ | 要求の引数（MP2-5） | 完了で終わる | `DialogRequest.alert` の `onHelp` |

**通知の 1 つの hub を 2 種類の C の受け手に分ける**（Codex B-1）: Swift の `NotificationEventHub` は応答と設定の要求を混ぜて最大 32 件保ち、最初の受け手に全部を渡す。受け口は、最初の C の受け手（種類を問わない）の登録で hub に**一度だけ**登録し（以後外さない）、種類ごとの帳簿に分ける。その種類の C の受け手がまだ無いイベントは、受け口の種類ごとの保ち（各 32 件、古いものから捨てる）に入れ、その種類の最初の C の受け手に渡す。受け手のハンドルは受け手ごとに別に持つ。C の登録の順（設定の要求の受け手が先）や、全部を外して登録し直した場合にも、応答を失わない。実装（TB-6）: 2 つの帳簿の最初の挿入のどちらからも同じ「一度だけ登録」を呼び、先に来た方が登録する。hub が登録を拒んだら（install の前。入口で先に `NOT_INITIALIZED` を返すので起きない）ログだけ残し、登録し直さない。

### 5.5 どのスレッドで動くか

| 層 | スレッド |
|---|---|
| 入口の検査、要求の ID、帳簿 | 呼び出し元 |
| Manager の呼び出し | main（`DispatchQueue.main.async`）。Dialog の `show` だけ呼び出し元（MP2-19） |
| 完了・イベント・`release` | main。Dialog の取り消しの完了だけ main の run loop の block |
| `ntk_notification_install` | main だけ（main 以外は戻り値で `WRONG_THREAD`（16）） |

### 5.6 `MacLibraryCApi` の作り

| 項目 | 値 | 出どころ |
|---|---|---|
| 種類 | 動的な framework（`MACH_O_TYPE = mh_dylib`）、版付きの構成（`Versions/A`） | D-11 |
| 公開シンボル | `EXPORTED_SYMBOLS_FILE = MacLibraryCApi.exp`。中身は `_ntk_*` の 1 行（iOS の `.exp` と同じ） | 第 1 部 5.4 |
| ヘッダー | `Versions/A/Headers/NativeToolkitC/*.h`。最上位の `Headers` のリンクをビルドの段で作る。include は `#include <MacLibraryCApi/NativeToolkitC/Common.h>`（1a-1 で確かめた） | MP1-3 |
| Swift のモジュール | 配らない（`SWIFT_INSTALL_MODULE=NO`、`SWIFT_INSTALL_OBJC_HEADER=NO`、`BUILD_LIBRARY_FOR_DISTRIBUTION=NO`） | MP1-21 |
| rpath | `@executable_path/../Frameworks @loader_path/../Frameworks @loader_path/../../..` | MP1-4 |
| 依存 | `@rpath/MacLibrary.framework/Versions/A/MacLibrary`、OS の framework、`/usr/lib/swift/*` だけ | 企画 7.3 |
| `Common/` の写し | `IosLibraryCApi/Common/` と同じ内容（名前の置き換えを除く）。`Registry.swift` だけは MP2-19 の印を付けた追加の block を持ち、照合はその block を除いて一致を照らす（理由つきの許しの表の 1 行） | D-1、第 1 部 5.5 |
| `Common/` と新しい型の繋ぎ（Codex B-8） | エラーは iOS と同じ `int32_t`、受け手は iOS と同じ不透明なポインター（MP2-24）なので、`EntryError`・`Registry.accept` の戻り値と `Registry.removeListener` の型はそのまま使える。解除は `NULL` だけ何もしない。解除の後の再利用と種類の違う解除は契約の外（iOS と同じ）。Clipboard の非同期の登録（MP2-8）は、受け口がハンドルの object を解除まで持ち、`EventLedger` への挿入と `done_fn` の完了を 6.1 の状態の表のとおりに繋ぐ（`EventLedger.add` は同期の登録の形なので、`done_fn` を持つ登録は受け口の Clipboard の `Receiver` に置く） | iOS 第 2 部 5.1 |
| bundle id | `com.jonghyunkim.nativetoolkit.MacLibraryCApi` | D-12 |
| 版 | `CFBundleShortVersionString` 2.0.0、`NTK_VERSION` 0x020000。`MacLibrary` と同じ版 | MP1-21 |
| 組む Xcode | 26.6（3.1） | 決定の文書 8.3 |

## 6. サブ機能別詳細設計

### 6.1 Clipboard（`Clipboard.h`）

| 型 | 中身 |
|---|---|
| `ntk_clipboard_scope` | `kind`（`GENERAL` 0・`NAMED` 1・`UNIQUE` 2）、`name`（`GENERAL` では `NULL` でなければ `INVALID_PARAMETER`）。`NULL` の scope と 0 で埋めた scope は一般の貼り付け板 |
| `ntk_clipboard_representation` | `type`（UTI。`ClipboardTypeIdentifierValidator` の規則）、`data`、`size`（0 は空のデータ。`data` は `size` が 0 なら `NULL` でよい） |
| `ntk_clipboard_item` | `representations`、`representation_count`（0 は入口で `EMPTY_ITEMS`。同じ項目の中の同じ `type` は `INVALID_PARAMETER`） |
| `ntk_clipboard_write_content` | `items`、`item_count`（0 は入口で `EMPTY_CONTENT`）。名前は iOS の書き込みの内容の構造体と同じ（中身は OS ごと。Android の `ntk_clipboard_content` は読んだ内容の不透明なハンドルで意味が違うので、その名前は使わない。17.5） |
| `ntk_clipboard_write_options` | `not_local_only`（0 なら端末の外へ出さない。`NULL` と 0 で埋めたものは Swift の `ClipboardCopyOptions.default`） |
| `ntk_clipboard_ownership` | `scope`（`copy` に渡したもの）、`change_count`（`copy`・`append` の完了で受けた値） |
| `ntk_clipboard_create_request` | `kind`（`NAMED`・`UNIQUE`）、`name`（`NAMED` だけ。`UNIQUE` で `NULL` でなければ `INVALID_PARAMETER`） |
| `ntk_clipboard_patterns` | ビットの組。11 の名前とビットは iOS と同じ（`PROBABLE_WEB_URL` 1<<0・`PROBABLE_WEB_SEARCH` 1<<1・`NUMBER` 1<<2・`LINK` 1<<3・`EMAIL_ADDRESS` 1<<4・`PHONE_NUMBER` 1<<5・`POSTAL_ADDRESS` 1<<6・`CALENDAR_EVENT` 1<<7・`FLIGHT_NUMBER` 1<<8・`MONEY_AMOUNT` 1<<9・`SHIPMENT_TRACKING_NUMBER` 1<<10。`ClipboardDetectionPattern` の宣言の順とは違う。17.5）。0 は入口で `EMPTY_PATTERNS`。知らないビットは `INVALID_PARAMETER` |
| `ntk_clipboard_access_behavior` | `DEFAULT` 0・`ASK` 1・`ALWAYS_ALLOW` 2・`ALWAYS_DENY` 3・`UNAVAILABLE` 4 |

| 操作 | `NULL`・空・未指定の扱い | 完了の値 |
|---|---|---|
| OP-01 `copy_async` | `options` と `scope` は `NULL` 可 | 成功で change count、失敗で -1 |
| OP-02 `append_async` | `ownership` は必須。`ownership->scope` は `NULL` 可（一般） | 成功で新しい change count。ほかのアプリが書いた後なら `OWNERSHIP_LOST` |
| OP-03 `read_async` | `scope` は `NULL` 可 | 成功でハンドル（項目 0 でもハンドル）。失敗で `NULL`。一般の貼り付け板の拒否は空と見分けられない（第 1 部 5.15） |
| OP-04 `read_data_async` | `type` は必須 | その型が無ければ `NONE` で `NULL`（1.x と同じ）。空のデータはサイズ 0 の `ntk_bytes` |
| OP-05 `get_snapshot_async` | `matching_types` が `NULL` で `matching_type_count` 0 なら絞らない。`NULL` でない空の配列（数 0）は `INVALID_PARAMETER`（`emptyTypeFilter`） | 成功でハンドル |
| OP-06 `clear_async` | `scope` は `NULL` 可 | 成功で change count |
| OP-07 `create_pasteboard_async` | `request` は必須 | 成功で `kind` と `name`（`ntk_string`、受け手が `_free`） |
| OP-08 `remove_pasteboard_async` | `scope` は必須（一般は `CANNOT_REMOVE_GENERAL`） | - |
| OP-12 `get_access_behavior_async` | `scope` は `NULL` 可 | 15.4 より前は `UNAVAILABLE` |
| OP-15 `add_change_listener_async` | `interval` 0 は既定（0.5 秒）。負・NaN・60 を超える値は入口で `INVALID_PARAMETER` | 完了で開始の成否（MP2-8。下の状態の表） |

Clipboard の受け手の登録（OP-15）の状態（MP2-8。v2 の Codex B-2・Claude B-2）:

| 場面 | 戻り値と `out_listener` | `done_fn` | イベント | `release` | ハンドルの object |
|---|---|---|---|---|---|
| 入口で拒否 | エラー、`out_listener` は `NULL` | 呼ばない | 来ない | 戻る前に呼び出し元のスレッドで 1 回 | 作らない |
| 開始の失敗（main で `add` が投げた） | `NONE`、ハンドル | 失敗の番号で 1 回 | 来ない | `done_fn` が戻った後に 1 回 | 解除まで受け口が持つ。失敗の後の解除は何も呼ばず object を手放すだけ |
| 開始の成功 | `NONE`、ハンドル | `NONE` で 1 回（最初のイベントより前） | 解除まで | 解除の後、最後のコールバックが戻った後に 1 回（成功の `done_fn` では呼ばない） | 解除まで受け口が持つ |
| 開始の前の解除（main で `add` が走る前） | `NONE`、ハンドル | `CANCELED`（27）で 1 回。hub に登録しない | 来ない | `done_fn` が戻った後に 1 回 | 解除で手放す |
| `done_fn` の中の解除 | - | 呼ばれている 1 回だけ | 来ない | `done_fn` が戻った後に 1 回 | 解除で手放す |

受け付けた登録（`out_listener` が `NULL` でない）には、成否によらず `ntk_clipboard_listener_remove` を 1 回呼ぶ（呼ばないと object が残る）。解除の後の同じポインターは使わない（MP2-24）。

`detect_values` の JSON（ABI。1.x のブリッジと同じ。足すのはよいが変えない）:

| 鍵 | 型 | 値が無いとき |
|---|---|---|
| `patterns` | 見つかった型の名前の配列（`ClipboardDetectionPattern` の `rawValue`、並べ替え済み） | `[]` |
| `probableWebURL`・`probableWebSearch` | 文字列 | `null` |
| `number` | 数（JSON の数。有限でない値は `null`） | `null` |
| `links` | `{matchedString, url}` の配列 | `[]` |
| `phoneNumbers`・`emailAddresses` | `{matchedString, phoneNumber か emailAddress, label}`（`label` は `null` 可）の配列 | `[]` |
| `postalAddresses` | `{matchedString, street, city, state, postalCode, country}`（`matchedString` のほかは `null` 可） | `[]` |
| `calendarEvents` | `{matchedString, isAllDay, startDate, startTimeZoneIdentifier, endDate, endTimeZoneIdentifier}`。日時は ISO 8601 の UTC、秒まで（小数秒なし）。`null` 可 | `[]` |
| `shipmentTrackingNumbers` | `{matchedString, carrier, trackingNumber}` | `[]` |
| `flightNumbers` | `{matchedString, airline, flightNumber}` | `[]` |
| `moneyAmounts` | `{matchedString, currencyCode, amount}`（`amount` は数） | `[]` |

鍵は並べ替えて出す。ゴールデンは 1.x のブリッジの結果と欄ごとに比べて作る（実装が選んだ JSON をそのまま正解にしない）。

貼り付け板のプライバシーは第 1 部 5.15 の表のとおり。`detect_values` は内容を読み（確認が出うる）、拒否は `READ_NOT_ALLOWED`。`detect_patterns` と `detect_metadata` は内容を読まない。通常の `read` の拒否は空と見分けられない。

ハンドルの読み取りは、`NULL`・種類の違うハンドル・範囲外の添字で、件数は 0、change count と添字は -1、文字列とデータは `NULL`（`out_size` は 0）、`ntk_clipboard_change_scope_kind` は -1（0 が `GENERAL` のため。iOS の「0 が値になる読み取りの `NULL` は -1」（iOS P2-29）。6.2 の `_answer_kind` と同じ。TB-4 の後に `UINT32_MAX` にし、型を `int32_t` にした 2026-12-01 に -1 に直した。17.5）。

### 6.2 Dialog（`Dialog.h`）

| 型 | 中身 |
|---|---|
| `ntk_dialog_alert_button` | `title`（必須）、`key_equivalent`（`NULL` は無し）、`is_default`。iOS・Android の `ntk_dialog_button` はボタンの種類の列挙で意味が違うので、その名前は使わない（17.5） |
| `ntk_dialog_icon` | `kind`（`SYSTEM_SYMBOL` 1・`FILE_PATH` 2・`NAMED_IMAGE` 3・`APP_ICON` 4・`SYSTEM_IMAGE` 5）、`value`、`rendering_mode`（0 は既定・`MONOCHROME`・`HIERARCHICAL`・`PALETTE`・`MULTICOLOR`）、`colors`・`color_count`（`#RRGGBB` などの文字列。1.x の JSON と同じ書き方）、`point_size`（0 は既定）、`weight`（0 は既定・`ULTRALIGHT`〜`BLACK`）、`scale`（0 は既定・`SMALL`・`MEDIUM`・`LARGE`）。1.x のブリッジの `icon` の全項目（Codex A-3）。`icon` を渡して `kind` が 0（0 で埋めた構造体）なら `INVALID_PARAMETER`（v2 の Claude C-3） |
| `ntk_dialog_alert_request` | `title`（`NULL` は空として渡す。空の題は `MacLibrary` が完了で `INVALID_PARAMETER`）、`message`、`style`（`INFORMATIONAL` 0・`WARNING` 1・`CRITICAL` 2）、`buttons`・`button_count`（0 は入口で `INVALID_PARAMETER`。1.x は `noButtons`）、`icon`（`NULL` はアイコンなし）、`show_suppression`（0 は抑止の欄なし）、`suppression_title`（欄があるとき `NULL` はシステムの既定の題。欄が無い（`show_suppression` が 0）のに `NULL` でなければ入口で `INVALID_PARAMETER`: 題を黙って捨てない） |
| `ntk_dialog_open_panel_request` | `title`、`message`、`choose`（`FILES` 0・`DIRECTORIES` 1）、`allows_multiple`、`allowed_types`・`allowed_type_count`（拡張子。`NULL` と 0 は絞らない）、`directory`（`NULL` は既定。空の文字列は入口で `INVALID_PARAMETER`）。0 で埋めた要求は「ファイルを 1 つ」（MP2-4） |
| `ntk_dialog_save_panel_request` | `title`、`message`、`name_field`、`allowed_types`・`allowed_type_count`、`directory`（開くパネルと同じ: `NULL` は既定、空は入口で `INVALID_PARAMETER`）。`title` の `NULL` はどちらのパネルも alert と同じ |
| `ntk_dialog_result` | `_answer_kind`（`BUTTON` 0・`OPEN_PANEL` 2・`SAVE_PANEL` 3。1 は Android の同じ列挙の `DISMISSED` なので使わない。`NULL` と種類の違うハンドルは -1: 0 が `BUTTON` なので、iOS の `ntk_dialog_result_button(NULL)` の -1（iOS P2-29）と同じ。17.5）、`_button_index`（押したボタンの、要求の `buttons` の中の番号。0 始まり。種類が違えば・`NULL` は -1。iOS・Android の `ntk_dialog_result_button` はボタンの種類を返すので、その名前は使わない。17.5）、`_button_title`、`_suppression_checked`（ボタンの結果でなければ・`NULL` は 0）、`_path_count`・`_path_at`（`_path_count` は開くパネルの結果でなければ・`NULL` は 0）、`_directory`、`_save_path`（選ばずに閉じたら `NULL`） |

- パネルの「選ばずに閉じた」は失敗でなく `NONE` で、開くパネルは `_path_count` = 0、保存のパネルは `_save_path` = `NULL`（Swift の `DialogAnswer`。1.x の `fileCount = -1` は写さない）
- 戻り値と箱の状態の表は Swift の設計書 8.1.5。ホストの `abortModal`・`stopModal` は `CANCELED_BY_SYSTEM`（7）
- パスは sandbox のホストでもプロセスの間は読み書きできる（MP1-16）
- 結果の読み取りは、`NULL`・種類の違うハンドル・範囲外の添字で `NULL`・0・-1 を返す（`_answer_kind` と `_button_index` は -1、`_suppression_checked` と `_path_count` は 0）
- 受け口の作り（TB-4）: C の `help` の関数ポインターを main へ運ぶ小さな型だけを `@unchecked Sendable` にする（`Registration` の callback と同じ P1-17 (1) の理由: C の値で、main で呼ぶだけ）

### 6.3 Notification（`Notification.h`）

| 型 | 中身 |
|---|---|
| ビルダー `ntk_notification_content` | `_create(id, title, out)`（`id`・`title` は空で `INVALID_PARAMETER`）、`_set_body`・`_set_subtitle`・`_set_category`（`NULL` で外す。category の `""` も外す（iOS と同じ。17.6）。65 文字以上は `INVALID_PARAMETER`: `registerCategory` と同じ 64 文字まで。macOS の制限として 16 章の表に）、`_add_user_info(key, value)`（同じキーは置き換え。空のキーと予約のキーは `INVALID_PARAMETER`。空のキーはヘッダーの説明に無かった（2026-12-02、unity-native-plugin の報告）。段階 3 でヘッダーに書き足す）、`_set_badge`（0 以上。-1 は「設定しない」（呼ばないのと同じでバッジを変えない。iOS と同じ。17.6）。-2 以下は `INVALID_PARAMETER`）、`_free` |
| `ntk_notification_trigger` | `kind`（`TIME_INTERVAL` 0・`CALENDAR` 1・`IMMEDIATE` 3。値は iOS と同じで、2 は iOS の `LOCATION` なので使わない。MP2-21、17.5）、`repeats`、`seconds`、`calendar_fields` と年・月・日・時・分・秒・曜日。`NULL` は `IMMEDIATE`。0 で埋めたものは秒数 0 の `TIME_INTERVAL` なので、下の表の「0・負」の行で入口の `INVALID_PARAMETER` |
| `ntk_notification_action` | `id`（`NULL`・空は `INVALID_PARAMETER`）、`title`（必須）、`is_foreground`、`is_text_input`、`text_input_placeholder`（文字入力でない（`is_text_input` が 0）のに `NULL` でなければ `INVALID_PARAMETER`: 黙って捨てない） |
| `ntk_notification_category` | `id`（1〜64 文字）、`actions`・`action_count`（0 可） |
| 権限の要求の選択肢 | ビット（`ALERT`・`SOUND`・`BADGE`・`PROVISIONAL`・`PROVIDES_APP_SETTINGS`）。0 は既定（alert・sound・badge）。知らないビットは `INVALID_PARAMETER` |
| 一覧のハンドル | `_count`、`_identifier_at`、`_title_at`、`_body_at`、`_date_millis_at`（配信済みだけ。予約・範囲外・`NULL`・`int64_t` に入らない日時は 0、1970 年より前は負。iOS と同じ。17.6） |
| 応答のハンドル | `_notification_id`、`_action_id`（本文は `com.apple.UNNotificationDefaultActionIdentifier`）、`_user_text`（テキスト入力だけ）、`_user_info_json`（印を除いた userInfo の JSON。iOS と同じ意味。macOS のライブラリは文字列の値だけを書くので、値はすべて文字列）、`_is_launch`（`int32_t`。`NULL` は 0） |

trigger の検査（MP2-21。iOS P2-26 の写し。v2 の Claude A-1・Codex B-3）:

| 入力 | Swift（`isValid` と schedule の検査） | C の入口（戻り値で `INVALID_PARAMETER`、完了は呼ばない） |
|---|---|---|
| `TIME_INTERVAL` の `seconds` が NaN | 断る（`isValid` が偽。落ちる） | 断る |
| `TIME_INTERVAL` の繰り返しで 60 秒未満（59.9 を含む） | 断る（`isValid` が偽。system が例外で止まる） | 断る |
| `TIME_INTERVAL` の `seconds` が 0・負、繰り返しなしで 1 秒未満（0 で埋めた trigger を含む。show・update・schedule のどれでも） | 断る（今の検査と同じ） | 断る |
| `TIME_INTERVAL` の `seconds` が無限大 | 通す（落ちない。今と同じ） | 断る（C だけ） |
| `CALENDAR` の `calendar_fields` が 0 | 通す（今と同じ） | 断る（C だけ） |
| `CALENDAR` の知らないビット、範囲外の値（月 1〜12、日 1〜31、時 0〜23、分・秒 0〜59、曜日 1〜7。年は範囲を付けない） | 通す（今と同じ） | 断る（C だけ） |
| `schedule` の `IMMEDIATE`（`NULL` の trigger を含む。show・update の `NULL` は `IMMEDIATE` として通す） | 断る（今の検査と同じ。完了で `invalidTrigger`） | 断る（C だけ入口で。AP-19） |

「落ちる」の 2 行は iOS の測り（iOS P2-26）による。macOS でも落ちることを TM-1 で確かめ、落ちないと分かった行は C の入口だけに移す。

bundle の確かめ（MP1-7。Codex B-7）: 通知センターに届きうる関数（OP-21〜OP-40 と `ntk_notification_content_create`）は、bundle が無ければ戻り値で `NOT_SUPPORTED`。OP-41 の `ntk_notification_listener_remove` は戻り値の無い `void` なので外す（`NULL` は何もしない。bundle の無いプロセスでは受け手を作れないので、渡せるのは `NULL` だけ。2026-12-01）。結果の読み取りと `_free`、ビルダーの `_create` のほかの setter（ハンドルが無ければ作れない）は通知センターに触れないので、bundle によらず契約どおり動く。

- **install**: `installDelegate()` を呼ぶ（冪等、`NSApp` が無い時期も受け付ける。MP1-5）。転送と起動のきっかけの判定は `MacLibrary`（SW-17・SW-18）。戻り値は `NONE`（入れた・既に入っていた・入れ直した）、`NOT_SUPPORTED`（bundle なし）、`WRONG_THREAD`
- **権限の要求**: 拒否は `NONE` で `granted` = 0（SW-26）
- **category**: `MacLibrary` の FIFO（SW-22）。完了は読み直しで確かめた後。読み直しで見えないときは MP2-16 の (4): 完了の `invalidCategory` は、`MacLibrary` の `isCategoryNotReadBack`（MP2-23。TB-0b で足した）が真なら `STORAGE_FAILED`、偽（検査の失敗）なら `INVALID_PARAMETER`。受け口は理由の文字列を比べない。入口が `MacLibrary` の検査で断る値（id の空と 65 文字以上。数え方は同じ `String.count`）を先に断るので、検査の失敗は入口の戻り値で返る（AP-19）
- **入口の順**（TB-6）: 通知センターに届きうる関数は、bundle が無ければ、`callback` の `NULL` より先に `NOT_SUPPORTED`（`_create` と同じ）。そのあと `callback` の `NULL`、入力の検査の順。受け手の登録（OP-39・OP-40）は bundle → `callback`・出力の `NULL` → `NOT_INITIALIZED`。OP-38 は bundle → `callback` の `NULL` → `NOT_INITIALIZED`
- **識別子**（TB-6。17.6 で直した）: `remove_category_async` の id は category の id と同じ 64 文字まで（65 文字以上は入口で `INVALID_PARAMETER`）。空はライブラリに渡さず、何も消さずに `NONE`（iOS と同じ）。`cancel_scheduled_async`・`remove_delivered_async` の id は `NULL` だけを断り、空は通して何も消さずに `NONE`（iOS と同じ）。`update_async` は `identifier` の通知を置き換える（無ければ足す）。content の id は使わない（iOS と同じ）。`MacLibrary` の `update(identifier:content:trigger:)` は content の id で足すので、受け口が content の id を `identifier` に置き換えて渡す（`MacLibrary` は変えない。Swift の口は今のまま content の id）
- **値**（TB-6）: `get_authorization_status_async` の失敗の完了の状態は `NOT_DETERMINED`（0。「失敗のときの値は 0」）。知らない状態は `UNSUPPORTED`（6。4・5 は iOS の `EPHEMERAL`・`UNKNOWN` なので使わない。2026-12-01、17.5）。`_date_millis_at` は予約・範囲外・`NULL` と `int64_t` に入らない日時で 0、1970 年より前は負（iOS と同じ。17.6 で -1 から直した）
- **バッジ**: `set_badge_count_async` の負は `INVALID_PARAMETER`、0 で消す
- **権限の事前の確かめ**（MP2-13）: `show_async`・`update_async`・`schedule_async` は、入口の検査の後、main で `add` の前に権限の状態を読み、`authorized`・`provisional` でなければ `add` を呼ばずに完了で `PERMISSION_DENIED`（10）。入口の戻り値ではない（状態を読むのは非同期のため）。確かめた後の状態の変化は守らない。Swift の `show`・`update`・`schedule` は確かめない（K-9）

### 6.4 Share（`Share.h`）

| 型 | 中身 |
|---|---|
| `ntk_share_item` | `kind`（`TEXT` 0・`URL` 1・`IMAGE_FILE` 2・`FILE` 3）、`value`（必須） |
| `ntk_share_request` | `items`・`item_count`（0 は入口で `EMPTY_CONTENT`）、`excluded_service_titles`・`excluded_service_title_count`（`NULL` と 0 は除かない） |
| `ntk_share_service_request` | `items`・`item_count`、`recipients`・`recipient_count`、`subject`（`NULL` は無し） |
| `ntk_share_result` | `_completed`（`int32_t`。利用者が閉じたら・`NULL` は 0）、`_service_name`（`NSSharingService.title`、無ければ `NULL`） |

- 結果は要求の段階で受ける（A'）。結果を報告しないサービスは契約の外で、以後の Share は受付の時点で `SHOW_FAILED`（MP1-15、MP1-19）。名指しのサービスも同じ規則（MP2-20）
- 基点はいつも前面の window の contentView（MP1-18）
- **同時の 2 つ目**（TB-7）: 受け付けて完了していない Share がある間の 2 つ目（ピッカーでも名指しでも）は、入口の戻り値ではなく、受付の後の完了で `SHOW_FAILED`（main で `MacShareManager` の列が `alreadyInProgress` を返す。ヘッダーの「at once」は「すぐの完了」）。2 つ目は system に届かない
- **入口**（TB-7）: 順は `callback` の `NULL` → サービスの名前（名指しだけ）→ 要求。サービスの名前の `NULL` と空は入口で `INVALID_PARAMETER`（知らない名前は完了で `NO_SHARE_TARGET`）。要求の項目 0 の `EMPTY_CONTENT` は項目を読む前。受け手の配列は件数 0 なら `NULL` でよい

## 7. 変える文書とコード

| もの | 変えること | 時期 |
|---|---|---|
| `MacNotificationManager` | MP2-10: `cancelScheduled(identifier:completion:)`・`cancelAllScheduled(completion:)`・`removeDelivered(identifier:completion:)`・`removeAllDelivered(completion:)` を、**今の 4 つの口（完了なし）を残したまま別の overload として足す**。`completion: @escaping @MainActor @Sendable (Result<Void, NotificationDomainError>) -> Void`（既定値なし。今の口の関数の参照 `let f: () -> Void = manager.cancelAllScheduled` を壊さない。K-9、TB-0 の Codex v1 A-1）。system の同期の削除を呼んだ後、main で 1 回。bundle が無ければ `unavailableInProcess`。MP2-22: `nonisolated public static var isDelegateInstalled: Bool` | TB-0 |
| `NotificationTrigger` と repository の共通の検査 | MP2-21: `public var isValid: Bool`（落ちる入力だけ偽。6.3 の表の Swift の列）。repository が system の trigger を作る前にこれを確かめ、偽なら `invalidTrigger`（どの口からも通る）。今成功している呼び出しは変えない | TB-0 |
| `NotificationDomainError` | MP2-23: `public var isCategoryNotReadBack: Bool`（TM-1 の後。2026-11-30 に足した。発生元は `NotificationCategoryQueue` の読み直しの失敗） | TB-0b |
| `MacShareManager` | MP2-20: `shareViaService(content:serviceName:presenter:completion:)` と `async` 版。今の `shareViaService(content:serviceName:)` と 1.x の完了の形 `share(content:serviceName:completion:)` は deprecated にし、DocC に違いを書く | TB-0 |
| `MacLibraryCApi/Common/Registry.swift` | MP2-19 の B: 印を付けた追加の block（明示の選び方 2 つ。既定は今のまま）。iOS の `Common/` には触らない（D-1） | TB-2 |
| Swift の設計書 | 付録 A に上の口。10.2 に MP2-16 の (4) の例外（1 つの case が理由で 2 つの番号に分かれる） | TB-0 |
| 第 1 部 | 8 章の行を「第 2 部の MP2-n」に。1.1 と 8 章に Share の `CANCELED` が残っていれば直す | TB-0 |
| `scripts/common/c_abi_error_numbers.json` | MP2-16 の (1) | TA-1 |
| 0.1 の一覧 | ファイル名の日付 | 別の回 |

`MacLibrary` を開け直すので、TB-0 は swiftinterface の差、単体テストの VM の全件、ログの監査、`mac_unit_audit.json` の `treeHash` の取り直しとそのレビューまでを含む（Claude C-6）。MP2-19 を A にしていた場合は iOS の回帰（シミュレーターの `IosLibraryCApiTests` の全件・ASan・TSan、開始前の取り消し・再入の取り消し・`release`、`check_c_abi_contract_ios.py`、`check_ios_dist.py`、iOS の版をどこで出すか）を TB-0 の完了の条件に入れる必要があった。B に決めたので iOS は触らず、写しの照合（印の block を除く一致）だけを TA-1 で照らす。

## 8. API 設計

### 8.1 OP ごとの C 関数

| OP | C の関数 | 同期 / 非同期 | Swift の口 | 取り消し |
|---|---|---|---|---|
| OP-01 | `ntk_clipboard_copy_async` | 非同期 | `MacClipboardManager.copy(_:options:scope:completion:)` | - |
| OP-02 | `ntk_clipboard_append_async` | 非同期 | `append(_:ownership:completion:)` | - |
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
| OP-14 | `ntk_clipboard_cancel_detection` | 同期 | `cancelLoad(_:)` | - |
| OP-15 | `ntk_clipboard_add_change_listener_async` | 非同期 | `changes.add(scope:interval:handler:)` | - |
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
| OP-38 | `ntk_notification_get_launch_response_async` | 非同期 | `launchResponse()`（入口で `isDelegateInstalled`） | - |
| OP-39 | `ntk_notification_add_interaction_listener` | 同期 | `events.add(_:)`（受け口が 1 度だけ登録し分ける。5.4） | - |
| OP-40 | `ntk_notification_add_settings_request_listener` | 同期 | 同上 | - |
| OP-41 | `ntk_notification_listener_remove` | 同期 | 受け口の帳簿だけ（hub の登録は外さない） | - |
| OP-42 | `ntk_share_content_async` | 非同期 | `MacShareManager.share(content:presenter: .foreground, anchor: .presenter, completion:)` | - |
| OP-43 | `ntk_share_with_service_async` | 非同期 | `shareViaService(content:serviceName:presenter:completion:)`（7 章で足す） | - |

### 8.2 公開する関数の全体（104）

| ヘッダー | 数 | 関数 |
|---|---|---|
| `Common.h` | 11 | `ntk_version`、`ntk_last_system_code`、`ntk_string_data`、`ntk_string_size`、`ntk_string_free`、`ntk_bytes_data`、`ntk_bytes_size`、`ntk_bytes_free`、`ntk_string_list_count`、`ntk_string_list_at`、`ntk_string_list_free` |
| `Clipboard.h`（操作） | 16 | OP-01〜OP-16 の関数 |
| `Clipboard.h`（読み取り） | 17 | `ntk_clipboard_read_result_change_count`、`_item_count`、`_item_type_count`、`_item_type_at`、`_data`、`_free`（6）。`ntk_clipboard_snapshot_change_count`、`_item_count`、`_item_type_count`、`_item_type_at`、`_matching_count`、`_matching_at`、`_free`（7）。`ntk_clipboard_change_scope_kind`、`ntk_clipboard_change_scope_name`、`ntk_clipboard_change_count`、`ntk_clipboard_change_free`（4） |
| `Dialog.h` | 13 | OP-17〜OP-20 の 4 と、`ntk_dialog_result_answer_kind`、`_button_index`、`_button_title`、`_suppression_checked`、`_path_count`、`_path_at`、`_directory`、`_save_path`、`_free`（9） |
| `Notification.h`（操作） | 21 | OP-21〜OP-41 の関数 |
| `Notification.h`（ビルダー） | 7 | `ntk_notification_content_create`、`_set_body`、`_set_subtitle`、`_set_category`、`_add_user_info`、`_set_badge`、`_free` |
| `Notification.h`（読み取り） | 14 | `ntk_notification_list_count`、`_identifier_at`、`_title_at`、`_body_at`、`_date_millis_at`、`_free`（6）。`ntk_notification_interaction_notification_id`、`_action_id`、`_user_text`、`_user_info_json`、`_is_launch`、`_free`（6）。`ntk_notification_settings_request_notification_id`、`_free`（2） |
| `Share.h` | 5 | OP-42、OP-43 と `ntk_share_result_completed`、`ntk_share_result_service_name`、`ntk_share_result_free` |
| 計 | 104 | |

### 8.3 今のブリッジの 44 関数との対応表

| ブリッジの関数 | C ABI | 振る舞いの差 |
|---|---|---|
| `clipboardCopy` | OP-01 | JSON をやめ構造体。既定は local only のまま（MP2-7） |
| `clipboardAppend` | OP-02 | 所有権を JSON でなく構造体で（scope と change count） |
| `clipboardRead`・`clipboardReadData`・`clipboardSnapshot` | OP-03〜OP-05 | 結果はハンドル。型の無い `read_data` は `NONE` で `NULL`（1.x と同じ） |
| `clipboardClear` | OP-06 | |
| `clipboardCreatePasteboard`・`clipboardRemovePasteboard` | OP-07・OP-08 | |
| `clipboardDetectPatterns`・`clipboardDetectValues`・`clipboardDetectMetadata` | OP-09〜OP-11 | 取り消せる（OP-14）。values の JSON は 1.x と同じ |
| `clipboardAccessBehavior` | OP-12 | 完了で返す |
| `clipboardStartObserving`・`clipboardStopObserving` | OP-15・OP-16 | 受け手が複数、登録ごとの間隔。開始の成否は登録の完了で（MP2-8） |
| `clipboardCheckForegroundChange` | OP-13 | |
| `showDialog` | OP-17 | アイコンの全項目と抑止の欄（既定の題を含む）。ヘルプは完了でなくイベント（SW-8、MP2-5）。取り消せる |
| `showFileDialog`・`showMultiFileDialog`・`showFolderDialog`・`showMultiFolderDialog` | OP-18 | `choose` と `allows_multiple` で 1 つに（MP2-4）。選ばずに閉じたら `NONE` で件数 0 |
| `showSaveFileDialog` | OP-19 | 選ばずに閉じたら `NONE` でパス `NULL` |
| `NotificationSetup` | OP-21 | 起動の終わりまでに main から（第 1 部 1.4）。前の delegate に転送 |
| `NotificationRequestPermission` | OP-22 | 拒否は `NONE` で `granted` = 0。選択肢を受ける |
| `NotificationGetAuthorizationStatus` | OP-23 | 列挙で返す |
| `NotificationHasPermission` | OP-24 | |
| `NotificationOpenSettings` | OP-25 | |
| `NotificationShow`・`NotificationUpdate`・`NotificationSchedule` | OP-26〜OP-28 | ビルダーと trigger の構造体。落ちる trigger を断る（MP2-21） |
| `NotificationCancelScheduled`・`NotificationCancel` | OP-29 | 同じ操作を 1 つに。完了を持つ（MP2-10） |
| `NotificationCancelAllScheduled`・`NotificationCancelAll` | OP-30 | 同上 |
| `NotificationGetScheduled`・`NotificationGetDelivered` | OP-31・OP-32 | 一覧はハンドル |
| `NotificationRemoveDelivered`・`NotificationRemoveAllDelivered` | OP-33・OP-34 | 完了を持つ |
| `NotificationRegisterCategory`・`NotificationRemoveCategory` | OP-35・OP-36 | ほかの category を消さない（SW-22） |
| `NotificationSetActionReceivedCallback`・`NotificationSetTextInputActionReceivedCallback` | OP-39 | 1 つの受け手で両方（`_user_text` で分ける）。複数の登録と解除。install の前は `NOT_INITIALIZED` |
| `NotificationSetBadgeCount` | OP-37 | 負は `INVALID_PARAMETER` |
| `shareContent` | OP-42 | 同時の 2 つ目は `SHOW_FAILED`。結果はハンドル |
| `shareViaService` | OP-43 | 前面と受付の規則（MP2-20）。名前（MP2-14） |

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
| OP-02 | 非同期 | 同上 | 同上 | 同上（change count を照らす） |
| OP-03 | 非同期 | 同上 | 同上 | 同上（確認が出うる） |
| OP-04 | 非同期 | 同上 | 同上 | 同上 |
| OP-05 | 非同期 | 同上 | 同上 | 同上 |
| OP-06 | 非同期 | 同上 | 同上 | 同上 |
| OP-07 | 非同期 | 同上 | 同上 | 同上 |
| OP-08 | 非同期 | 同上 | 同上 | 同上 |
| OP-09 | 非同期 | 検査、ID、箱 → main | `@MainActor`、task（始めに箱を確かめる） | `detectPatterns` 非同期 |
| OP-10 | 非同期 | 同上 | 同上 | `detectValues` 非同期（確認が出うる） |
| OP-11 | 非同期 | 同上 | 同上 | `detectMetadata` 非同期 |
| OP-12 | 非同期 | 検査 → main | `@MainActor` 同期 | `accessBehavior` |
| OP-13 | 非同期 | 同上 | 同上 | `changeCount` |
| OP-14 | 同期 | 箱を閉じる | `nonisolated` | - |
| OP-15 | 非同期 | 検査、帳簿 → main | `@MainActor`（`add` が投げれば完了で失敗） | 監視の task |
| OP-16 | 同期 | 帳簿 → main に解除を積む | `@MainActor` | - |
| OP-17 | 非同期 | 検査、ID、箱、`show` を呼び出し元で（MP2-19） | 列に積む（D-8 A'） | `runModal` |
| OP-18 | 非同期 | 同上 | 同上 | 同上 |
| OP-19 | 非同期 | 同上 | 同上 | 同上 |
| OP-20 | 同期 | `cancel(_:)` だけ | `nonisolated`。完了は run loop の block | `abortModal` |
| OP-21 | 同期（main） | main の確かめ、bundle の確かめ | `@MainActor` 同期 | delegate の代入 |
| OP-22 | 非同期 | bundle の確かめ → main | 非同期 | `requestAuthorization` |
| OP-23 | 非同期 | 同上 | 同上 | `getNotificationSettings` |
| OP-24 | 非同期 | 同上 | 同上 | 同上 |
| OP-25 | 非同期 | 同上 | main | `NSWorkspace.open` |
| OP-26 | 非同期 | 同上、trigger の検査 | 非同期 | `add` |
| OP-27 | 非同期 | 同上 | 同上 | 同上 |
| OP-28 | 非同期 | 同上 | 同上 | 同上 |
| OP-29 | 非同期 | bundle の確かめ → main | 同期の削除の後に完了（7 章） | `removePending...` 同期 |
| OP-30 | 非同期 | 同上 | 同上 | 同上 |
| OP-31 | 非同期 | 同上 | 非同期 | `getPending...` |
| OP-32 | 非同期 | 同上 | 同上 | `getDelivered...` |
| OP-33 | 非同期 | 同上 | 同期の削除の後に完了（7 章） | `removeDelivered...` 同期 |
| OP-34 | 非同期 | 同上 | 同上 | 同上 |
| OP-35 | 非同期 | 同上 | FIFO | `get`・`set`・読み直し |
| OP-36 | 非同期 | 同上 | 同上 | 同上 |
| OP-37 | 非同期 | 同上 | 非同期 | `setBadgeCount` |
| OP-38 | 非同期 | bundle と install の確かめ → main | `@MainActor` 同期 | - |
| OP-39 | 同期 | bundle と install の確かめ、帳簿 → main（最初だけ hub に登録） | `@MainActor` | - |
| OP-40 | 同期 | 同上 | 同上 | - |
| OP-41 | 同期 | 帳簿だけ | - | - |
| OP-42 | 非同期 | 検査 → main | 列（受付で 2 つ目を断る） | ピッカー |
| OP-43 | 非同期 | 同上 | 列（同上。サービスを始めたら枠を返す） | `NSSharingService.perform` |

### 9.1 C ABI で加わる変換

| 変換 | 中身 |
|---|---|
| 構造体 → Swift の値 | `StructReader`（`struct_size`、配列の要素の大きさ、`reserved` の 0）。入力のポインターは戻る前に写す。返すハンドルは受け手のもの、ハンドルが持つ文字列は親の `_free` まで |
| 文字列 | 厳密な UTF-8（第 1 部 5.8〜5.11）。出力は `ntk_string` か、ハンドルが持つ文字列 |
| エラー | 11 章の表（Swift の case → C の名前）。`system_code` は 0（MP2-12） |
| userInfo | 入力はキーと値、出力は JSON（MP2-11） |
| 日時 | 一覧の `_date_millis_at` は UNIX 時刻のミリ秒 |

## 10. 振る舞いの集合との対応（企画 6 章）

| ID | 種類 | 振る舞い | OP | 読み取り・完了の値 |
|---|---|---|---|---|
| BH-01 | 操作 | Clipboard の書き込み（copy・所有権つきの append、local only、scope） | OP-01、OP-02 | change count |
| BH-02 | 操作 | Clipboard の読み出し（read・readData・snapshot） | OP-03〜OP-05 | `ntk_clipboard_read_result_*`、`ntk_bytes`、`ntk_clipboard_snapshot_*` |
| BH-03 | 操作 | 貼り付け板の消去・作成・削除 | OP-06〜OP-08 | change count、scope |
| BH-04 | 操作 | 検出（patterns・metadata は内容を読まない、values は内容を読む）と、確認の状態・前面の変化 | OP-09〜OP-13 | パターンのビット、values の JSON、metadata のビットと型、`ntk_clipboard_access_behavior`、真偽値 |
| BH-05 | 操作 | Dialog のアラートと 5 種のパネル（開く 4 種・保存） | OP-17〜OP-19 | `ntk_dialog_result_*` |
| BH-06 | 操作 | 通知の権限（要求・状態・有無）と設定の画面 | OP-22〜OP-25 | `granted`、状態の列挙、真偽値 |
| BH-07 | 操作 | 通知の表示・更新・予約・取り消し・一覧・削除 | OP-26〜OP-34 | `ntk_notification_list_*` |
| BH-08 | 操作 | 通知の category とバッジ | OP-35〜OP-37 | - |
| BH-09 | 操作 | Share（ピッカーと名指しのサービス） | OP-42、OP-43 | `ntk_share_result_*` |
| CM-01 | 完了 | Clipboard の操作の完了（成功の値・失敗の番号・取り消し） | OP-01〜OP-13、OP-15 | 11.3 |
| CM-02 | 完了 | Dialog とパネルの完了（ボタン・抑止・パス・選ばずに閉じた・取り消し・ホストの介入） | OP-17〜OP-19 | 11.1 |
| CM-03 | 完了 | 通知の操作の完了 | OP-22〜OP-38 | 11.2 |
| CM-04 | 完了 | Share の完了（完了した・閉じた・失敗） | OP-42、OP-43 | 11.4 |
| EV-01 | イベント | Clipboard の変化 | OP-15 | `ntk_clipboard_change_*` |
| EV-02 | イベント | 通知のアクションとテキスト入力のアクション（本文の押下を含む） | OP-39 | `ntk_notification_interaction_*` |
| EV-03 | イベント | Dialog のヘルプ | OP-17 | `request_id` |
| RG-01 | 登録と解除 | Clipboard の受け手の登録と解除（監視の開始と停止を兼ねる） | OP-15、OP-16 | - |
| RG-02 | 登録と解除 | 通知の受け手の登録と解除 | OP-39〜OP-41 | - |
| RG-03 | 登録と解除 | delegate を入れる（`NotificationSetup` の置き換え） | OP-21 | - |
| PR-01 | 追加 | 起動のきっかけになった通知の取得 | OP-38 | `ntk_notification_interaction_*` |
| PR-02 | 追加 | `openSettingsFor` のイベント | OP-40 | `ntk_notification_settings_request_*` |
| PR-03 | 追加 | Dialog の取り消しと Clipboard の読み込みの要求ごとの取り消し | OP-14、OP-20 | - |

区分の数: 操作 9、完了 4、イベント 3、登録と解除 3、追加 3。2a の照合が保証するのは構文の網羅（どの行にも OP があり、8.1 のどの OP もどれかの行にあり、読み取りの名前が 8.2 にある）まで。ブリッジの入力と結果の意味が失われていないこと（所有権、アイコン、既定値など）は、8.3 の表のレビューと 12.1 の写しの試験が受け持つ。

## 11. エラー

番号は `scripts/common/c_abi_error_numbers.json` の機能ごとの表（第 1 部 5.10、iOS P1-7）。Swift の case の数値（`errorCode`）は表の 2 列目に書く。共通の 0〜5（`NONE`・`INVALID_PARAMETER`・`NOT_INITIALIZED`・`NOT_SUPPORTED`・`UNKNOWN`・`OUT_OF_MEMORY`）は全部のヘッダーで宣言する。macOS で使わない番号もヘッダーでは宣言し、どの関数も返さない（11.5 の欠番の表）。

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

入口と完了の分け方（AP-19。6.2）: 入口で戻り値の `INVALID_PARAMETER`（完了は呼ばない）は、`NULL` の要求と `callback`、`struct_size`・予約の値、厳密でない UTF-8、ボタン 0、ボタンの題の `NULL`、範囲外の列挙（style・アイコンの kind（0 を含む）・描き方・太さ・大きさ・`choose`）、正でない・有限でない `point_size`、件数のある `NULL` の配列、抑止の欄が無いのに題がある、空の `directory`。完了で `INVALID_PARAMETER`（`MacLibrary` の `invalidConfiguration`）は、空の題（`NULL` を含む）、既定のボタンが 2 つ以上、アイコンの種類ごとの中身（記号に描き方が無い、palette の色が 1〜3 でないなど）

### 11.2 `ntk_notification_error`

| Swift の case | `errorCode` | C の名前 | 番号 |
|---|---|---|---|
| `unsupportedOS` | 1001 | `NOT_SUPPORTED` | 3 |
| `permissionDenied` | 1002 | `PERMISSION_DENIED`（C の経路では Swift の口からは届かない。C の `PERMISSION_DENIED` は、受け口が `show`・`update`・`schedule` の前に権限を確かめたときの値（MP2-13）。権限の要求の拒否は `NONE` で `granted` = 0） | 10 |
| `permissionRequestFailed` | 1003 | `AUTHORIZATION_FAILED` | 20 |
| `delegateNotInstalled` | 1006 | `NOT_INITIALIZED`（入口の照会で先に返す） | 2 |
| `unavailableInProcess` | 1007 | `NOT_SUPPORTED`（入口で戻り値として返すのが先） | 3 |
| `notForeground` | 1008 | `NOT_FOREGROUND`（C の経路では起きない: MP2-1） | 8 |
| `invalidContent` | 1101 | `INVALID_PARAMETER` | 1 |
| `invalidTrigger` | 1102 | `INVALID_PARAMETER` | 1 |
| `invalidCategory`（検査の失敗） | 1103 | `INVALID_PARAMETER` | 1 |
| `invalidCategory`（`isCategoryNotReadBack`） | 1103 | `STORAGE_FAILED`（MP2-16 の (4)、MP2-23。`isCategoryNotReadBack` が真のとき。TB-0b で足した） | 13 |
| `invalidUserInfo` | 1105 | `INVALID_PARAMETER` | 1 |
| `addFailed` | 1201 | `ADD_REQUEST_FAILED` | 18 |
| `setBadgeFailed` | 1204 | `SET_BADGE_COUNT_FAILED` | 19 |
| `openSettingsFailed` | 1205 | `SETTINGS_NOT_OPENED` | 15 |
| （main 以外からの install） | - | `WRONG_THREAD` | 16 |

### 11.3 `ntk_clipboard_error`

| Swift の case | `errorCode` | C の名前 | 番号 |
|---|---|---|---|
| `emptyContent` | 1501 | `EMPTY_CONTENT`（`item_count` が 0） | 6 |
| `emptyRepresentations` | 1502 | `EMPTY_ITEMS`（ある項目の `representation_count` が 0） | 7 |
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
| `alreadyInProgress` | 1408 | `SHOW_FAILED`（入口の戻り値でなく、受付の後の完了。6.4） | 19 |
| `invalidItem` | 1409 | `INVALID_PARAMETER` | 1 |
| `notForeground` | 1410 | `NOT_FOREGROUND` | 6 |
| `noPresenter` | 1411 | `SHOW_FAILED` | 19 |

### 11.5 番号の表（`scripts/common/c_abi_error_numbers.json`）と欠番

- 足すもの: Clipboard の表に `WRITE_REJECTED`（30）と `OWNERSHIP_LOST`（31）（MP2-16 の (1)。決まったら TA-1 で）。ほかの機能の表は変えない
- 2a の照合が、macOS のヘッダーの列挙の値 = この表 = Android・iOS のヘッダーの同じ名前の値であることを照らす

| 機能 | macOS のヘッダーが宣言するが、どの関数も返さない名前 |
|---|---|
| Dialog | `HOST_START_FAILED`（9） |
| Notification | `CANCELED`（6）、`CANCELED_BY_SYSTEM`（7）、`HOST_START_FAILED`（9）、`EXACT_ALARM_NOT_ALLOWED`（11）、`RESOURCE_NOT_FOUND`（12）、`SERVICE_START_NOT_ALLOWED`（14）、`ATTACHMENT_LOAD_FAILED`（17） |
| Clipboard | `INVALID_URI`（8）、`SECURITY`（11）、`INVALID_COLOR`（15）、`INVALID_IMAGE_DATA`（16）、`INVALID_EXPIRATION`（17）、`FILE_NOT_FOUND`（19）、`IMAGE_LOAD_FAILED`（20）、`IMAGE_ENCODE_FAILED`（21）、`NO_MATCHING_ITEM`（23）、`UNEXPECTED_TYPE`（25）、`FILE_COPY_FAILED`（26） |
| Share | `CANCELED_BY_SYSTEM`（20。MP1-19）、`INVALID_MIME_TYPE`（11）など Android だけの名前（12〜16） |

## 12. テスト設計

### 12.1 C ABI のテスト（`MacLibraryCApiTests`。XCTest から C の関数を呼ぶ）

通常・ASan・TSan の 3 通りで、15 と 26 の VM で流す（MP1-22。`scripts/mac/test_mac.sh --capi`）。**組むのは VM の中の Xcode 26.6**: `test_mac.sh --capi` が capi のビルドと試験に限って `DEVELOPER_DIR` で 26.6 を選び、その版（`xcodebuild -version` が 26.6）を VM の中で確かめ、違えば FAIL にする。15 の VM の既定の Xcode 26.3 と、その profile の資格（UI と単体の道）は変えない。ホストで test bundle を組んで渡す形より、この Mac で組む物が減り、渡す物の同一性の確かめも要らないため（TB-2 の Codex v1 A-2）。ホストは権限を一度も求めない専用のアプリ（`MacLibraryCApiTestHost`）で、UI テスト用のアプリと bundle を分ける。**bundle の無いプロセスの行だけは、ホストを持たない別の試験のターゲット（`MacLibraryCApiHostlessTests`）で流す**（Codex B-7・Claude B-5）。

| 観点 | 中身 |
|---|---|
| 入口の検査 | 8.2 のすべての関数で、`NULL`（`callback` を含む）、厳密な UTF-8 の拒否、`struct_size`（小さい、上限、知らない部分の 0 と 0 以外、`reserved`）、配列の要素の `struct_size`、範囲（列挙とビット）、6.x の表の `NULL`・空・未指定。出力の引数に入口で `NULL` を書くこと。網羅は 2a で照らす |
| 0 で埋めた構造体と `NULL`（MP2-6） | 写しの関数で Swift の値と比べる: 書き込みの選択肢が local only、開くパネルが「ファイルを 1 つ」、抑止の欄の有無と既定の題、アイコンの既定、trigger の `NULL` が `IMMEDIATE`、0 で埋めた trigger が秒数 0 の `TIME_INTERVAL` で `INVALID_PARAMETER`（17.5） |
| 入口と完了の分け方（AP-19） | 件数 0（`EMPTY_ITEMS`・`EMPTY_PATTERNS`・`EMPTY_CONTENT`）、ボタン 0、6.3 の表の C の入口の列（`schedule_async` の `IMMEDIATE` を含む）が戻り値で返り、完了は呼ばれず、`release` が戻る前に 1 回。**プロセスが落ちない**。Swift の列だけで断る行（Swift の口で `invalidTrigger`）は Swift の単体テストで |
| 写しの表 | 受け口の純粋な関数（Swift の case → C の名前）を `@testable import MacLibraryCApi` で、11 章の全行と比べる |
| 完了 | 非同期の OP がちょうど 1 回、main で、main から呼んだときは戻った後。`release` がちょうど 1 回 |
| main を待たない | main を止めた状態で `ntk_notification_install` のほかの全関数が待たずに戻る。受け付けたものは後で main で 1 回ずつ。通知センターと共有のサービスに届かないよう、受け口の中の口を偽物に差し替える |
| Dialog の取り消し（MP2-19） | 始まる前（main キューの block を止め、ホストのモーダルを模して main の run loop だけを回す）・列の中・表示中のそれぞれで、`CANCELED` が 1 回、run loop の block で届き、`release` が 1 回。**完了のコールバックの中からの取り消し、完了と並ぶ別のスレッドからの取り消し、ID を受け取ってすぐの取り消し**でも、完了と `release` がちょうど 1 回ずつ（v2 の Codex A-1）。main キューの完了とのどちらの順でも `user_data` に二度触れない。止めていた開始の block が後で走っても表示しない |
| Clipboard の取り消し | OP-14: `CANCELED` で 1 回、受付の直後の取り消しで検出を呼ばない。知らない ID と完了の後の ID は `NONE` |
| 所有権（MP2-7） | `copy` の change count で `append` が通る。間にほかの書き込み（名前付きの貼り付け板）があれば `OWNERSHIP_LOST` |
| Clipboard の受け手（MP2-8） | 6.1 の状態の表の全行: 消した名前付きの貼り付け板への登録が `done_fn` で `UNAVAILABLE`、イベントが来ず、`release` が `done_fn` の後に 1 回、失敗の後の解除が何も呼ばない。成功の `done_fn` が最初のイベントより前で、成功の `done_fn` では `release` が来ない。開始の前の解除で `CANCELED`。`done_fn` の中の解除。登録の後の変化が両方の受け手に届く |
| 受け手の解除（MP2-24） | `NULL` の解除が何もしない（解除の後の再利用と種類違いは契約の外なので試験しない） |
| 通知の受け手（5.4、MP2-22） | install の前は `NOT_INITIALIZED`（Swift の口で入れた後は通る）。設定の要求の受け手を先に登録しても、後の応答の受け手が保っていた応答を受ける。全部を外して登録し直す。配っている最中の解除と登録（AP-21） |
| 権限の事前の確かめ（MP2-13） | 受け口の中の口を偽物にして、権限の状態ごとに `show_async`・`update_async`・`schedule_async` を呼ぶ: `notDetermined`・`denied`・知らない値では `add` を呼ばずに完了が `PERMISSION_DENIED` で 1 回、`release` が 1 回。`authorized`・`provisional` では `add` を呼ぶ。`update` は確かめで断ったとき前の通知・予約を消さない。権限の要求の拒否は `NONE` で `granted` = 0。Swift の口（`MacLibrary`）は確かめないことを、Swift の単体テストの今の行で保つ |
| bundle の無いプロセス | ホストの無いターゲットで、6.3 の bundle の表の関数が `NOT_SUPPORTED` を戻り値で返し、プロセスが落ちない。読み取りと `_free` は契約どおり動く |
| Share の同時の 2 つ目 | 1 つ目が結果を待っている間（受け口の中の口を偽物にして）、ピッカーと名指しのサービスのどちらの 2 つ目も受付の時点で `SHOW_FAILED` |
| 構造体の配置 | 付録 A の各構造体の `sizeof` と `offsetof` を arm64 と x86_64 で |
| system_code | 失敗しうる関数の後の `ntk_last_system_code()` と、完了の `system_code` が 0（D-13） |
| 実行時のクラス | `@objc` で名前を固定したクラスが無い（D-11） |
| ログ | 受け口のソースを `LibraryLogAuditTests` と同じ規則で監査する |

### 12.2 VM の上の通しの確かめ

| 観点 | 中身 |
|---|---|
| 通知のイベント | C から出した通知を UI テストで押し、OP-39 の受け手に届く（本文・アクション・テキスト入力）。コールドスタートと `_is_launch`（install は `main` の中）。通知センターが起こしたアプリにはランナーの環境が無いので、UI テストのアプリの `VMGate` は「`kern.hv_vmm_present` = 1」かつ「`NTK_HOST=vm` か、ランナーが VM の中に置く印のファイル（`/private/tmp/ntk-vm-gate`、1 行 `ntk-vm-gate <回の id>`。capi の UI の回の準備で作り、終わりと次の回の片づけで消す）」で通す（TB-6）。設定の要求のイベントは単体テストだけで、UI テストは無い |
| 前の delegate | ホストが先に入れた delegate に、印の無い通知が転送される（MM-7 の C 版） |
| Dialog | C から出したアラート・パネルを UI テストで押し、結果の値。ヘルプのイベント。アイコンの色・大きさ。取り消し（ホストのモーダルの上でも。D21 の C 版） |
| Share | C から開いたピッカーで Copy を選び `completed` と `service_name`。同時の 2 つ目が `SHOW_FAILED`。名指しのサービスを後ろから呼んで `NOT_FOREGROUND` |
| Clipboard | 名前付きの貼り付け板で書いて読む。一般の貼り付け板の確認と拒否（許可・拒否・未検出・空のデータを分けて）は VM だけ |
| 通知の順序 | `cancel_all_scheduled_async` の完了の中の `schedule_async` が残る（TM-1 の後） |

### 12.3 機械照合（2a）

- `scripts/mac/check_c_abi_contract_mac.py` を `scripts/common/c_abi_contract_common.py` の上に作る（iOS と同じ形）。共通の読み取り（`section_8_2` は 4 列、`error_table_rows` は番号が先）はこの設計書の 8.2・11 章の形と違うので、TA-1 で明示の読み取りを足す（読めない行を無視して通さない）。入力: 付録 A（5 つの C の block。各 block の前の見出し `### A.n` の `NativeToolkitC/<名前>.h` と組にする）、8.1、8.2、10 章、11 章、`mac/MacLibraryCApi/include/NativeToolkitC/*.h`
- 照らすもの:
  - 8.2 = ヘッダー = 付録 A の関数（合計 104）、宣言の一致（コメントを除く。列挙の定数は宣言の中にあるので消えない）
  - 10 章のどの行にも OP があり、8.1 のどの OP もどれかの行にある。区分の数。読み取りの名前が 8.2 にある
  - 11 章の値 = ヘッダーの列挙、`scripts/common/c_abi_error_numbers.json` = macOS・iOS・Android のヘッダー
  - `ClipboardError`・`ShareError`・`DialogError`・`NotificationDomainError` の全 case が 11 章の表にある（順は見ない）
  - 4 つの OS の `Common.h` の一致（コメントを除く）
  - **OS をまたぐ同じ名前**（`cross`。2026-12-01、17.5）: macOS のヘッダー（`--design-only` では付録 A）が iOS・Android・Windows の公開ヘッダーと同じ名前で宣言するものの、宣言の種類（構造体・typedef・コールバック・関数・定数。不透明なハンドルと構造体も別）、定数の値、typedef の型、関数とコールバックの戻り値の型。列挙は、定数の共通の接頭辞（`NTK_NOTIFICATION_TRIGGER_` など）が同じものどうしで、同じ値が同じ名前であること（iOS の `LOCATION` 2 があるので、macOS の trigger の種類に別の名前の 2 を置けない）。他の OS どうしが既に違うところ（Windows のエラーの番号、Android の通知の id の型）は、iOS・Android・Windows の順で最初に宣言する OS に従う。**同じ名前で違ってよいものの表は作らない**（AP-5）。関数の引数と構造体の欄は OS ごとに宣言するので照らさない（16 章。照らすと、OS ごとと決めた 12 の関数と 2 つのコールバックが落ちる。親の決め、2026-12-01）。他の OS ごとに必須の公開ヘッダーの一覧（iOS 5、Android 6、Windows 4）を持ち、1 つでも欠ける・読めない、または読めない宣言があれば落ちる（Codex v1 B-1）
  - **`IosLibraryCApi/Common/` と `MacLibraryCApi/Common/` の写しの一致**（名前の置き換えのあとで同じ。`Registry.swift` は MP2-19 の印の block を除いて同じ。許しの表は理由つき）
  - 名前の規則（`ntk_<機能>_`、`_async`、`_free`、型と関数の名前が重ならない）、ASCII
  - 8.1 の「Swift の口」が swiftinterface にある（7 章の口は TB-0 の後の基準で）
  - 受け口の入口の属性が `@c @implementation`
- ヘッダーだけのコンパイル（C99、C11、C++、Objective-C。`-Wall -Wextra -Werror`）
- ビルドの後: arm64 と x86_64 の `nm -gU` の `_ntk_*` = 8.2
- `scripts/mac/check_manual_c_examples_mac.py`（マニュアルの C の例が付録 A の宣言で組める。例が無いときは SKIP）
- 自己テストで、各照合を 1 つずつ壊すと落ちる（付録 A の block の取り違えを含む）。iOS・Android・Windows の照合も今と同じに通る

### 12.4 smoke（`MacLibraryCApiSmoke`）

配布物の 2 つの xcframework だけで組む C / Objective-C のアプリ（Swift のコードを持たない）。Xcode 26.6 と 26.3 で組み、arm64 と Rosetta の x86_64 で動かす。`ntk_notification_install`、名前付きの貼り付け板の書き込みと読み取り、Dialog（表示の後に `ntk_dialog_cancel` で `CANCELED` まで）を通し、各要求の完了と `release` が main で 1 回ずつ来ることを数える。Hardened Runtime と sandbox の組み合わせ、同じ Team と Library Validation の正の例・ad-hoc の失敗の例（企画 7 章）。sandbox の C のホストでパネルのパスを後から読み、そのファイルを Share に渡す（決定の文書 8.6）。VM で流す。

### 12.5 どこで何を流すか

| もの | 組む | 流す |
|---|---|---|
| `MacLibraryCApi` と `MacLibraryCApiTests`（通常・ASan・TSan） | VM の中、Xcode 26.6（12.1） | 15 と 26 の VM、arm64。x86_64 は Rosetta で通常だけ |
| `MacLibraryCApiHostlessTests` | 同上 | 同上 |
| UI テスト（12.2） | 同上 | 15 と 26 の VM |
| smoke | ホスト、26.6 と 26.3（配布物だけを使う） | VM、arm64 と Rosetta の x86_64 |
| `MacLibrary` の interface を 26.3 で読む | ホスト | ホスト（何も起動しない。1b の C7 の試作） |

### 12.6 配布物の照合（`check_mac_dist.py`）と変異

- `check_mac_dist.py` の項目は企画 7.3 の表のとおり（公開シンボル = 8.2、capi が Swift の API を出さない、依存、`__cxa_atexit` が無い、install name と rpath、版付きの構成の symlink、minos 15.0、版、署名、ヘッダー、スライス）
- 足した検査は、契約を保ったまま形を変える変異で壊して落ちることを確かめる（`common.md`「検査の書き方」）

## 13. 実装タスク分解

| ID | 内容 | 見積 | 依存 | 完了の条件 |
|---|---|---|---|---|
| TM-1 | VM の測り: G2-1（権限なしの `add`）、G2-2（枠を返した後のサービスの UI）、G2-3（N20 の読み直し）、G2-4（削除の直後の予約を 20 回） | 1.0日 | - | 結果を作業の記録に書き、MP2-10・MP2-13・MP2-16 の (4)・MP2-23 と Share の枠を決め直した |
| TB-0 | 7 章の `MacLibrary` の変更（MP2-10・MP2-20・MP2-21・MP2-22）と Swift のテスト、文書の直し | 1.5日 | - | 足した口のテスト、swiftinterface の差、単体テストの VM の全件、ログの監査、`treeHash` の取り直しとレビュー |
| TB-0b | MP2-23（TM-1 の後） | 0.5日 | TM-1、TB-0 | 同上 |
| TA-1 | `check_c_abi_contract_mac.py`、番号の表、ほかの OS の照合を OS の数によらない形に。**第 2 部の 8.2（3 列。`_` で始まる省略の名前を前の完全な名前の接頭で広げる）と 11 章（Swift の case が先、`errorCode` が 2 列目）を明示に読む関数**と、その自己テスト（読めない行・数の合わない行で落ち、黙って飛ばさない）。`Registry.swift` の印の block を除く写しの照合 | 1.5日 | TB-0 | 付録 A で通る（`--design-only`）。自己テストで壊すと落ちる。`Common/` の写しの照合 |
| TA-2 | `check_manual_c_examples_mac.py` | 0.5日 | TA-1 | 例が無いときは SKIP |
| TB-1 | `MacLibraryCApi` の本番の形（5.6）、5 つの公開ヘッダー、`ntk_notification_install` | 1.0日 | TA-1 | `--design-only` なしで通る（未実装の関数は照合の `NOT_IMPLEMENTED_YET` の一覧に並べ、TB-8 で空にする）。ヘッダーだけのコンパイル |
| TB-2 | `Common/` の写し（`Registry.swift` の MP2-19 の block を含む）、版の確かめ、テストのホスト・ホストの無いターゲット・UI テスト用のアプリ、`test_mac.sh` の区分 | 1.5日 | TB-1 | 第 1 部 5.7 の `release` と完了のテスト。`Common/` の照合が通る |
| TB-3 | Clipboard（OP-01〜OP-16） | 1.5日 | TB-2 | 12.1 の Clipboard・所有権・受け手・取り消しの行 |
| TB-4 | Dialog（OP-17〜OP-20） | 1.0日 | TB-2 | 12.1 の Dialog の取り消しの行、12.2 の Dialog |
| TB-5 | 通知のビルダー・trigger・category（OP-26〜OP-28・OP-35・OP-36 の入力） | 1.0日 | TB-2、TM-1 | 写しの関数まで。6.3 の trigger の表の全行 |
| TB-6 | 通知の操作とイベント（OP-21〜OP-41） | 1.5日 | TB-5、TB-0b | 12.1 の bundle の無いプロセス・通知の受け手の行、12.2 の通知のイベント・前の delegate・順序 |
| TB-7 | Share（OP-42、OP-43） | 0.5日 | TB-2、TM-1 | 12.1 の Share の行、12.2 の Share |
| TB-8 | main を待たないことのテスト、競合の再現、ASan・TSan | 1.0日 | TB-3〜TB-7 | 全関数。未実装の一覧が空（`--require-complete`） |
| TB-9 | dist、`check_mac_dist.py`、smoke | 1.5日 | TB-8 | 12.4、12.6 |
| TC-1 | `unity-native-plugin` に渡す対応表と移行の手引き（16 章） | 0.5日 | TB-9 | 8.3 と 16 章を渡した |

合計見積: 16.0 日（TM 1.0、TA 2.0、TB 12.5、TC 0.5）。TM-1 の結果で MP2-13 が iOS P2-10 の形になった場合の手戻り（受け口の事前の確かめ。0.5 日ほど）は含まない（TM-1 でその形になった。TB-5・TB-6 で入れる）。

## 14. リスクと緩和策

| リスク | 緩和策 |
|---|---|
| TM-1 で、権限なしの `add` が黙って成功すると分かる | iOS P2-10 の形に決め直す（受け口の事前の確かめ）。Swift の口は変えない。**TM-1 の G2-1 で当たった（2026-11-30）ので、MP2-13 をこの形に決めた** |
| Share の枠の扱いが G2-2 で変わる | C の契約（完了 1 回、2 つ目は `SHOW_FAILED`）は変わらない。第 1 部 0.1 の弱点の行だけが変わる |
| Dialog の取り消しの完了の順（run loop） | MP2-19 と 12.1 の Dialog の取り消しの行 |
| `Common/` の写しが iOS とずれる | 差は `Registry.swift` の印の block だけにし、それを除いた一致を 2a で照らす（MP2-19、12.3） |
| ASan・TSan をこの Mac で流せない | VM で流す（MP1-22） |
| capi を 26.3 で組めない | 26.3 は配布物の smoke と interface の読み込みだけ（3.1、12.5） |

## 15. Definition of Done

### 15.1 機能

- 8.1 の 43 の操作が付録 A の宣言で実装され、10 章のどの振る舞いにも OP がある
- 11 章の写しが全 case で実装と一致する

### 15.2 品質

- 12.1 が 15 と 26 の VM で通常・ASan・TSan で通る。12.2 の UI テストが通る
- 12.3 の照合が `--library --require-complete` で通る。自己テストで壊すと落ちる
- エラー・警告 0（capi と C ABI のテストは Xcode 26.6。`MacLibrary` は 26.6 と 26.3）。**例外**: TSan で組む `MacLibraryCApiTestHost` のリンクの `ld: warning: duplicate -rpath '@executable_path' ignored` の 1 件（TSan のときだけ clang の driver と Xcode の両方が同じ rpath を足し、ld に消す選択肢が無い。TSan の試験の host だけに出て、配布物には出ない。TB-2、作業の記録 4.2）

### 15.3 構成と文書

- `check_mac_dist.py` が最後の dist で通り、smoke が 26.6 と 26.3、arm64 と x86_64 で通る
- C ABI の Doxygen が付録 A の宣言から作れる

## 16. `unity-native-plugin` に渡す範囲

8.3 の対応表（ブリッジの 44 関数 → C の関数と振る舞いの差）、11 章の番号、付録 A のヘッダー、起動の終わりまでに main から `ntk_notification_install` を呼ぶ形（第 1 部 1.4、10 章）。受け手のハンドルと解除の型は iOS と同じ（MP2-24）。EditMode と JSON のテストの数は、`unity-native-plugin` の実物で数えてから申し送りに書く（第 1 部 8 章）。

**同じ名前は同じ意味（AP-5）、同じ型（MP2-24）**。2026-12-01 に、iOS と同じ名前で値・型・意味が違った宣言を iOS に合わせた（17.5）。いまは、macOS が iOS・Android・Windows と同じ名前で宣言するものは、宣言の種類（構造体か typedef か、不透明なハンドルか）、定数の値、typedef の型、関数とコールバックの戻り値の型が同じで、同じ接頭辞の列挙の同じ値は同じ名前（12.3 の `cross` が照らす。他の OS どうしが既に違うところは iOS に従う）。同じ名前の関数の振る舞いの約束も、受け口で揃えられるものは iOS に揃え、取り消す相手の違う `ntk_clipboard_cancel_load` は `ntk_clipboard_cancel_detection` に改名した（17.6）。ただし、すべてが揃ったのではない: `MacLibrary` が持つ入力の制限と、`check_foreground_change_async` の最初の確かめの値は OS で違い、下の「同じ名前で同じ意味だが、入力の制限が OS で違うもの」と表に書いた。C# は、名前が同じ列挙・定数・typedef を OS で共有してよい。

ただし、**関数の引数と構造体の欄は OS ごとに宣言する**（照合しない。v2 の Claude C-1、Android の AP-5・RP-5 と同じ）。C# は次を OS ごとに持つ（2026-12-01 の直しの後の状態）:

| 機能 | OS ごとに持つもの | macOS | iOS |
|---|---|---|---|
| Notification | trigger の構造体 `ntk_notification_trigger` の欄 | `kind`・`repeats`（`uint8_t`）・`seconds`・`calendar_fields`（`ntk_notification_calendar_fields`、曜日のビットあり）・年〜秒・`weekday` | `repeats`（`int32_t`）・`interval_seconds`・位置の欄。種類の値（`TIME_INTERVAL` 0・`CALENDAR` 1）は同じ。iOS の `LOCATION` 2 は macOS に無く、macOS の `IMMEDIATE` 3 は iOS に無い |
| Notification | `ntk_notification_action`・`ntk_notification_category` の欄 | `id`・`is_foreground`・`is_text_input`・`text_input_placeholder`。テキスト入力は action の欄 | `identifier`・`sf_symbol_name`・`options` のビット。テキスト入力は別の配列 `ntk_notification_text_input_action` |
| Notification | `ntk_notification_schedule_async` の引数 | `(content, trigger, ...)`。通知の id は content の id | `(identifier, content, trigger, ...)`。content の id は使わない |
| Notification | 許可の要求のビット | `ntk_notification_permission_options` の `NTK_NOTIFICATION_PERMISSION_*`（`ALERT` 1<<0・`SOUND` 1<<1・`BADGE` 1<<2・`PROVISIONAL` 1<<3・`PROVIDES_APP_SETTINGS` 1<<4） | `uint32_t` の `NTK_NOTIFICATION_AUTH_*`（`UNAuthorizationOptions` の値。`BADGE` 1<<0・`SOUND` 1<<1・`ALERT` 1<<2…）。**名前が違うので混ぜない**: 同じ 1 が macOS では `ALERT`、iOS では `BADGE` |
| Notification | 許可の完了のコールバック | `ntk_notification_bool_fn`（`has_permission`・`request_permission`） | `ntk_notification_permission_fn` |
| Notification | 許可の状態 `ntk_notification_authorization_status` の値 | 0〜3 は同じ。`UNSUPPORTED` 6（知らない状態） | 0〜3 は同じ。`EPHEMERAL` 4・`UNKNOWN` 5。**4・5 は macOS には来ない**（17.5 で macOS の `UNSUPPORTED` を 4 から 6 に） |
| Notification | 配信済みの削除の名前 | `ntk_notification_remove_delivered_async`・`ntk_notification_remove_all_delivered_async` | `ntk_notification_remove_async`・`ntk_notification_remove_all_async` |
| Notification | userInfo の値の型 | `_content_add_user_info` の文字列だけ（`MacLibrary` の `NotificationContent.userInfo` が `[String: String]`）。`_interaction_user_info_json` は同じ意味（印を除いた userInfo の JSON）で、値はすべて文字列 | `_content_set_user_info_json` で数・真偽・配列など。`_user_info_json` は日付・データも |
| Clipboard | 書き込みの内容 `ntk_clipboard_write_content` の欄 | 項目（`ntk_clipboard_item`）の配列、各項目は表現（`ntk_clipboard_representation`）の配列 | `kind`（`ntk_clipboard_content_kind`）と、種類ごとの欄 |
| Clipboard | `ntk_clipboard_representation` の欄 | `type`・`data`・`size` | `ut_type`・`data`・`data_size` |
| Clipboard | `copy_async`・`clear_async` の完了の型、選択肢 | `ntk_clipboard_change_count_fn`（書いた後の change count。`append_async` の `ntk_clipboard_ownership` に渡す）、選択肢は `ntk_clipboard_write_options` | `ntk_clipboard_done_fn`、選択肢は `ntk_clipboard_copy_options` |
| Clipboard | `append_async` の引数 | `(content, ownership, change_count_fn, ...)` | `(content, scope, done_fn, ...)` |
| Clipboard | `create_pasteboard_async` | `(const ntk_clipboard_create_request*, ntk_clipboard_scope_fn, ...)`。完了は種類と名前 | `(kind, name, ntk_clipboard_name_fn, ...)`。完了は名前 |
| Clipboard | `read_data_async` の完了の型 | `ntk_clipboard_bytes_fn` | `ntk_clipboard_data_fn` |
| Clipboard | 項目の型の読み取り | `ntk_clipboard_read_result_item_type_count`・`_item_type_at`、`ntk_clipboard_snapshot_item_type_count`・`_item_type_at`（iOS と同じ名前と引数。17.5 で `_type_count`・`_type_at` から改名） | 同じ名前のほかに、最初の項目の型を読む `ntk_clipboard_snapshot_type_count(snapshot)`・`_type_at`（macOS に無い） |
| Clipboard | 検出の取り消しと完了 | `detect_patterns_async`・`detect_values_async`・`detect_metadata_async` が `out_request_id` を出し、`ntk_clipboard_patterns_fn`・`ntk_clipboard_values_fn` は `request_id` を持つ。取り消しは `ntk_clipboard_cancel_detection`（17.6 で `ntk_clipboard_cancel_load` から改名） | 検出に ID は無い。`ntk_clipboard_cancel_load` は `ntk_clipboard_load_item_async` の読み込みを取り消す（macOS に同じ名前の関数は無い） |
| Clipboard | 検出のパターンのビット | iOS と同じ 11 の名前とビット（17.5 で macOS の名前と順を iOS に合わせた） | 同じ |
| Clipboard | 前面の変化の確かめ | 意味は同じ（前の確かめからの change count の変化。前面は見ない）。完了は `ntk_clipboard_bool_fn`。**その scope の最初の確かめは 1**（`MacLibrary` の `ClipboardChangeTracker` の決め。17.6: 揃えられない） | 完了は `ntk_clipboard_foreground_change_fn`。最初の確かめは 0 |
| Clipboard | 受け手の登録 | `ntk_clipboard_add_change_listener_async`（完了で開始の成否。MP2-8） | 同期の `ntk_clipboard_add_change_listener` と、監視の開始・停止 |
| Dialog | 要求と結果 | alert・開くパネル・保存のパネル。alert のボタンは `ntk_dialog_alert_button` の配列、`show_alert_async` は `help` を取る。結果は `_answer_kind` と `_button_index`（押したボタンの番号） | 6 つの種類の要求。結果の `ntk_dialog_result_button` はボタンの種類（`ntk_dialog_button`） |
| Share | 要求と結果 | `ntk_share_request` は除くサービスの題、名指しの `ntk_share_with_service_async`、結果は `_completed` と `_service_name` | `ntk_share_request` は件名・題・除く activity、結果は `_completed` と `_activity_type` |

Android・Windows とは、`Common.h` のほかは機能の関数・構造体を共有しない（Android 第 2 部 16 章）。同じ名前で引数が違うもの（`ntk_notification_content_create`、`ntk_notification_open_settings_async`、`ntk_clipboard_change_fn`）と戻り値が違うもの（`ntk_notification_interaction_notification_id` は Android では `int32_t`）は、iOS と Android が既に違い、macOS は iOS と同じ。Windows のエラーの番号は Windows だけの並び（`scripts/common/c_abi_error_numbers.json` の外）で、macOS は iOS・Android と同じ。

**同じ名前で同じ意味だが、入力の制限が OS で違うもの**（Codex v1 A-1。親の決め、2026-12-01）: 次は `MacLibrary` が持つ制限（または `MacLibrary` の category の制限に合わせた受け口の制限）で、iOS には無い。揃えるには `MacLibrary` を変える必要があり（監査表が失効する）、揃えずに残す。どれも macOS では `INVALID_PARAMETER` になるので、iOS で通る入力を共通の呼び出し側が渡すときはこの表で確かめる。公開ヘッダーの Doxygen にも書いた。

| 関数 | 入力 | macOS | iOS | 制限の出どころ |
|---|---|---|---|---|
| `ntk_notification_content_create` | 題（title）の空 | 入口で `INVALID_PARAMETER` | 受ける（`NONE`） | `MacLibrary` の `NotificationDispatchUseCases` の内容の検査（題 1〜128 文字）を入口で先に |
| `ntk_notification_show_async`・`_update_async`・`_schedule_async` | content の id の文字種と長さ（`update_async` では `identifier`） | `A-Z`・`a-z`・`0-9`・`-`・`_` の 1〜128 文字でなければ、完了で `INVALID_PARAMETER` | 空でなければ受ける | 同上（id の検査） |
| 同上 | 題の長さ | 129 文字以上は完了で `INVALID_PARAMETER` | 制限なし | 同上（題の検査） |
| 同上 | 本文の長さ | 1025 文字以上は完了で `INVALID_PARAMETER` | 制限なし | 同上（本文の検査） |
| `ntk_notification_content_set_category` | category の id の長さ | 65 文字以上は `INVALID_PARAMETER`（`NULL` と `""` は外す。iOS と同じ） | 制限なし | `MacLibrary` の `NotificationCategoryUseCases` の category の id（1〜64 文字）に合わせた受け口の検査 |
| `ntk_notification_remove_category_async` | id の長さ | 65 文字以上は入口で `INVALID_PARAMETER`（`""` は `NONE`。iOS と同じ） | 制限なし | 同上 |

## 17. レビュー v1 の指摘と直したこと

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Codex A-1 | A（致命的） | 書き込みの選択肢を `not_local_only` にし、`NULL` と 0 は local only（MP2-7、6.1、8.3、12.1） |
| Codex A-2 ＝ Claude A-1 | A | `ntk_clipboard_ownership` を足し、`append_async` は所有権だけを取る。Swift の口を `append(_:ownership:completion:)` に（MP2-7、6.1、8.1、付録 A、12.1） |
| Codex A-3 | A（致命的） | `ntk_dialog_icon` に 1.x の全項目、抑止の欄の有無と既定の題を分けた（6.2、付録 A） |
| Codex A-4 | A（致命的） | MP2-19: Dialog は `show` を呼び出し元で呼び、取り消しは `cancel(_:)` だけでライブラリの完了を待つ。`Common/Registry` に選び方を足し、iOS にも同じものを足す（5.2、5.3、5.6、7 章、12.1）。v2 で B（macOS だけの印の block）に変えた（17.1） |
| Codex A-5 ＝ Claude A-2 | A（致命的） | MP2-22（`isDelegateInstalled`）で通知の登録と OP-38 が入口で `NOT_INITIALIZED`。Clipboard の登録は `_async` にして開始の成否を完了で返す（MP2-8） |
| Codex A-6 | A（致命的） | MP2-20: 名指しの Share に表示元と受付の規則を持つ Swift の口を足す（7 章、8.1、9 章） |
| Codex A-7 | A | 型を `ntk_dialog_answer_kind`、読み取りを `ntk_dialog_result_answer_kind` に（8.2、付録 A）。2a で型と関数の名前の重なりを照らす |
| Codex A-8 | A（致命的） | MP2-21 と 6.3 の trigger の表。Swift の検査も強める（7 章） |
| Claude A-3 | A | MP2-12 を D-13 のとおり 0 に戻し、B を D-13 の決め直しとして並べた |
| Codex B-1 | B | 5.4 に 1 つの hub を 2 種類の C の受け手に分ける手順と種類ごとの保ち |
| Codex B-2 | B | 付録 A を照合できる完全な C のヘッダーにした（ガード、include、`extern "C"`、pack、定数）。12.3 に block と見出しの組の規則 |
| Codex B-3 | B | MP2-12 は 0 に。MP2-16 の (4) を基準の例外として 7 章に。見分けは MP2-23 |
| Codex B-4 | B | 7 章に完了の宣言・届く時点・約束の範囲。TM-1 で順を測る |
| Codex B-5 ＝ Claude B-4 | B | TM-1 を最初に置き、TB-0b・TB-5・TB-6・TB-7 を依存させた。手戻りを見積の外と明記 |
| Codex B-6 | B | 3.1・12.5・15.2 で Xcode 26.6（capi）と 26.3（smoke と interface）を分けた |
| Codex B-7 ＝ Claude B-5 | B | 6.3 に bundle の確かめの対象を列挙。ホストの無い試験のターゲット（12.1） |
| Codex B-8 ＝ Claude B-2 | B | MP2-24: 受け手とエラーの型を iOS と同じに。5.6 に繋ぎ |
| Codex B-9 | B | 6.1〜6.4 に `NULL`・空・未指定と読み取りの値の表 |
| Codex B-10 ＝ Claude B-6 | B | 6.1 に `detect_values` の全部の欄の形（1.x と同じ、`patterns` を含む） |
| Codex B-11 | B | 10 章に完了の行（CM-1〜CM-4）と読み取りの列。BH-04 と拒否の説明を直した。照合と意味の保証の分担を書いた |
| Claude B-1 | B | MP2-4 と 6.2: 開くパネルは D-5 の範囲（ファイルかフォルダーか、複数か）に戻し、0 の既定を「ファイルを 1 つ」に |
| Claude B-3 | B | MP2-23 |
| Claude B-7 | B | MP2-14: 名指しの要求を別の構造体に |
| Codex C-1 | C | `@c @implementation` に（3.1、5.1、12.3） |
| Codex C-2 | C | G2-5 を「確かめ直し」に書き換えた |
| Claude C-1 | C | MP2-17: install の前は入口の戻り値 |
| Claude C-2 | C | MP2-5 にヘルプの再入の約束 |
| Claude C-3 | C | 6.1 の `interval` 0 は既定、6.2 の抑止の欄 |
| Claude C-4 | C | 6.3 のバッジは 0 以上、負は `INVALID_PARAMETER` |
| Claude C-5 | C | 6.1 と 11.3 に件数 0 の写し |
| Claude C-6 | C | TB-0 の見積と完了の条件（7 章の末尾、13 章） |

### 17.1 レビュー v2 の指摘と直したこと（2026-11-30）

親の判定: どちらの A も致命的の定義（この Mac の私物を壊す・消す・漏らす・誤操作する、秘密が漏れる、基準を誤らせる）に当たらない。Codex が致命的とした A-1・A-2 は、未実装の設計の中でホストのアプリが止まる・落ちる道で、実際の誤りなのですべて直した。v3 のレビューは回さず、この版で決定とした。

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Codex A-1 | A | MP2-19: ライブラリの完了を待つ登録では、取り消しは `Registry` の状態を変えない（`cancelRequested` に進めず、削除も積まない）。完了と `release` は `complete` の `.active` の行の 1 つの道に残る（コピー元の 155・166・190・282 行を読んで決めた）。箱を結んでから ID を公開する。12.1 に完了中・並ぶ・ID を受け取ってすぐの取り消しの試験 |
| Codex A-2 | A | MP2-24・5.6・付録 A のヘッダーの注: 解除は `NULL` だけ何もしない。解除の後の再利用と種類違いは契約の外（iOS と同じ） |
| Claude A-1 | A | MP2-21・6.3: Swift の `isValid` は落ちる入力（NaN、繰り返しの 60 秒未満）だけ偽にし、今成功している Swift の呼び出しは変えない（K-9）。無限大・項目なしの calendar・範囲外・知らないビット・`schedule` の `IMMEDIATE` は C の入口だけ。iOS の `isValid` も calendar を拒まない（Codex の補足） |
| Codex B-1 ＝ Claude B-1 | B | MP2-19 を B に変えた: macOS の `Registry.swift` だけに印を付けた追加の block（明示の選び方、既定は今のまま）。iOS には触らない（D-1）。A にした場合の iOS の回帰の段取りも 7 章に書いて比べた |
| Codex B-2 ＝ Claude B-2 | B | 6.1 に Clipboard の受け手の登録の状態の表（入口で拒否・開始の失敗・成功・開始の前の解除・`done_fn` の中の解除ごとの `done_fn`・イベント・`release`・ハンドル）。ハンドルは解除まで有効で、成否によらず解除を 1 回。成功の `done_fn` では `release` しない。ヘッダーの注と 12.1 |
| Codex B-3 ＝ Claude C-2 | B | `schedule` の `IMMEDIATE` は C の入口で戻り値（AP-19）。6.3 の表と 12.1 を揃えた |
| Codex C-1 | C | 13 章の合計を行の和に合わせた（TA-1 を 1.5 日にし、TM 1.0・TA 2.0・TB 12.5・TC 0.5 で 16.0 日） |
| Claude C-1 | C | 16 章: 解除の型は同じだが、OS で違う宣言の一覧を添えた |
| Claude C-3 | C | 6.2: `icon` を渡して `kind` が 0 なら `INVALID_PARAMETER` |
| Claude C-4 | C | MP2-22: installer と共有する static の `Atomic` から読み、`shared` の初期化を main 以外で起こさない |
| Claude C-5 | C | MP2-20・7 章: 今の `shareViaService(content:serviceName:)` を deprecated にし、DocC に違いを書く |
| 付録の補足（Codex の重点確認） | - | TA-1 に、8.2（3 列、省略の名前）と 11 章（Swift の case が先）を明示に読む作業と自己テスト。読めない行を無視して通さない（12.3 にも） |

### 17.2 TM-1 の結果による決め直し（2026-11-30）

| 測り | 結果 | 決め直したこと |
|---|---|---|
| G2-1（権限が未決・拒否のときの `add`） | 26.6.2 で、どちらも即時・予約・更新の `add` が黙って成功し、予約は発火して配信済みに載った（許可のときと区別がつかない） | MP2-13 を iOS P2-10 の形に決めた（14 章の緩和策のとおり）: `show_async`・`update_async`・`schedule_async` は受け口が先に権限を確かめ、`authorized`・`provisional` でなければ `add` を呼ばずに `PERMISSION_DENIED`（10）で完了。Swift の口は変えない。6.3、11.2、12.1、14 章を直した。実装は TB-5・TB-6 |
| G2-4（MP2-10。削除の直後の予約を 20 回） | 20 回とも、削除の後の `add` の予約が残った | 変えない（推奨のまま） |
| MP2-21（落ちる trigger） | NaN・0・負と、繰り返しの 60 秒未満で例外で終わった。60 秒の繰り返し・0.001 秒・無限大・1e300 は落ちなかった | 変えない（6.3 の trigger の表の「落ちる」の 2 行のとおり） |
| G2-3（MP2-16 の (4)・MP2-23。category の読み直し） | 7 つの category を書いたとおりに読み直せた（OS が値を整えない） | 変えない（推奨のまま） |
| G2-2（Share の枠） | 名指しのサービスで枠を返した後のアラートは、サービスのアプリの下に隠れうるが壊れない | 変えない（推奨のまま。C の契約は同じ） |

### 17.3 TB-6 の実装で決めた細部（2026-11-30。親の決め）

| 細部 | 決めたこと | 書いた所 |
|---|---|---|
| `invalidCategory` の写し | TB-6 では仮の形（category の 2 つの完了の `invalidCategory` をすべて `STORAGE_FAILED`）だった。TB-0b（`isCategoryNotReadBack`）を入れて、真なら `STORAGE_FAILED`、偽なら `INVALID_PARAMETER` に置き換えた（TB-6 の Codex v1 C-1） | 6.3、11.2 |
| 入口の順 | bundle → `callback` の `NULL` → 入力。受け手の登録と OP-38 は最後に `NOT_INITIALIZED` | 6.3、付録 A.4 |
| 状態の失敗の値 | `NOT_DETERMINED`（0）。知らない状態は `UNSUPPORTED`（17.5 で 4 から 6 に） | 6.3、付録 A.4 |
| 識別子 | `remove_category_async` は 1〜64 文字。`cancel_scheduled_async`・`remove_delivered_async` は空を通す。`update_async` の `identifier` は Swift に渡すだけ（17.6 で、`remove_category_async` の空は `NONE`、`update_async` は `identifier` の通知を置き換える形に直した） | 6.3、付録 A.4 |
| 日時 | `_date_millis_at` は負と `int64_t` に入らない日時も -1（17.6 で iOS と同じ 0 に直した） | 6.3、付録 A.4 |
| hub への登録 | 2 つの帳簿のどちらの最初の挿入からも一度だけ。拒まれたらログだけ | 5.4 |
| コールドスタートの UI テスト | `VMGate` の印のファイルで通す | 12.2 |
| 設定の要求のイベント | 単体テストだけ | 12.2 |

### 17.4 TB-7 の実装で決めた細部（2026-11-30。親の決め）

| 細部 | 決めたこと | 書いた所 |
|---|---|---|
| 同時の 2 つ目 | `SHOW_FAILED` は受付の後の完了で返す | 6.4、11.4、付録 A.5 |
| サービスの名前 | `NULL` と空は入口で `INVALID_PARAMETER` | 6.4、付録 A.5 |
| 入口の順 | `callback` → サービスの名前 → 要求（項目 0 は読む前に `EMPTY_CONTENT`） | 6.4、付録 A.5 |

### 17.5 iOS と同じ名前の宣言を揃える（2026-12-01。利用者の決め）

AP-5（同じ名前は同じ意味）と MP2-24（同じ名前は OS で同じ型）に反していた宣言を、iOS に合わせた（リリースの前、main に入る前）。親が挙げた 4 つ（1〜4）と、ヘッダーと設計書を OS をまたいで総当たりで照らして見つけたもの（5〜11）。12.3 に `cross` の照らしを足し、同じことが起きれば照合で落ちる。作業の記録は `results/2026-11-30-macos-c-abi-stage2-working-notes.md` の 16 章。

| # | 宣言 | 前 | 後 | 理由 | 書いた所 |
|---|---|---|---|---|---|
| 1 | `NTK_NOTIFICATION_TRIGGER_*` | `IMMEDIATE` 0・`TIME_INTERVAL` 1・`CALENDAR` 2 | `TIME_INTERVAL` 0・`CALENDAR` 1・`IMMEDIATE` 3 | iOS は `TIME_INTERVAL` 0・`CALENDAR` 1・`LOCATION` 2。`IMMEDIATE` は iOS の値と重ならない 3。0 で埋めた trigger は秒数 0 の `TIME_INTERVAL` で入口の `INVALID_PARAMETER`（show・update・schedule）。`NULL` は show・update で `IMMEDIATE`、schedule で `INVALID_PARAMETER`（変えない） | MP2-21、6.3、12.1、付録 A.4 |
| 2 | `ntk_notification_authorization_status`・`ntk_notification_trigger_kind`・`ntk_clipboard_scope_kind`・`ntk_share_item_kind` | `uint32_t` | `int32_t` | iOS と同じ型。列挙は `typedef int32_t`（Windows 1.1・Android 第 1 部 1.1 の名前の規則） | 付録 A |
| 2' | macOS だけの列挙 `ntk_clipboard_access_behavior`・`ntk_dialog_style`・`ntk_dialog_icon_kind`・`ntk_dialog_icon_rendering`・`ntk_dialog_icon_weight`・`ntk_dialog_icon_scale`・`ntk_dialog_choose`・`ntk_dialog_answer_kind` | `uint32_t` | `int32_t` | 同じ規則（列挙は `int32_t`。ビットの組 `ntk_clipboard_patterns`・`ntk_clipboard_metadata_types`・`ntk_notification_permission_options`・`ntk_notification_calendar_fields` は iOS と同じく `uint32_t` のまま）。1 つのヘッダーに符号の違う列挙を混ぜない | 付録 A |
| 2'' | 0 が値になる読み取りの `NULL` | `ntk_clipboard_change_scope_kind`・`ntk_dialog_result_answer_kind` が `UINT32_MAX` | -1 | iOS の決まり（iOS P2-29） | 6.1、6.2、付録 A |
| 3 | `ntk_dialog_button` | alert のボタンの構造体 | `ntk_dialog_alert_button` | iOS・Android の `ntk_dialog_button` はボタンの種類の列挙（`typedef int32_t`）。Windows の部品の名前（`ntk_dialog_alert_icon` など）に倣い `alert_` を付けた（Windows の `ntk_dialog_alert_buttons` はボタンの組の列挙で、単数と複数で別の名前） | 6.2、付録 A.3 |
| 4 | `ntk_dialog_result_button` | 押したボタンの番号 | `ntk_dialog_result_button_index` | iOS・Android の同じ名前はボタンの種類を返す。`_button_title` と対になる名前 | 6.2、8.2、付録 A.3 |
| 5 | `ntk_clipboard_content` | 書き込みの内容の構造体 | `ntk_clipboard_write_content` | Android の `ntk_clipboard_content` は読んだ内容の不透明なハンドル（種類も意味も違う）。iOS の書き込みの内容と同じ名前（欄は OS ごと。16 章） | 6.1、付録 A.2 |
| 6 | `NTK_CLIPBOARD_PATTERN_*` | `LINKS` 1<<3・`PHONE_NUMBERS` 1<<4・`EMAIL_ADDRESSES` 1<<5・…・`SHIPMENT_TRACKING_NUMBERS` 1<<8・`FLIGHT_NUMBERS` 1<<9・`MONEY_AMOUNTS` 1<<10 | iOS と同じ名前とビット（`LINK` 1<<3・`EMAIL_ADDRESS` 1<<4・`PHONE_NUMBER` 1<<5・`POSTAL_ADDRESS` 1<<6・`CALENDAR_EVENT` 1<<7・`FLIGHT_NUMBER` 1<<8・`MONEY_AMOUNT` 1<<9・`SHIPMENT_TRACKING_NUMBER` 1<<10） | 同じ typedef `ntk_clipboard_patterns` で、1<<4 が iOS では電子メール、macOS では電話番号だった | 6.1、付録 A.2 |
| 7 | `NTK_NOTIFICATION_STATUS_UNSUPPORTED` | 4 | 6 | 同じ typedef で、4 は iOS の `EPHEMERAL`（5 は `UNKNOWN`） | 6.3、17.3、付録 A.4 |
| 8 | `NTK_DIALOG_ANSWER_OPEN_PANEL`・`_SAVE_PANEL` | 1・2 | 2・3 | Android の `NTK_DIALOG_ANSWER_*` で 1 は `DISMISSED`（`BUTTON` 0 は同じ名前で同じ意味） | 6.2、付録 A.3 |
| 9 | `ntk_clipboard_snapshot_type_count`・`_type_at` | 項目 `item` の型（引数に `item`） | `ntk_clipboard_snapshot_item_type_count`・`_item_type_at` | iOS の `_type_count`・`_type_at` は最初の項目の型（引数に `item` が無い）。iOS の `_item_type_*` と同じ名前・引数・意味 | 8.2、付録 A.2 |
| 9' | `ntk_clipboard_read_result_type_count`・`_type_at` | 同上 | `ntk_clipboard_read_result_item_type_count`・`_item_type_at` | iOS と同じ名前。9 と揃える | 8.2、付録 A.2 |
| 10 | `ntk_notification_interaction_is_launch`・`ntk_share_result_completed` の戻り値、`ntk_dialog_result_suppression_checked` の戻り値、`ntk_notification_bool_fn`・`ntk_clipboard_bool_fn` の値 | `int` | `int32_t` | 真偽値は `int32_t`（iOS と共通の規則。前の 2 つは iOS と同じ名前） | 付録 A |
| 11 | 第 1 部 1.4 の `ntk_notification_error_t` | `_t` 付き | `ntk_notification_error` | ヘッダーと同じ名前 | 第 1 部 1.4 |

合わせて直したこと（`unity-native-plugin` の問いの 4・5）: 16 章に OS ごとに持つ宣言の表を足した。6.3 の bundle の確かめの範囲から、戻り値の無い `ntk_notification_listener_remove`（OP-41）を外した。`ntk_dialog_result_suppression_checked` と `_path_count` の `NULL` のときの値（0）をヘッダーの Doxygen に書いた。

直さず 16 章に書いたもの（同じ名前で、引数・欄が OS で違う。名前の意味は同じ）: `schedule_async` の引数、許可のビット（名前が違う）、`copy_async`・`clear_async`・`append_async` の完了の型と引数、`create_pasteboard_async`。振る舞いの約束が違ったものは 17.6 で揃えた。

### 17.6 同じ名前の関数の振る舞いの約束を揃える（2026-12-01。親の決め）

17.5 の後に、同じ名前・同じ宣言で振る舞いの約束が iOS と違ったものを、AP-5 に従って iOS に合わせた。Codex のレビュー v1 の A-1 で、入力の約束の違いが残っていると分かった: `set_category("")` は iOS に揃え、`MacLibrary` が持つ入力の制限（題の空と長さ、id の文字種と長さ、本文の長さ、category の id の 65 文字以上）は揃えずに、16 章の「入力の制限が OS で違うもの」の表とヘッダーに書いた。揃えられなかった 2 つのうち `ntk_clipboard_cancel_load` は、親の決めで `ntk_clipboard_cancel_detection` に改名した（同じ名前で取り消す相手が違うため）。`check_foreground_change_async` の最初の確かめの値は `MacLibrary` を変えないと揃えられないので、16 章の違いに残し、段階 3 に申し送る。受け口の中で揃え、`MacLibrary` は変えていない。照合は関数の引数を照らさない（親の決め。12.3）。

| 関数 | 前 | 後 | どこで |
|---|---|---|---|
| `ntk_notification_list_date_millis_at` | 予約・範囲外・`NULL`・1970 年より前・`int64_t` に入らない日時で -1 | 予約・範囲外・`NULL`・`int64_t` に入らない日時で 0。1970 年より前は負（iOS と同じ） | 受け口の `millis(of:)`・一覧の写し・読み取り |
| `ntk_notification_content_set_badge` | 負は `INVALID_PARAMETER` | -1 は「設定しない」（前の値を取り消し、バッジを変えない）。-2 以下は `INVALID_PARAMETER` | ビルダー |
| `ntk_notification_remove_category_async` | `""` は入口で `INVALID_PARAMETER` | `""` はライブラリに渡さず、何も消さずに完了で `NONE`（bundle と callback の確かめは先）。65 文字以上は今のまま `INVALID_PARAMETER` | 受け口 |
| `ntk_notification_update_async` | `identifier` は渡すだけで、置き換えは content の id | `identifier` の通知を置き換える（無ければ足す）。content の id は使わない。受け口が content の id を `identifier` にして `MacLibrary` の `update` に渡す | 受け口 |
| `ntk_notification_interaction_user_info_json` | 説明は「文字列の値だけ」 | 説明を iOS と同じ意味（印を除いた userInfo の JSON）に。macOS のライブラリは文字列の値だけを書くので、ライブラリの通知で落ちる値は無い。iOS と同じ型の値（数・日付・データ）を持たせるには `MacLibrary` の `NotificationContent.userInfo`（`[String: String]`）を変える必要があり、しない | ヘッダーの説明 |
| `ntk_clipboard_check_foreground_change_async` | 説明は「背景にいる間に変わったか」 | 説明を実際の意味（前の確かめからの change count の変化。前面は見ない。iOS と同じ）に直した。**揃えられない**: scope の最初の確かめは macOS 1、iOS 0。決めているのは `MacLibrary` の `ClipboardChangeTracker.hasChanged`（変化の監視と共有）で、受け口からは「最初」を見分けられない | ヘッダーの説明 |
| `ntk_notification_content_set_category` | `""` は `INVALID_PARAMETER` | `NULL` と同じく category を外して `NONE`（iOS と同じ。Codex v1 A-1）。65 文字以上は macOS の制限として残す（16 章の入力の制限の表） | ビルダー |
| `ntk_clipboard_cancel_load` | 検出を取り消す | **`ntk_clipboard_cancel_detection` に改名**（親の決め）。iOS の同じ名前は `ntk_clipboard_load_item_async` の読み込みを取り消し、macOS にはその関数が無いので、名前を分けた。名前は他の OS の `ntk_<機能>_cancel_<相手>`（Android の `ntk_notification_cancel_permission_request`・`ntk_share_cancel_selection`、Windows の `ntk_clipboard_cancel_request`）に倣う。宣言（`uint64_t request_id` を取り `ntk_clipboard_error` を返す）と振る舞いは変えない | ヘッダー・受け口・8.1・8.2・16 章・付録 A |

## 付録 A. 公開ヘッダーの宣言

2a の照合が読む形（各 block が 1 つのヘッダー。Doxygen の文は 2b でヘッダーに足し、照合はコメントを除いて比べる）。各構造体は `uint32_t struct_size; uint32_t reserved0;` で始め、8 バイトの配置。

### A.1 `NativeToolkitC/Common.h`

```c
#ifndef NATIVETOOLKITC_COMMON_H
#define NATIVETOOLKITC_COMMON_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#if defined(_MSC_VER)
#define NTK_CALL __cdecl
#else
#define NTK_CALL
#endif

#define NTK_VERSION_MAJOR 2
#define NTK_VERSION_MINOR 0
#define NTK_VERSION_PATCH 0
#define NTK_VERSION 0x020000

typedef void (NTK_CALL *ntk_release_fn)(void* user_data);

uint32_t NTK_CALL ntk_version(void);
uint32_t NTK_CALL ntk_last_system_code(void);

typedef struct ntk_string ntk_string;
const char* NTK_CALL ntk_string_data(const ntk_string* s);
size_t      NTK_CALL ntk_string_size(const ntk_string* s);
void        NTK_CALL ntk_string_free(ntk_string* s);

typedef struct ntk_bytes ntk_bytes;
const uint8_t* NTK_CALL ntk_bytes_data(const ntk_bytes* b);
size_t         NTK_CALL ntk_bytes_size(const ntk_bytes* b);
void           NTK_CALL ntk_bytes_free(ntk_bytes* b);

typedef struct ntk_string_list ntk_string_list;
size_t      NTK_CALL ntk_string_list_count(const ntk_string_list* list);
const char* NTK_CALL ntk_string_list_at(const ntk_string_list* list, size_t index, size_t* out_size);
void        NTK_CALL ntk_string_list_free(ntk_string_list* list);

#ifdef __cplusplus
}
#endif
#endif
```

### A.2 `NativeToolkitC/Clipboard.h`

```c
#ifndef NATIVETOOLKITC_CLIPBOARD_H
#define NATIVETOOLKITC_CLIPBOARD_H

#if defined(__has_include) && __has_include(<MacLibraryCApi/NativeToolkitC/Common.h>)
#include <MacLibraryCApi/NativeToolkitC/Common.h>
#else
#include "Common.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef int32_t ntk_clipboard_error;
enum {
    NTK_CLIPBOARD_ERROR_NONE = 0,
    NTK_CLIPBOARD_ERROR_INVALID_PARAMETER = 1,
    NTK_CLIPBOARD_ERROR_NOT_INITIALIZED = 2,
    NTK_CLIPBOARD_ERROR_NOT_SUPPORTED = 3,
    NTK_CLIPBOARD_ERROR_UNKNOWN = 4,
    NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY = 5,
    NTK_CLIPBOARD_ERROR_EMPTY_CONTENT = 6,
    NTK_CLIPBOARD_ERROR_EMPTY_ITEMS = 7,
    NTK_CLIPBOARD_ERROR_INVALID_URI = 8,
    NTK_CLIPBOARD_ERROR_UNAVAILABLE = 9,
    NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED = 10,
    NTK_CLIPBOARD_ERROR_SECURITY = 11,
    NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS = 12,
    NTK_CLIPBOARD_ERROR_INVALID_TYPE = 13,
    NTK_CLIPBOARD_ERROR_INVALID_NAME = 14,
    NTK_CLIPBOARD_ERROR_INVALID_COLOR = 15,
    NTK_CLIPBOARD_ERROR_INVALID_IMAGE_DATA = 16,
    NTK_CLIPBOARD_ERROR_INVALID_EXPIRATION = 17,
    NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE = 18,
    NTK_CLIPBOARD_ERROR_FILE_NOT_FOUND = 19,
    NTK_CLIPBOARD_ERROR_IMAGE_LOAD_FAILED = 20,
    NTK_CLIPBOARD_ERROR_IMAGE_ENCODE_FAILED = 21,
    NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL = 22,
    NTK_CLIPBOARD_ERROR_NO_MATCHING_ITEM = 23,
    NTK_CLIPBOARD_ERROR_LOAD_FAILED = 24,
    NTK_CLIPBOARD_ERROR_UNEXPECTED_TYPE = 25,
    NTK_CLIPBOARD_ERROR_FILE_COPY_FAILED = 26,
    NTK_CLIPBOARD_ERROR_CANCELED = 27,
    NTK_CLIPBOARD_ERROR_TIMED_OUT = 28,
    NTK_CLIPBOARD_ERROR_DETECTION_FAILED = 29,
    NTK_CLIPBOARD_ERROR_WRITE_REJECTED = 30,
    NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST = 31
};

typedef int32_t ntk_clipboard_scope_kind;
enum {
    NTK_CLIPBOARD_SCOPE_GENERAL = 0,
    NTK_CLIPBOARD_SCOPE_NAMED = 1,
    NTK_CLIPBOARD_SCOPE_UNIQUE = 2
};

typedef uint32_t ntk_clipboard_patterns;
enum {
    NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL = 1u << 0,
    NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH = 1u << 1,
    NTK_CLIPBOARD_PATTERN_NUMBER = 1u << 2,
    NTK_CLIPBOARD_PATTERN_LINK = 1u << 3,
    NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS = 1u << 4,
    NTK_CLIPBOARD_PATTERN_PHONE_NUMBER = 1u << 5,
    NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS = 1u << 6,
    NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT = 1u << 7,
    NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER = 1u << 8,
    NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT = 1u << 9,
    NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER = 1u << 10
};

typedef uint32_t ntk_clipboard_metadata_types;
enum {
    NTK_CLIPBOARD_METADATA_CONTENT_TYPE = 1u << 0
};

typedef int32_t ntk_clipboard_access_behavior;
enum {
    NTK_CLIPBOARD_ACCESS_DEFAULT = 0,
    NTK_CLIPBOARD_ACCESS_ASK = 1,
    NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW = 2,
    NTK_CLIPBOARD_ACCESS_ALWAYS_DENY = 3,
    NTK_CLIPBOARD_ACCESS_UNAVAILABLE = 4
};

typedef struct ntk_clipboard_read_result ntk_clipboard_read_result;
typedef struct ntk_clipboard_snapshot ntk_clipboard_snapshot;
typedef struct ntk_clipboard_change ntk_clipboard_change;
typedef struct ntk_clipboard_listener ntk_clipboard_listener;

#pragma pack(push, 8)
typedef struct ntk_clipboard_scope {
    uint32_t struct_size;
    uint32_t reserved0;
    ntk_clipboard_scope_kind kind;
    uint32_t reserved1;
    const char* name;
} ntk_clipboard_scope;

typedef struct ntk_clipboard_representation {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* type;
    const uint8_t* data;
    size_t size;
} ntk_clipboard_representation;

typedef struct ntk_clipboard_item {
    uint32_t struct_size;
    uint32_t reserved0;
    const ntk_clipboard_representation* representations;
    size_t representation_count;
} ntk_clipboard_item;

typedef struct ntk_clipboard_write_content {
    uint32_t struct_size;
    uint32_t reserved0;
    const ntk_clipboard_item* items;
    size_t item_count;
} ntk_clipboard_write_content;

typedef struct ntk_clipboard_write_options {
    uint32_t struct_size;
    uint32_t reserved0;
    uint8_t not_local_only;
    uint8_t reserved1[7];
} ntk_clipboard_write_options;

typedef struct ntk_clipboard_ownership {
    uint32_t struct_size;
    uint32_t reserved0;
    const ntk_clipboard_scope* scope;
    int64_t change_count;
} ntk_clipboard_ownership;

typedef struct ntk_clipboard_create_request {
    uint32_t struct_size;
    uint32_t reserved0;
    ntk_clipboard_scope_kind kind;
    uint32_t reserved1;
    const char* name;
} ntk_clipboard_create_request;
#pragma pack(pop)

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
typedef void (NTK_CALL *ntk_clipboard_bool_fn)(void* user_data, ntk_clipboard_error error, uint32_t system_code, int32_t changed);
typedef void (NTK_CALL *ntk_clipboard_change_fn)(void* user_data, ntk_clipboard_change* change);

ntk_clipboard_error NTK_CALL ntk_clipboard_copy_async(const ntk_clipboard_write_content* content, const ntk_clipboard_write_options* options, const ntk_clipboard_scope* scope, ntk_clipboard_change_count_fn callback, void* user_data, ntk_release_fn release);
ntk_clipboard_error NTK_CALL ntk_clipboard_append_async(const ntk_clipboard_write_content* content, const ntk_clipboard_ownership* ownership, ntk_clipboard_change_count_fn callback, void* user_data, ntk_release_fn release);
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
ntk_clipboard_error NTK_CALL ntk_clipboard_cancel_detection(uint64_t request_id);
/* done is called once for an accepted registration, before the first event; release comes after done on a
   failure, after the removal on a success. *out_listener stays valid until ntk_clipboard_listener_remove,
   which must be called once for every non-NULL *out_listener. */
ntk_clipboard_error NTK_CALL ntk_clipboard_add_change_listener_async(const ntk_clipboard_scope* scope, double interval_seconds, ntk_clipboard_change_fn callback, ntk_clipboard_done_fn done, void* user_data, ntk_release_fn release, ntk_clipboard_listener** out_listener);
/* NULL does nothing. Using a listener again after its removal, or removing a listener of another kind,
   is outside the contract. */
void                NTK_CALL ntk_clipboard_listener_remove(ntk_clipboard_listener* listener);

int64_t        NTK_CALL ntk_clipboard_read_result_change_count(const ntk_clipboard_read_result* result);
size_t         NTK_CALL ntk_clipboard_read_result_item_count(const ntk_clipboard_read_result* result);
size_t         NTK_CALL ntk_clipboard_read_result_item_type_count(const ntk_clipboard_read_result* result, size_t item);
const char*    NTK_CALL ntk_clipboard_read_result_item_type_at(const ntk_clipboard_read_result* result, size_t item, size_t index, size_t* out_size);
const uint8_t* NTK_CALL ntk_clipboard_read_result_data(const ntk_clipboard_read_result* result, size_t item, const char* type, size_t* out_size);
void           NTK_CALL ntk_clipboard_read_result_free(ntk_clipboard_read_result* result);
int64_t        NTK_CALL ntk_clipboard_snapshot_change_count(const ntk_clipboard_snapshot* snapshot);
size_t         NTK_CALL ntk_clipboard_snapshot_item_count(const ntk_clipboard_snapshot* snapshot);
size_t         NTK_CALL ntk_clipboard_snapshot_item_type_count(const ntk_clipboard_snapshot* snapshot, size_t item);
const char*    NTK_CALL ntk_clipboard_snapshot_item_type_at(const ntk_clipboard_snapshot* snapshot, size_t item, size_t index, size_t* out_size);
size_t         NTK_CALL ntk_clipboard_snapshot_matching_count(const ntk_clipboard_snapshot* snapshot);
int64_t        NTK_CALL ntk_clipboard_snapshot_matching_at(const ntk_clipboard_snapshot* snapshot, size_t index);
void           NTK_CALL ntk_clipboard_snapshot_free(ntk_clipboard_snapshot* snapshot);
/* -1 for NULL and for a handle of another type (0 is GENERAL). */
ntk_clipboard_scope_kind NTK_CALL ntk_clipboard_change_scope_kind(const ntk_clipboard_change* change);
const char*    NTK_CALL ntk_clipboard_change_scope_name(const ntk_clipboard_change* change, size_t* out_size);
int64_t        NTK_CALL ntk_clipboard_change_count(const ntk_clipboard_change* change);
void           NTK_CALL ntk_clipboard_change_free(ntk_clipboard_change* change);

#ifdef __cplusplus
}
#endif
#endif
```

### A.3 `NativeToolkitC/Dialog.h`

```c
#ifndef NATIVETOOLKITC_DIALOG_H
#define NATIVETOOLKITC_DIALOG_H

#if defined(__has_include) && __has_include(<MacLibraryCApi/NativeToolkitC/Common.h>)
#include <MacLibraryCApi/NativeToolkitC/Common.h>
#else
#include "Common.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef int32_t ntk_dialog_error;
enum {
    NTK_DIALOG_ERROR_NONE = 0,
    NTK_DIALOG_ERROR_INVALID_PARAMETER = 1,
    NTK_DIALOG_ERROR_NOT_INITIALIZED = 2,
    NTK_DIALOG_ERROR_NOT_SUPPORTED = 3,
    NTK_DIALOG_ERROR_UNKNOWN = 4,
    NTK_DIALOG_ERROR_OUT_OF_MEMORY = 5,
    NTK_DIALOG_ERROR_CANCELED = 6,
    NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM = 7,
    NTK_DIALOG_ERROR_NOT_FOREGROUND = 8,
    NTK_DIALOG_ERROR_HOST_START_FAILED = 9,
    NTK_DIALOG_ERROR_SHOW_FAILED = 10
};

typedef int32_t ntk_dialog_style;
enum {
    NTK_DIALOG_STYLE_INFORMATIONAL = 0,
    NTK_DIALOG_STYLE_WARNING = 1,
    NTK_DIALOG_STYLE_CRITICAL = 2
};

typedef int32_t ntk_dialog_icon_kind;
enum {
    NTK_DIALOG_ICON_SYSTEM_SYMBOL = 1,
    NTK_DIALOG_ICON_FILE_PATH = 2,
    NTK_DIALOG_ICON_NAMED_IMAGE = 3,
    NTK_DIALOG_ICON_APP_ICON = 4,
    NTK_DIALOG_ICON_SYSTEM_IMAGE = 5
};

typedef int32_t ntk_dialog_icon_rendering;
enum {
    NTK_DIALOG_ICON_RENDERING_DEFAULT = 0,
    NTK_DIALOG_ICON_RENDERING_MONOCHROME = 1,
    NTK_DIALOG_ICON_RENDERING_HIERARCHICAL = 2,
    NTK_DIALOG_ICON_RENDERING_PALETTE = 3,
    NTK_DIALOG_ICON_RENDERING_MULTICOLOR = 4
};

typedef int32_t ntk_dialog_icon_weight;
enum {
    NTK_DIALOG_ICON_WEIGHT_DEFAULT = 0,
    NTK_DIALOG_ICON_WEIGHT_ULTRALIGHT = 1,
    NTK_DIALOG_ICON_WEIGHT_THIN = 2,
    NTK_DIALOG_ICON_WEIGHT_LIGHT = 3,
    NTK_DIALOG_ICON_WEIGHT_REGULAR = 4,
    NTK_DIALOG_ICON_WEIGHT_MEDIUM = 5,
    NTK_DIALOG_ICON_WEIGHT_SEMIBOLD = 6,
    NTK_DIALOG_ICON_WEIGHT_BOLD = 7,
    NTK_DIALOG_ICON_WEIGHT_HEAVY = 8,
    NTK_DIALOG_ICON_WEIGHT_BLACK = 9
};

typedef int32_t ntk_dialog_icon_scale;
enum {
    NTK_DIALOG_ICON_SCALE_DEFAULT = 0,
    NTK_DIALOG_ICON_SCALE_SMALL = 1,
    NTK_DIALOG_ICON_SCALE_MEDIUM = 2,
    NTK_DIALOG_ICON_SCALE_LARGE = 3
};

typedef int32_t ntk_dialog_choose;
enum {
    NTK_DIALOG_CHOOSE_FILES = 0,
    NTK_DIALOG_CHOOSE_DIRECTORIES = 1
};

typedef int32_t ntk_dialog_answer_kind;
enum {
    NTK_DIALOG_ANSWER_BUTTON = 0,
    NTK_DIALOG_ANSWER_OPEN_PANEL = 2,
    NTK_DIALOG_ANSWER_SAVE_PANEL = 3
};

typedef struct ntk_dialog_result ntk_dialog_result;

#pragma pack(push, 8)
typedef struct ntk_dialog_alert_button {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* title;
    const char* key_equivalent;
    uint8_t is_default;
    uint8_t reserved1[7];
} ntk_dialog_alert_button;

typedef struct ntk_dialog_icon {
    uint32_t struct_size;
    uint32_t reserved0;
    ntk_dialog_icon_kind kind;
    ntk_dialog_icon_rendering rendering_mode;
    const char* value;
    const char* const* colors;
    size_t color_count;
    double point_size;
    ntk_dialog_icon_weight weight;
    ntk_dialog_icon_scale scale;
} ntk_dialog_icon;

/* title NULL is passed as empty (the library completes with INVALID_PARAMETER for an empty title);
   suppression_title without the checkbox (show_suppression 0) is INVALID_PARAMETER at the entry. */
typedef struct ntk_dialog_alert_request {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* title;
    const char* message;
    ntk_dialog_style style;
    uint8_t show_suppression;
    uint8_t reserved1[3];
    const ntk_dialog_alert_button* buttons;
    size_t button_count;
    const ntk_dialog_icon* icon;
    const char* suppression_title;
} ntk_dialog_alert_request;

/* directory NULL is the default and "" is INVALID_PARAMETER at the entry (the save panel too). */
typedef struct ntk_dialog_open_panel_request {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* title;
    const char* message;
    ntk_dialog_choose choose;
    uint8_t allows_multiple;
    uint8_t reserved1[3];
    const char* const* allowed_types;
    size_t allowed_type_count;
    const char* directory;
} ntk_dialog_open_panel_request;

typedef struct ntk_dialog_save_panel_request {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* title;
    const char* message;
    const char* name_field;
    const char* const* allowed_types;
    size_t allowed_type_count;
    const char* directory;
} ntk_dialog_save_panel_request;
#pragma pack(pop)

typedef void (NTK_CALL *ntk_dialog_result_fn)(void* user_data, uint64_t request_id, ntk_dialog_error error, uint32_t system_code, ntk_dialog_result* result);
typedef void (NTK_CALL *ntk_dialog_help_fn)(void* user_data, uint64_t request_id);

ntk_dialog_error NTK_CALL ntk_dialog_show_alert_async(const ntk_dialog_alert_request* request, ntk_dialog_help_fn help, ntk_dialog_result_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_dialog_error NTK_CALL ntk_dialog_show_open_panel_async(const ntk_dialog_open_panel_request* request, ntk_dialog_result_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_dialog_error NTK_CALL ntk_dialog_show_save_panel_async(const ntk_dialog_save_panel_request* request, ntk_dialog_result_fn callback, void* user_data, ntk_release_fn release, uint64_t* out_request_id);
ntk_dialog_error NTK_CALL ntk_dialog_cancel(uint64_t request_id);

/* -1 for NULL and for a handle of another type (0 is BUTTON). */
ntk_dialog_answer_kind NTK_CALL ntk_dialog_result_answer_kind(const ntk_dialog_result* result);
/* The index of the button pressed, from 0; -1 when the result is not of a button, and for NULL. */
int32_t     NTK_CALL ntk_dialog_result_button_index(const ntk_dialog_result* result);
const char* NTK_CALL ntk_dialog_result_button_title(const ntk_dialog_result* result, size_t* out_size);
/* 0 when the result is not of a button, and for NULL. */
int32_t     NTK_CALL ntk_dialog_result_suppression_checked(const ntk_dialog_result* result);
/* 0 when the result is not of an open panel, and for NULL. */
size_t      NTK_CALL ntk_dialog_result_path_count(const ntk_dialog_result* result);
const char* NTK_CALL ntk_dialog_result_path_at(const ntk_dialog_result* result, size_t index, size_t* out_size);
const char* NTK_CALL ntk_dialog_result_directory(const ntk_dialog_result* result, size_t* out_size);
const char* NTK_CALL ntk_dialog_result_save_path(const ntk_dialog_result* result, size_t* out_size);
void        NTK_CALL ntk_dialog_result_free(ntk_dialog_result* result);

#ifdef __cplusplus
}
#endif
#endif
```

### A.4 `NativeToolkitC/Notification.h`

```c
#ifndef NATIVETOOLKITC_NOTIFICATION_H
#define NATIVETOOLKITC_NOTIFICATION_H

#if defined(__has_include) && __has_include(<MacLibraryCApi/NativeToolkitC/Common.h>)
#include <MacLibraryCApi/NativeToolkitC/Common.h>
#else
#include "Common.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef int32_t ntk_notification_error;
enum {
    NTK_NOTIFICATION_ERROR_NONE = 0,
    NTK_NOTIFICATION_ERROR_INVALID_PARAMETER = 1,
    NTK_NOTIFICATION_ERROR_NOT_INITIALIZED = 2,
    NTK_NOTIFICATION_ERROR_NOT_SUPPORTED = 3,
    NTK_NOTIFICATION_ERROR_UNKNOWN = 4,
    NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY = 5,
    NTK_NOTIFICATION_ERROR_CANCELED = 6,
    NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM = 7,
    NTK_NOTIFICATION_ERROR_NOT_FOREGROUND = 8,
    NTK_NOTIFICATION_ERROR_HOST_START_FAILED = 9,
    NTK_NOTIFICATION_ERROR_PERMISSION_DENIED = 10,
    NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED = 11,
    NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND = 12,
    NTK_NOTIFICATION_ERROR_STORAGE_FAILED = 13,
    NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED = 14,
    NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED = 15,
    NTK_NOTIFICATION_ERROR_WRONG_THREAD = 16,
    NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED = 17,
    NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED = 18,
    NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED = 19,
    NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED = 20
};

typedef int32_t ntk_notification_authorization_status;
enum {
    NTK_NOTIFICATION_STATUS_NOT_DETERMINED = 0,
    NTK_NOTIFICATION_STATUS_DENIED = 1,
    NTK_NOTIFICATION_STATUS_AUTHORIZED = 2,
    NTK_NOTIFICATION_STATUS_PROVISIONAL = 3,
    NTK_NOTIFICATION_STATUS_UNSUPPORTED = 6
};

typedef uint32_t ntk_notification_permission_options;
enum {
    NTK_NOTIFICATION_PERMISSION_ALERT = 1u << 0,
    NTK_NOTIFICATION_PERMISSION_SOUND = 1u << 1,
    NTK_NOTIFICATION_PERMISSION_BADGE = 1u << 2,
    NTK_NOTIFICATION_PERMISSION_PROVISIONAL = 1u << 3,
    NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS = 1u << 4
};

typedef int32_t ntk_notification_trigger_kind;
enum {
    NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL = 0,
    NTK_NOTIFICATION_TRIGGER_CALENDAR = 1,
    NTK_NOTIFICATION_TRIGGER_IMMEDIATE = 3
};

typedef uint32_t ntk_notification_calendar_fields;
enum {
    NTK_NOTIFICATION_CALENDAR_YEAR = 1u << 0,
    NTK_NOTIFICATION_CALENDAR_MONTH = 1u << 1,
    NTK_NOTIFICATION_CALENDAR_DAY = 1u << 2,
    NTK_NOTIFICATION_CALENDAR_HOUR = 1u << 3,
    NTK_NOTIFICATION_CALENDAR_MINUTE = 1u << 4,
    NTK_NOTIFICATION_CALENDAR_SECOND = 1u << 5,
    NTK_NOTIFICATION_CALENDAR_WEEKDAY = 1u << 6
};

typedef struct ntk_notification_content ntk_notification_content;
typedef struct ntk_notification_list ntk_notification_list;
typedef struct ntk_notification_interaction ntk_notification_interaction;
typedef struct ntk_notification_settings_request ntk_notification_settings_request;
typedef struct ntk_notification_listener ntk_notification_listener;

#pragma pack(push, 8)
/* The year of a calendar trigger has no range. A NULL trigger is IMMEDIATE; a zero-filled one is TIME_INTERVAL with
   0 seconds, so INVALID_PARAMETER (0 is TIME_INTERVAL, as on iOS). */
typedef struct ntk_notification_trigger {
    uint32_t struct_size;
    uint32_t reserved0;
    ntk_notification_trigger_kind kind;
    uint8_t repeats;
    uint8_t reserved1[3];
    double seconds;
    ntk_notification_calendar_fields calendar_fields;
    int32_t year;
    int32_t month;
    int32_t day;
    int32_t hour;
    int32_t minute;
    int32_t second;
    int32_t weekday;
} ntk_notification_trigger;

/* id NULL or "" is INVALID_PARAMETER; a text_input_placeholder without is_text_input is INVALID_PARAMETER
   (it would be dropped). */
typedef struct ntk_notification_action {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* id;
    const char* title;
    const char* text_input_placeholder;
    uint8_t is_foreground;
    uint8_t is_text_input;
    uint8_t reserved1[6];
} ntk_notification_action;

typedef struct ntk_notification_category {
    uint32_t struct_size;
    uint32_t reserved0;
    const char* id;
    const ntk_notification_action* actions;
    size_t action_count;
} ntk_notification_category;
#pragma pack(pop)

typedef void (NTK_CALL *ntk_notification_done_fn)(void* user_data, ntk_notification_error error, uint32_t system_code);
typedef void (NTK_CALL *ntk_notification_bool_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, int32_t value);
typedef void (NTK_CALL *ntk_notification_status_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, ntk_notification_authorization_status status);
typedef void (NTK_CALL *ntk_notification_list_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, ntk_notification_list* list);
typedef void (NTK_CALL *ntk_notification_launch_fn)(void* user_data, ntk_notification_error error, uint32_t system_code, ntk_notification_interaction* interaction);
typedef void (NTK_CALL *ntk_notification_interaction_fn)(void* user_data, ntk_notification_interaction* interaction);
typedef void (NTK_CALL *ntk_notification_settings_request_fn)(void* user_data, ntk_notification_settings_request* request);

ntk_notification_error NTK_CALL ntk_notification_install(void);
/* Every function of OP-22 to OP-40: without an app bundle NOT_SUPPORTED before any other check, a NULL callback
   among them. */
ntk_notification_error NTK_CALL ntk_notification_request_permission_async(ntk_notification_permission_options options, ntk_notification_bool_fn callback, void* user_data, ntk_release_fn release);
/* A failed completion's status is NOT_DETERMINED (0); a status this version does not know is UNSUPPORTED. */
ntk_notification_error NTK_CALL ntk_notification_get_authorization_status_async(ntk_notification_status_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_has_permission_async(ntk_notification_bool_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_open_settings_async(ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_show_async(const ntk_notification_content* content, const ntk_notification_trigger* trigger, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
/* identifier (NULL or "" is INVALID_PARAMETER): the notification of identifier is replaced, or added; the id of
   content is not used (as on iOS). */
ntk_notification_error NTK_CALL ntk_notification_update_async(const char* identifier, const ntk_notification_content* content, const ntk_notification_trigger* trigger, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_schedule_async(const ntk_notification_content* content, const ntk_notification_trigger* trigger, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
/* NULL identifier is INVALID_PARAMETER; "" removes nothing and completes with NONE (also remove_delivered). */
ntk_notification_error NTK_CALL ntk_notification_cancel_scheduled_async(const char* identifier, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_cancel_all_scheduled_async(ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_scheduled_async(ntk_notification_list_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_delivered_async(ntk_notification_list_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_remove_delivered_async(const char* identifier, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_remove_all_delivered_async(ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
/* The completion's STORAGE_FAILED: the change was not seen when read back (the library's isCategoryNotReadBack;
   also remove_category). */
ntk_notification_error NTK_CALL ntk_notification_register_category_async(const ntk_notification_category* category, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
/* identifier: a category id of up to 64 characters (above 64 is INVALID_PARAMETER); "" removes nothing: NONE. */
ntk_notification_error NTK_CALL ntk_notification_remove_category_async(const char* identifier, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_set_badge_count_async(int32_t count, ntk_notification_done_fn callback, void* user_data, ntk_release_fn release);
ntk_notification_error NTK_CALL ntk_notification_get_launch_response_async(ntk_notification_launch_fn callback, void* user_data, ntk_release_fn release);
/* Without an app bundle NOT_SUPPORTED first, then a NULL callback or output, then NOT_INITIALIZED (also the settings
   request listener and get_launch_response, which has no output). */
ntk_notification_error NTK_CALL ntk_notification_add_interaction_listener(ntk_notification_interaction_fn callback, void* user_data, ntk_release_fn release, ntk_notification_listener** out_listener);
ntk_notification_error NTK_CALL ntk_notification_add_settings_request_listener(ntk_notification_settings_request_fn callback, void* user_data, ntk_release_fn release, ntk_notification_listener** out_listener);
/* NULL does nothing. Using a listener again after its removal, or removing a listener of another kind,
   is outside the contract. */
void                   NTK_CALL ntk_notification_listener_remove(ntk_notification_listener* listener);

ntk_notification_error NTK_CALL ntk_notification_content_create(const char* id, const char* title, ntk_notification_content** out_content);
ntk_notification_error NTK_CALL ntk_notification_content_set_body(ntk_notification_content* content, const char* body);
ntk_notification_error NTK_CALL ntk_notification_content_set_subtitle(ntk_notification_content* content, const char* subtitle);
/* "" and a category id above 64 characters are INVALID_PARAMETER. */
ntk_notification_error NTK_CALL ntk_notification_content_set_category(ntk_notification_content* content, const char* category_id);
ntk_notification_error NTK_CALL ntk_notification_content_add_user_info(ntk_notification_content* content, const char* key, const char* value);
/* 0 or more; -1 is not set; below -1 is INVALID_PARAMETER. */
ntk_notification_error NTK_CALL ntk_notification_content_set_badge(ntk_notification_content* content, int32_t badge);
void                   NTK_CALL ntk_notification_content_free(ntk_notification_content* content);

size_t      NTK_CALL ntk_notification_list_count(const ntk_notification_list* list);
const char* NTK_CALL ntk_notification_list_identifier_at(const ntk_notification_list* list, size_t index, size_t* out_size);
const char* NTK_CALL ntk_notification_list_title_at(const ntk_notification_list* list, size_t index, size_t* out_size);
const char* NTK_CALL ntk_notification_list_body_at(const ntk_notification_list* list, size_t index, size_t* out_size);
/* 0 for a scheduled one, an index out of range, NULL and a date beyond int64_t; negative before 1970. */
int64_t     NTK_CALL ntk_notification_list_date_millis_at(const ntk_notification_list* list, size_t index);
void        NTK_CALL ntk_notification_list_free(ntk_notification_list* list);
const char* NTK_CALL ntk_notification_interaction_notification_id(const ntk_notification_interaction* interaction, size_t* out_size);
const char* NTK_CALL ntk_notification_interaction_action_id(const ntk_notification_interaction* interaction, size_t* out_size);
const char* NTK_CALL ntk_notification_interaction_user_text(const ntk_notification_interaction* interaction, size_t* out_size);
const char* NTK_CALL ntk_notification_interaction_user_info_json(const ntk_notification_interaction* interaction, size_t* out_size);
int32_t     NTK_CALL ntk_notification_interaction_is_launch(const ntk_notification_interaction* interaction);
void        NTK_CALL ntk_notification_interaction_free(ntk_notification_interaction* interaction);
const char* NTK_CALL ntk_notification_settings_request_notification_id(const ntk_notification_settings_request* request, size_t* out_size);
void        NTK_CALL ntk_notification_settings_request_free(ntk_notification_settings_request* request);

#ifdef __cplusplus
}
#endif
#endif
```

### A.5 `NativeToolkitC/Share.h`

```c
#ifndef NATIVETOOLKITC_SHARE_H
#define NATIVETOOLKITC_SHARE_H

#if defined(__has_include) && __has_include(<MacLibraryCApi/NativeToolkitC/Common.h>)
#include <MacLibraryCApi/NativeToolkitC/Common.h>
#else
#include "Common.h"
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef int32_t ntk_share_error;
enum {
    NTK_SHARE_ERROR_NONE = 0,
    NTK_SHARE_ERROR_INVALID_PARAMETER = 1,
    NTK_SHARE_ERROR_NOT_INITIALIZED = 2,
    NTK_SHARE_ERROR_NOT_SUPPORTED = 3,
    NTK_SHARE_ERROR_UNKNOWN = 4,
    NTK_SHARE_ERROR_OUT_OF_MEMORY = 5,
    NTK_SHARE_ERROR_NOT_FOREGROUND = 6,
    NTK_SHARE_ERROR_EMPTY_CONTENT = 7,
    NTK_SHARE_ERROR_NO_SHARE_TARGET = 8,
    NTK_SHARE_ERROR_FILE_NOT_FOUND = 9,
    NTK_SHARE_ERROR_ILLEGAL_FILE_ACCESS = 10,
    NTK_SHARE_ERROR_INVALID_MIME_TYPE = 11,
    NTK_SHARE_ERROR_DIRECT_SHARE_REGISTRATION_FAILED = 12,
    NTK_SHARE_ERROR_EMPTY_ID_LIST = 13,
    NTK_SHARE_ERROR_EMPTY_FILE_LIST = 14,
    NTK_SHARE_ERROR_INVALID_ICON = 15,
    NTK_SHARE_ERROR_INVALID_CHOOSER_ACTION = 16,
    NTK_SHARE_ERROR_INVALID_URI = 17,
    NTK_SHARE_ERROR_IMAGE_LOAD_FAILED = 18,
    NTK_SHARE_ERROR_SHOW_FAILED = 19,
    NTK_SHARE_ERROR_CANCELED_BY_SYSTEM = 20,
    NTK_SHARE_ERROR_ACTIVITY_FAILED = 21
};

typedef int32_t ntk_share_item_kind;
enum {
    NTK_SHARE_ITEM_TEXT = 0,
    NTK_SHARE_ITEM_URL = 1,
    NTK_SHARE_ITEM_IMAGE_FILE = 2,
    NTK_SHARE_ITEM_FILE = 3
};

typedef struct ntk_share_result ntk_share_result;

#pragma pack(push, 8)
typedef struct ntk_share_item {
    uint32_t struct_size;
    uint32_t reserved0;
    ntk_share_item_kind kind;
    uint32_t reserved1;
    const char* value;
} ntk_share_item;

typedef struct ntk_share_request {
    uint32_t struct_size;
    uint32_t reserved0;
    const ntk_share_item* items;
    size_t item_count;
    const char* const* excluded_service_titles;
    size_t excluded_service_title_count;
} ntk_share_request;

typedef struct ntk_share_service_request {
    uint32_t struct_size;
    uint32_t reserved0;
    const ntk_share_item* items;
    size_t item_count;
    const char* const* recipients;
    size_t recipient_count;
    const char* subject;
} ntk_share_service_request;
#pragma pack(pop)

typedef void (NTK_CALL *ntk_share_result_fn)(void* user_data, ntk_share_error error, uint32_t system_code, ntk_share_result* result);

/* While another share was accepted and has not completed, the completion (not the return value) is SHOW_FAILED,
   right after acceptance; the entry checks the callback, then service_name (with_service: NULL or "" is
   INVALID_PARAMETER), then the request (no item is EMPTY_CONTENT, before the items are read). */
ntk_share_error NTK_CALL ntk_share_content_async(const ntk_share_request* request, ntk_share_result_fn callback, void* user_data, ntk_release_fn release);
ntk_share_error NTK_CALL ntk_share_with_service_async(const char* service_name, const ntk_share_service_request* request, ntk_share_result_fn callback, void* user_data, ntk_release_fn release);
int32_t         NTK_CALL ntk_share_result_completed(const ntk_share_result* result);
const char*     NTK_CALL ntk_share_result_service_name(const ntk_share_result* result, size_t* out_size);
void            NTK_CALL ntk_share_result_free(ntk_share_result* result);

#ifdef __cplusplus
}
#endif
#endif
```
