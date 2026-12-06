# 1b の Swift の API の設計書と C ABI の設計書の第 1 部のレビュー v2（確かめ）

- 日付: 2026-11-30
- 対象: v1 の指摘を直した v2 の 2 つの設計書（`designs/2026-11-30-macos-c-abi-swift-api-design.md`、`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`）。v1 の記録は `reviews/2026-11-30-macos-c-abi-design-review-v1.md`
- レビュアー: Claude と Codex（設定のモデル）の 2 者。どちらも読むだけ
- 区分: v1 と同じ

## 件数

| レビュアー | A | うち致命的 | B | C |
|---|---|---|---|---|
| Claude | 1 | 0 | 1 | 1 |
| Codex | 2 | 0 | 3 | 2 |

**致命的な A が 0 なので、設計書のレビューは v2 で閉じた**（2026-11-30、利用者の指示。「A が致命的でなければレビューを閉じる」の決まり）。v1 の致命的な 4 件（Dialog の既定の window、Share の番号、通知センターを先に取る道、取り消した Dialog を残す代替案）は、両者とも直っていると確かめた。

致命的でないとした理由:

| 指摘 | 致命的でない理由 |
|---|---|
| Claude A-1（`didFinishLaunching` の中の `isFinishedLaunching` の値を確かめていない） | 応答そのものはふつうのイベントとして届き、起動のきっかけの印だけが落ちうる。1b の測り（MM-12）で値を確かめてから確定すれば足りる |
| Codex A-1（センターを取らない `init()` を convenience と書いた） | 公開の宣言と初期化の経路の書き違いで、落ちる道を許す方針は v2 で撤回済み |
| Codex A-2（`authorizationFailed` が型に無い） | 文書の中の型の欠けで、誤った配送や秘密の漏れの証拠ではない |

## 指摘と直したこと（決定の版）

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Claude A-1 | A | SW-18 を条件付きにし、MM-12 で `main`・`willFinishLaunching`・`didFinishLaunching`・最初の `didBecomeActive` の後の `isFinishedLaunching` を 15 と 26 で測ってから確定する。`didFinishLaunching` の中で既に真なら手がかりを替えるか契約を `willFinishLaunching` までに絞る（第 1 部 MP1-5・DM-7 も） |
| Claude B-1 | B | Swift の設計書 SW-13（推奨案 A）: Dialog・パネル・Share を 1 つの表示の列で扱い、枠は同時に 1 つ。Share のピッカーが開いている間の Dialog は Share が終わってから開く（ピッカーを閉じて取り消しにしない）。MM-11 に逆向きを足した |
| Claude C-1 | C | Swift の設計書 8.1.5: 「ライブラリが閉じた」の列を消し、箱が閉じているときの注にまとめた |
| Codex A-1 | A | `NotificationRepositoryImpl` の本体に通知センターを取らない指定の `init()`、`init(center:)` は deprecated の convenience で `self.init()` に委ねる（SW-25・8.5.4・付録 A） |
| Codex A-2 | A | 権限の要求の system の失敗は今の case `permissionRequestFailed(FailureDetail)`（1003、C の Notification の表の `AUTHORIZATION_FAILED` 20）。新しい case は足さない（SW-26・8.5.7） |
| Codex B-1 | B | `DialogRequest` の宣言を本文と付録で 1 つに。`OpenDialogOptions`・`DialogButton` は Domain、`DialogOptions` だけ Presentation（8.1.1・8.1.2） |
| Codex B-2 | B | 表示の列の枠の持ち方（Dialog は `runModal` の戻りまで、Share は完了まで）と、Dialog → Share → Dialog、Dialog → Share1 → Share2 の結果を決めた（SW-13・6.3.3・MM-11、第 1 部 MP1-15） |
| Codex B-3 | B | 新しい Share の口の `presenter` に既定 `.keyOrMainWindow`（付録 A） |
| Codex C-1 | C | 要約の古い記述（1a の時期、起動の判定、SW-3 の待たない理由）を本文にそろえた |
| Codex C-2 | C | Dialog の `SHOW_FAILED` は表示できなかったと分かったときだけ。原因の分からないパネルの `.abort` は `CANCELED_BY_SYSTEM`（7）（Swift の設計書 8.1.5、第 1 部 5.13.1） |

## 決定

- 両文書の状態を **決定（2026-11-30、利用者。SW-1〜SW-26 と MP1-1〜MP1-22 はすべて推奨のとおり）** にした。測ってから確定する条件付きのものは各文書の基本情報の状態の行に挙げた（SW-18、SW-4 の (c)、SW-13・MP1-15、SW-12 の保証の範囲、SW-26・MP1-12、MP1-3・MP1-4・MP1-7・MP1-16・MP1-17）
- 両文書の末尾に v2 の指摘と直したことの表を足した（Swift の設計書 20.1、第 1 部 12.1）。`check_design_consistency.py` は両文書で FAIL 0
- 第 2 部（関数の一覧、エラーの表、付録 A のヘッダー）は 2b の前に書く
