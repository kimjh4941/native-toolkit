# レビュー結果

- 日付: 2026-12-05
- 対象: `scripts/mac/mac_unit_audit.json`（U-29）の取り直し。木が変わったのは `85444b6d`（`MacLibrary` の公開の doc のコメントと DocC の表紙だけ）と `71b844c5`（Clipboard のコールバックの形で completion が nil でも操作する直し、通知の ID の検査を `\A…\z` に、`ClipboardNilCompletionTests` を足し、show と schedule の ID の parameterized の試験を足した）
- トピック名: macos-c-abi（段階 4 の単体テストの監査）
- 判定: **v1 で区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。HEAD `a3a5a1b9`）
- 前の回: `2026-11-30-macos-c-abi-unit-audit-review-v10.md`（木が変わって失効した）

## 確かめられたこと

- 表の `treeHash` が `AUDIT_TREE_PATHS` から計算した値と一致する（v10 の木の値 `4b80056d…` も計算し直して一致した）
- `ClipboardNilCompletionTests` は scope をすべて明示の unique にし、操作はすべて差し込んだ mock に届く。`MacClipboardManager` の初期化はログだけで、既定の値が本物の貼り付け板を解決することは無い
- ID の試験は `MockNotificationRepository` を使い、`UNUserNotificationCenter` にも AppKit の UI にも届かない
- 許した 42 の suite と 5 つの helper で、数える語の数が表と一致し、理由も成り立つ。ほかの許した試験、helper、project、scheme、workspace は変わっていない

## 表に書いた値

- `treeHash`: `d99e26ef46beaabcb2b3446dab261b2cf9ae5dcd320b271127e87ee0a10a08e7`
- `tableDigest`（`review` を除いた表）: `b0ae345c58201b8e6951403c727803421168b6d368c7ceb02dc35e866cfa2d95`
