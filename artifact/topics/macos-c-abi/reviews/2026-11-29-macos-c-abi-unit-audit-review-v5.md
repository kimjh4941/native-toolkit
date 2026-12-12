# レビュー結果

- 日付: 2026-11-29
- 対象: 段階 0g（`4fb27ae3`。`MacLibrary` の framework の bundle id とログの subsystem を `com.jonghyunkim.nativetoolkit.MacLibrary` に）と、その後の `scripts/mac/mac_unit_audit.json`（U-29）
- トピック名: macos-c-abi（段階 0g のレビューと単体テストの監査）
- 判定: **区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。`treeHash` の独立な計算のため、読むだけの git・`shasum`・`python3 -I` の短い式だけを許した）
- 全文: scratchpad の `review/stage0g-codex-v1.md`
- 前の回: `2026-11-29-macos-c-abi-unit-audit-review-v4.md`（0f の表。0g で木が変わって失効した）

## 確かめられたこと

- 前の bundle id（`mac.library.MacLibrary.MacLibrary`）とログの subsystem（`com.unity.native.toolkit`）を `MacLibrary` の中で参照している所は残っていない。サンプルとテストのターゲットの bundle id は変わっていない
- 移行ガイドの 2 行（bundle id とログの subsystem）は 0g の作業の記録の 4 章にある
- 監査表の suite は私物に触れないまま。`treeHash` を `mac_ui_runner.py` を import せずに計算し、表の値と一致した

## 表に書いた値

- `treeHash`: `c733f65351706f709e7fa8080046be636c4899eefc327ad4af02775fab369275`
- `tableDigest`（`review` を除いた表）: `17e1b082b5838a52cbb0138ce9a9920892faec1c1c7fa9cfb5f681f356990227`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 22、問題は 0

## 残る限界

- 1b でソースが変われば表は失効する（1b の後に監査とレビューをやり直す）
