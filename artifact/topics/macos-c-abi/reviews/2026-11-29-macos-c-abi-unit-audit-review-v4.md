# レビュー結果

- 日付: 2026-11-29
- 対象: `scripts/mac/mac_unit_audit.json`（U-29）の 0f の後のやり直し（`1a38052b`・`66cc31c8`・`0d480f98` の木）
- トピック名: macos-c-abi（段階 0f の単体テストの監査）
- 判定: **区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。0f のレビューと同じ回で監査表も見た。`treeHash` の独立な計算のため、読むだけの git・`shasum`・`python3 -I` の短い式だけを許した）
- 全文: scratchpad の `review/stage0f-codex-v1.md`・`v2.md`・`v3.md`（0f のレビュー。監査表はどの回も A 0）
- 前の回: `2026-11-29-macos-c-abi-unit-audit-review-v3.md`（0e の表。0f でソースが変わって失効した）

## 確かめられたこと

- 0f で変わった suite（`ClipboardPasteLoaderTests` に足した寿命のゲートのテスト、`SharePickerPresenterTests`、貼り付けの容れ物を main 以外で手放すテスト）は、どれも `notListed` のままか、私物に触れないまま
- 最後の `treeHash` を `mac_ui_runner.py` を import せずに計算し、表の値と一致した（v3）

## 表に書いた値

- `treeHash`: `c820a92899446bdaefce3f5fd88387547bcf632e2292eda633afa55f5606d168`
- `tableDigest`（`review` を除いた表）: `8bb2367a1bce29b3dcc5799528aebf2cf0b038bbfc0fd7387b92ae3d57b41a6e`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 22、問題は 0

## 残る限界

- 0g（bundle id の変更）でソースや設定が変われば表は失効する（0g の後に監査とレビューをやり直す）
