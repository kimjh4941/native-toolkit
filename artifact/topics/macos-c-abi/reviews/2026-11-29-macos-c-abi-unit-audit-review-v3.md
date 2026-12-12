# レビュー結果

- 日付: 2026-11-29
- 対象: `scripts/mac/mac_unit_audit.json`（U-29）の 0e の後のやり直し（`91cca1be` の後の作業ツリー）と、その直し（`11ef5730`）
- トピック名: macos-c-abi（段階 0e の単体テストの監査、3 回目と 4 回目）
- 判定: **区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。`treeHash` の独立な計算のため、読むだけの git・`shasum`・`python3 -I` の短い式だけを許した）
- 全文: scratchpad の `review/unit-audit-codex-v3.md`（A 0、B 1、C 1）と `review/unit-audit-codex-v4.md`（A 0、B 0、C 0）
- 前の回: `2026-11-23-macos-c-abi-unit-audit-review-v2.md`（0d の表。0e でコードが変わって失効した）

## v3 の指摘と直したこと

| # | 指摘 | 直したこと（`11ef5730`） |
|---|---|---|
| B-1 | `ClipboardLogAuditTests` が、D-22 で plugin を外した後も 2 つの root と古いファイル数・式の数の下限を求め、今のコードでは通らない | 1 つの root（`MacLibrary/Clipboard`）を名指しして集合の一致と root の寄与を照らし、下限を今の実測（41 ファイル・149 式）のすぐ下の 40・140 にした |
| C-1 | `ShareItemConverterTests` の理由に、合成の一時ファイルを作って消すことが読み取れない | 理由に「UUID 付きの合成の一時ファイルだけを作って消し、存在しない合成のパスの失敗を照らす。私物のファイルを列挙・読み取りしない」を書いた |

## v4 で確かめられたこと

- B-1・C-1 は直った。変わった 3 つの suite（`ClipboardLogAuditTests`・`ShareItemConverterTests`・`MacDialogManagerTests`）は私物に触れないまま
- `treeHash` を `mac_ui_runner.py` を import せずに 113 ファイルから計算し、表の値と一致した
- 0e で足した `MacNotificationManagerTests`・`MacDialogManagerTests` を含む 22 の suite を許し、11 を `notListed` に置く表は v3 で確かめられた（`MacLibraryTests/MainThreadCallRecorder.swift` は helper の語の照らしの外だが、`treeHash` に入るので変われば表は失効する。照らしの範囲は広げない）

## 表に書いた値

- `treeHash`: `e57285fc9545b38b8d5abf013380313c0ff88b2a43cfa301e712e1300c432b4e`
- `tableDigest`（`review` を除いた表）: `2d6bd64aff94c782e4ab1285aa5e25288bf4ecb5f5984c7b956e9d756768e955`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 22、問題は 0

## 残る限界

- 0f でソースが変われば表は失効する（0f の後に監査とレビューをやり直す）
