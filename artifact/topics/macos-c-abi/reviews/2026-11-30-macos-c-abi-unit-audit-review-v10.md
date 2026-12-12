# レビュー結果

- 日付: 2026-11-30
- 対象: `924cac46`（`LibraryLogAuditTests` の許しの名前に `granted` を足した。`9de385d4` が `NotificationRepositoryImpl.swift` で system の許可の真偽値を public で出すため）と、`scripts/mac/mac_unit_audit.json`（U-29）の取り直し
- トピック名: macos-c-abi（段階 2b の単体テストの監査）
- 判定: **v1 で区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。読むだけの git・`shasum`・`python3 -I` の短い式と、ランナーの自己テストだけを許した）
- 全文: scratchpad の `review/audit10-codex-v1.md`（A 0、B 0、C 0）
- 前の回: `2026-11-30-macos-c-abi-unit-audit-review-v9.md`（試験の変更で木が変わって失効した）

## 確かめられたこと

- `granted` を許しても、通るのは `NotificationRepositoryImpl.swift` の真偽値だけで、ほかの秘密の値は通らない
- 変わった suite は私物に触れない
- `treeHash` を `mac_ui_runner.py` を import せずに計算し、表の値と一致した

## 表に書いた値

- `treeHash`: `4b80056d0201fa4328931082617c3884b960ecc82f07d24e1868165525426bdf`
- `tableDigest`（`review` を除いた表）: `b8b3db2a331e3f06e78d1b968f8cbdd87a759847cc7a2000c66e5248179523f3`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 41、問題は 0

## 残る限界

- 静的なレビューで、試験の合格は 2b の終わりの両 VM の全件の回で確かめる
