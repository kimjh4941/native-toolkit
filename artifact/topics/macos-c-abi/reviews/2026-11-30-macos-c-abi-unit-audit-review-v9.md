# レビュー結果

- 日付: 2026-11-30
- 対象: CP1 の直し（`9de385d4`。新しい `requestPermission` が system の拒否 `granted=false` と `UNErrorDomain` 1 を `.success(false)` で返す）と、C ABI の UI テストのアプリの窓の幅（`fcab186f`）、`scripts/mac/mac_unit_audit.json`（U-29）の取り直し
- トピック名: macos-c-abi（段階 2b の CP1 と単体テストの監査）
- 判定: **v1 で区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。読むだけの git・`shasum`・`python3 -I` の短い式と、ランナーの自己テストだけを許した）
- 全文: scratchpad の `review/cp1-codex-v1.md`（A 0、B 0、C 0）
- 前の回: `2026-11-30-macos-c-abi-unit-audit-review-v8.md`（CP1 の直しで木が変わって失効した）

## 確かめられたこと

- 変わったのは新しい口の答えだけで、今の口と deprecated の helper は 1.x と同じ写し（この組を `permissionRequestFailed`）のまま（K-9）。Swift の設計書の SW-26・8.5.7 と合う。ほかの error を拒否と取り違えない
- 足した試験は、拒否の組・ほかの error・error なしの false・許可を、新しい口と今の口の両方で確かめている
- 窓の直しで、試験が読む結果の行の値（accessibility value の全文）は変わらない
- 変わった suite（`NotificationOperationTests`）は私物に触れない

## 表に書いた値

- `treeHash`: `d9ba601b2a6207760ce7c1b812858f2fb21650d89769c19b873ad95997ce3ee5`（Codex が `mac_ui_runner.py` を import せずに計算し、表の値と一致）
- `tableDigest`（`review` を除いた表）: `731a30147527c093a5c6b28afcae83edee7f03e6ddd65742f67d0c445ea14863`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 41、問題は 0

## 残る限界

- 静的なレビューで、CP1 の残り（`status=1`、拒否の後の `showImmediate` が `error=10`）と窓の幅は、2b の終わりの両 VM の全件の回で確かめる
