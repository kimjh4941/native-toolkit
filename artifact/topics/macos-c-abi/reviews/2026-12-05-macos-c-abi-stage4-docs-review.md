# 段階 4 の API の文書のレビューの結果

- 日付: 2026-12-05
- 対象: C ABI の 3 つの見出し（`Dialog.h`・`Notification.h`・`Clipboard.h`）で実装と食い違っていた 10 の説明の直し、`MacLibrary` の公開の doc のコメント（ブリッジ・設計の ID・日本語を除いた言い直し）、DocC の表紙（2.0.0 向けに書き直した）、単体テストの監査表。どれもコメントだけ（コメントを除いた中身が前と同じことを親が機械で確かめた）
- レビューした者: Codex（読むだけ）。書いたのは Claude のサブエージェントで、見出しの照合は別のサブエージェントが行った
- 判定: A 3・B 1・C 0。A のうち 2 つはライブラリの不具合（1.x から）だった。利用者の決め（2026-12-05）で今直し、dist を組み直した

## 指摘と対応

| ID | 重さ | 問題 | 対応 |
|---|---|---|---|
| A1 | A | Clipboard のコールバックの形で completion に nil を渡すと、`completion?(true, try work(), …)` の `work()` が評価されず、操作そのものが行われない（文書は「結果を知らせずに操作する」）。1.x（`01825f11`）から | コードを直した（先に `work()`、次に `completion?`）。`ClipboardNilCompletionTests` を足した（`71b844c5`） |
| A2 | A | `ntk_notification_add_interaction_listener` の「その種類の listener が無い間の応答を種類ごとに 32 件取っておく」が言い過ぎ。最初の C の listener までは Swift の hub が 2 種類を合わせて 32 件、Swift の handler があれば取っておかない | 見出しの文を直した（`71b844c5` の前の作業の木。`85444b6d` に入れた） |
| A3 | A | 通知の ID の検査 `^…$` は、末尾の改行の前でも一致するので `"abc\n"` を通す | コードを `\A…\z` に直し、show と schedule の試験を足した（`71b844c5`）。**後の訂正（2026-12-05 夜）**: 指摘は誤りだった。15.8.3 と 26.6 の VM で、この API（`String.range(of:options: .regularExpression)`）の `^…$` は `"abc\n"`・`"abc\r\n"`・`"\nabc"` を初めから断り、足した試験は直す前のコードでも通った（nil の completion の試験は直す前に落ちた）。`\A…\z` は害が無いので残し、コードと試験のコメントを事実に直した |
| B4 | B | DocC の表紙が、無くなった `Log` を internal と書いている | 「1.x の `Log` は消した」に直した |

- 10 の説明のうち、A2 と A3 に関わる 2 つのほかは、実装と一致すると確かめられた。表紙の Quick Start の 4 つの呼び方は、本当の型と引数に一致する
- 監査表: OK（`2026-12-05-macos-c-abi-unit-audit-review-v11.md`）
