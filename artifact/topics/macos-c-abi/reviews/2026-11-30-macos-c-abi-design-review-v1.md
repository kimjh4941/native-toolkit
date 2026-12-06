# 1b の Swift の API の設計書と C ABI の設計書の第 1 部のレビュー v1

- 日付: 2026-11-30
- 対象: `designs/2026-11-30-macos-c-abi-swift-api-design.md`（下書き。SW-1〜SW-24）と `designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`（下書き。MP1-1〜MP1-22）
- レビュアー: Claude と Codex（設定のモデル）の 2 者。どちらも読むだけで、テスト・ビルド・VM は流していない
- 区分: A = このまま実装すると利用者の振る舞いを壊す・契約が食い違う・決定に反する / B = 不足・あいまい / C = 記述。致命的 = 利用者の振る舞い・私物を壊す、秘密を漏らす、基準や比べを誤らせる

## 件数

| レビュアー | A | うち致命的 | B | C |
|---|---|---|---|---|
| Claude | 2 | 1 | 7 | 4 |
| Codex | 5 | 4 | 11 | 2 |

両者が独立に挙げた重なり: Claude A-1 ＝ Codex A-4（Dialog の既定が window を求める）、Claude A-2 ＝ Codex A-2（Share の見張りの終わりを型で区別できない）、Claude B-1 ≒ Codex B-1・B-2（取り消しと戻り値の重なり、戻り値の表）、Claude B-3 ≒ Codex B-5（起動の後の install）、Claude B-6 ≒ Codex B-9（貼り付けのボタンの箱と hub）、Claude B-5 ≒ Codex C-2（1a の時期）、Claude C-2 ≒ Codex B-10（印と userInfo の文）。

## 致命的な指摘と直したこと

| 指摘 | 要旨 | 直したこと（v2） |
|---|---|---|
| Claude A-1 ＝ Codex A-4 | 既定の表示元 `.keyOrMainWindow` で今の 7 つの口を載せ直すと、window の無いアプリ（メニューバーだけ、`LSUIElement`、window を全部閉じた状態）で今の Dialog とパネルが `noPresenter` で出なくなる。今の実装は window を探さずに app-modal の `runModal()` に入る | Swift の設計書 SW-1・SW-7・6.3.1: Dialog とパネルの既定を `.applicationModal`（window を求めない。今と同じ）に戻した。window を求めるのは Share（`.keyOrMainWindow`）と C の受け口が渡す `.foreground` だけ。第 1 部 1.2 で書き分けた。テストを足した |
| Codex A-1 | Share に Dialog の C の番号（`SHOW_FAILED` 10、`CANCELED_BY_SYSTEM` 7、`NOT_FOREGROUND` 8）を流用していた。Share の表では 10 は `ILLEGAL_FILE_ACCESS` など別の意味で、既存のバインディングの分岐を壊す。Share に `CANCELED` は無い | 第 1 部 MP1-11・MP1-15・MP1-19・5.13.1・11.1、Swift の設計書 10.1: 機能ごとの表で書いた。Share は `NOT_FOREGROUND` 6・`SHOW_FAILED` 19・`CANCELED_BY_SYSTEM` 20、利用者の取り消しは `NONE`（`completed=false`）。Dialog は 6・7・8・10 |
| Codex A-3 | 口の入口で bundle を確かめても、`MacNotificationManager.shared` の初期化が `NotificationRepositoryImpl()` を作り、既定の引数 `.current()` を評価するので、入口の前に bundle の無いプロセスで落ちる | Swift の設計書 SW-25（新）・8.5.4、第 1 部 1.4・MP1-7: 検査の前に通知センターを取らない（初期化・use case・proxy・installer の生成で `.current()` を呼ばない）。`init()` を足し、`init(center:)` の既定の引数を外して deprecated に。MM-9 を `.shared` に初めて触れる所から |
| Codex A-5 | (c) の観測が漏れたら「完了だけ返して閉じない」に下げる代替案があった。取り消した Dialog がアプリの入力を塞ぎ続ける | Swift の設計書 SW-4・6.3.3・16 章、第 1 部 MP1-14・5.13.2: 代替案を消し、退けた案として明記した。ライブラリは残ったモーダルを必ず閉じる。観測が成り立たなければ MM-3 を未達とし、終わり方を作り直す |

## 致命的でない指摘と直したこと

| 指摘 | 直したこと（v2） |
|---|---|
| Claude A-2 ＝ Codex A-2 | Swift の設計書 SW-12・10.1: 見張りの終わりを `ShareError.cancelledBySystem` に。第 1 部 MP1-19 で 20 に写す |
| Claude B-1、Codex B-1 | 取り消しの論理の完了（取り消しの時点で 1 回、`release` も）と UI の終わり（内部の状態）を分けた。箱が閉じていれば戻り値にかかわらず `cancelled`。完了の後はヘルプを含む利用者のコールバックを呼ばない（Swift の設計書 SW-4・6.3.3、第 1 部 5.7・MP1-14） |
| Codex B-2 | Swift の設計書 8.1.5 に alert・開く・保存のパネルの `ModalResponse` の表。`.abort` だけでホストの介入と言い切らず既定を決める |
| Claude B-2 | Dialog の間の Share は列の後ろで待つ。基点にモーダルの window を使わない（SW-13・6.3.1、第 1 部 5.13.3、MM-11） |
| Claude B-3、Codex B-5 | 起動の後の `installDelegate()` は `isFinishedLaunching` で分け、分類を「無し」に。iOS との印の意味の違いを 2c に申し送る（SW-18・8.3.2、第 1 部 5.12・10 章、MM-12） |
| Claude B-4 | `CFRunLoopWakeUp` を対にする（SW-3・6.3.3、MM-2） |
| Claude B-5、Codex C-2 | 1a-4・1a-5 は 1b の前、1a-11 は C4 の前、1a-1〜1a-3 は 2b の前。1a-2 は 1 つのスライスの 2 つの interface（Swift の設計書 15.2、第 1 部 4.4） |
| Claude B-6、Codex B-9 | 貼り付けのボタンを箱の対象から外した。hub の所有（scope ごとの監視、最小の間隔、最後の登録で止める、今の口は 1 つの枠）を決めた（SW-15・SW-16・8.6） |
| Claude B-7 | 新しい `NSObject` の部分クラスに `isolated deinit` を付けない。main 以外で手放すテスト（Swift の設計書 6.2・13.1） |
| Codex B-3 | Share の要求の ID と段階（`choosing`・`performing`・`finished`）、古いサービスの delegate と解放を捨てる、MM-6 を広げた（SW-12・8.2） |
| Codex B-4 | 前面の window の選び方（key window の条件、`isOnActiveSpace`、view の window）の表と MM-1 の期待値（Swift の設計書 6.3.1、第 1 部 MP1-11） |
| Codex B-6 | 権限の要求の結果の表（新しい口は拒否を `.success(false)`、今の口は失敗のまま）。後ろからの要求は未測定（SW-26・8.5.7、第 1 部 MP1-12、MM-13） |
| Codex B-7 | Swift の設計書 19 章（付録 A）に足す公開の宣言。通知の問い合わせは `async throws` |
| Codex B-8 | Domain の要求を純粋な値にし、今の `DialogOptions` は Presentation に置いて変換（SW-6・8.1.1） |
| Codex B-10、Claude C-2 | 印を全部の出口から外し、往復の条件を書いた。SW-20 の文を直した |
| Codex B-11 | 出さない値の集合を全節でそろえ、エラーは付随値なしの case 名だけ。ログの監査を全機能に広げる（SW-24・8.7） |
| Claude C-1 | SW-21 に `NotificationPermissionHelper` を足し、サンプルの `Log` の置き換えを C1 に |
| Claude C-3 | 第 1 部 MP1-12 にマニュアルの注 |
| Claude C-4 | SW-3 の理由を直した |
| Codex C-1 | 第 1 部 5.4: iOS 第 1 部 5.4 の設定（`SWIFT_INSTALL_MODULE=NO` など）を引き継ぐ範囲を書いた |

## 後の扱い

- 両文書は v2。決めることは SW-1〜SW-26（26 件）と MP1-1〜MP1-22（22 件）で、推奨案のまま利用者に決めてもらう
- 致命的な指摘は 4 件とも直した。v2 を Claude と Codex に短く確かめてもらう（親が頼む）
- 両文書の末尾に「レビュー v1 の指摘と直したこと」の表を置いた（Swift の設計書 20 章、第 1 部 12 章）
- `check_design_consistency.py` は両文書で FAIL 0
