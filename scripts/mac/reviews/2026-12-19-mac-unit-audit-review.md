# レビュー結果

- 日付: 2026-12-19
- 対象: `scripts/mac/mac_unit_audit.json`（U-29。許可なしで手元の Mac で流してよい単体テストの表）の取り直し。木が変わったのは 2 つ。b5b4981b の文書の直し（`MacClipboardManager.swift`・`PasteButtonFactory.swift`・`MacNotificationManager.swift` の文書コメントと、`ClipboardDocumentationTests.swift` の期待する文 2 つ）と、版の 2.0.1 への上げ（`MacLibrary.xcodeproj/project.pbxproj` の `MARKETING_VERSION` 4 か所）。表は `auditedAt`・`auditedBy`・`treeHash` だけを直した
- トピック名: sdk-maintenance（段階 7、E）
- 判定: **1 回目で中身の指摘は 0 → 決定**。Codex の A 1 件は「`review` が前の回の値のままで、このままでは流せるスイートが 0 になる」というもので、この記録を書いて `review` を入れる手順そのもの。B・C は 0。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6、設定は gpt-6.1-sol。読むだけ。HEAD `e6f0f851` とコミット前の作業ツリー）
- 前の回: `scripts/mac/reviews/2026-12-14-mac-unit-audit-review.md`（木が変わって失効した）

## 確かめられたこと

- 前の回の `treeHash`（`e507c562…`）は `d771c219` の木と一致する。そこからの差は上の 5 ファイルだけ
- 変わった行は、文書コメント、ソースの文を読む期待値、版の値だけ。許したスイートが本物のクリップボード・通知センター・共有・パネル・個人のデータに触れる道は増えていない
- 許した 42 のスイートと `notListed` の 13 のスイートの理由は、そのまま当てはまる。`ClipboardDocumentationTests` は今もソースの文を読むだけ
- 表の `treeHash`（`ae11887f…`）が `audit-hash` の値と一致する。見張る範囲に git に入っていないファイルは無い（`.DS_Store` だけで、ハッシュから外れている）
- 表の digest: `fabffc0b4cfe609439bcd59adbc3b12a58813d4372269310f01d222e7aabf860`
