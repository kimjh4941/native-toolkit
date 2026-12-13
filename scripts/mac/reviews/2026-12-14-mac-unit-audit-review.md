# レビュー結果

- 日付: 2026-12-14
- 対象: `scripts/mac/mac_unit_audit.json`（U-29。許可なしで手元の Mac で流してよい単体テストの表）の取り直し。木が変わったのは `NotificationDelegateRouterTests.swift` の 1 か所だけ（`didReceive` を呼ぶことと、呼ばれた数を読むことを、同じ `MainActor.run` の中にした。間に main が割り込むと落ちる試験だったため）。表は `about`（レビューの置き場所）・`auditedAt`・`auditedBy`・`treeHash` だけを直した
- トピック名: feature-scoped-testing
- 判定: **1 回目で区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6、設定は gpt-6.1-sol。読むだけ。HEAD `eec30173` とコミット前の作業ツリー）
- 前の回: `artifact/topics/macos-c-abi/reviews/2026-12-05-macos-c-abi-unit-audit-review-v12.md`（木が変わって失効した）。この回から置き場所を `scripts/mac/reviews/` に移した（sdk-maintenance の N30）

## 確かめられたこと

- 表の `treeHash`（`e507c562…`）が `audit-hash` の値と一致する。HEAD の木は前の回の `658ede5f…` と一致する
- `AUDIT_TREE_PATHS` の差は、上の 1 か所だけ。偽の router と数える物だけを使い、本物のクリップボード・通知センター・共有・パネル・個人のデータに触れない。git に入っていないファイルも無い（`.DS_Store` だけで、ハッシュから外れている）
- 42 のスイートの理由は、そのまま当てはまる
- 表の digest: `6c283c66c39e657857573083baa9defb68ed99abeecde72ef1112ddb65571648`
