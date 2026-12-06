# レビュー結果（段階 1b のライブラリ）

- 日付: 2026-11-29
- 対象: `mac/MacLibrary/`（1b の C1〜C7。`11646bab` から）と、その直し（`9eaea7c2`、`aacf7f1b`、v3 の C-1 の直しは作業ツリー）
- トピック名: macos-c-abi（段階 1b）
- 判定: **v3 で致命的 0 になり閉じた**（v3: Codex A 0・B 0・C 1。C-1 も直した）
- レビューの体制: Claude（v1・v2）と Codex（v1〜v3）。どちらも読むだけで、ビルド・テスト・ランナーは流していない
- 全文: scratchpad の `review/stage1b-claude-v1.md`・`-v2.md`、`review/stage1b-codex-v1.md`・`-v2.md`・`-v3.md`
- 直しの記録: `results/2026-11-30-macos-c-abi-stage1b-working-notes.md` の 9 章（VM で落ちた単体テスト）、10 章（v1）、11 章（v2）

## 回ごとの件数

| 回 | Claude | Codex | 対象 |
|---|---|---|---|
| v1 | A 1（致命的 0）・B 2・C 3 | A 6（致命的 6）・B 4・C 0 | `0b13353d`（C1〜C7） |
| v2 | A 0・B 2・C 4（v1 はすべて直った） | A 1（致命的 1）・B 2・C 2（v1 はすべて直った） | `9eaea7c2` |
| v3 | （頼んでいない） | A 0・B 0・C 1（v2 の A-1 は直った） | `aacf7f1b` |

## 致命的だったものと直したこと

| 回・指摘 | 中身 | 直したこと |
|---|---|---|
| v1 Codex A-1 | 名前付き pasteboard の名前が `.public` のログに出る。監査は `.rawValue` を一律に許していた | 名前は hash（`ClipboardLog.pasteboardName`）。監査は決めた `.rawValue` の式だけを許す |
| v1 Codex A-2 | deprecated の権限の helper（と repository・use case）が bundle の確かめを通らず、bundle の無いプロセスで止まる | helper の入口、repository の各操作（通知センターを取る直前）、category の center で確かめる。判定は bundle id と `.app`（`NotificationProcess`） |
| v1 Codex A-3 | 受付の直後の `cancelLoad` で、取り消した検出が後から始まる | task の始めにも箱を確かめる |
| v1 Codex A-4 | 登録の追加・削除で間隔を変えると、既存の登録の未配送の変化を捨てる | 見た数を保つ `reschedule(interval:)` |
| v1 Codex A-5 | テストの初期化が本物の category center に逃げ、VM の xctest が止まった | テストは偽の center を渡し、v2 で DI の center を必須にした（本物で補わない） |
| v1 Codex A-6 | 消した `queryFailed`（1203）の期待がテストに残る | 1201 に合わせた |
| v2 Codex A-1 | v1 の Claude A-1 の直し（Share がピッカーが閉じた時点で枠を返す）の副作用で、D1 が開いている間に受けた 2 つ目の Share が後で別のピッカーを開きうる | 列が枠とは別に「受け付けて完了していない Share」を持ち、2 つ目は受付の時点で `alreadyInProgress` |

致命的でない指摘（v1 の Claude A-1 と B・C、v2 の B・C、v3 の C-1）もすべて直した。v3 の C-1（列の共通の契約と SW-13 に「Share は完了まで枠を持つ」「2 つ目は presenter が断る」が残る）は、`ModalPresentationQueue` の説明と SW-13 を「ピッカーが閉じるか Share が完了するかの早い方」「2 つ目は列が受付で断る」に揃えた。

## 測ってから決めるもの（VM の結果待ち）

| もの | 何を測るか | 結果で決めること | 手順 |
|---|---|---|---|
| 枠を返した後の Dialog とサービスの UI（v2 Claude B-1） | アプリの中に作成の UI を出すサービス（Messages・Notes など）を選んだ後に Dialog を頼むと、作成中の UI を塞ぐか・閉じるか | 壊さなければ今の形で確定。壊すなら枠を完了まで持つ形に戻し、弱点（結果の来ないサービスがあると Dialog・パネルも開かない）を第 1 部 0.1 に書く | 作業の記録 11.1 |
| category の読み直し（v2 Claude B-2） | N20 で、OS が category の値を整えて返さないか（1 回目の読み直しで合うか） | 整えるフィールドがあれば比べる値から外す。そのあと `notReadBack` の失敗の意味を DocC と第 1 部 5.13 に書く | 作業の記録 11.2 |

## 残る限界

- どの回も読むだけのレビューで、テストが通ることは VM の全件（作業の記録 10.2）で確かめる
- Share の、結果を報告しないサービスと前のサービスの 2 度目の報告は、決めたとおり契約の外（Swift の設計書 20.5、第 1 部 0.1）
- Dialog の取り消しの完了が main キューの順に乗らないことの C の状態機械での確かめは 2b（第 1 部 5.7）
