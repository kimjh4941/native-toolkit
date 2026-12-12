# レビュー結果

- 日付: 2026-11-30
- 対象: TB-2（`cd28703e`。`MacLibraryCApi` の `Common/` の写し、MP2-19 の印の block、C ABI の試験の target、`test_mac.sh --capi`、workspace への capi の project の追加）と、その直し（`8e4ed978`・`cd07efd0`）、`scripts/mac/mac_unit_audit.json`（U-29）の取り直し
- トピック名: macos-c-abi（段階 2b の TB-2 と単体テストの監査）
- 判定: **v2 で A 0、B 1（監査の木の外のランナーの記録）→ 監査表は決定**。表の `review` に Codex が独立に計算した値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。読むだけの git・`shasum`・`python3 -I` の短い式、ランナーの自己テスト、`check_c_abi_contract_mac.py --design-only` だけを許した）
- 全文: scratchpad の `review/tb2-codex-v1.md`（A 2（致命的 0）、B 1）と `review/tb2-codex-v2.md`（A 0、B 1）
- 前の回: `2026-11-30-macos-c-abi-unit-audit-review-v6.md`（TB-0 の表。workspace の変更で失効した）

## v1 の指摘と直したこと

| # | 指摘 | 判定 | 直したこと |
|---|---|---|---|
| A-1 | テストのホストと UI テストのアプリのソースがコミットに無い | 致命的でない（親の登録の漏れ） | `8e4ed978` で 2 つのソースを足した |
| A-2 | `--where vm --capi` が 15 の VM の既定の Xcode 26.3 で capi を組み、`@c` が無くて落ちる | 致命的でない（FAIL と記録され、成功にすり替わらない） | `cd07efd0`: VM の中の capi のビルドと試験だけを `DEVELOPER_DIR` で 26.6 にし、`capi-xcode-check` で版を確かめる。15 の profile の既定の 26.3 の確かめと、ほかの道は変えない |
| B-1 | 別のスレッドの取り消しと完了の重なりを、試験が決定的に作らない | 確かめの不足 | `cd07efd0`: 完了のコールバックの中で別のスレッドの取り消しが戻るまで保つケースと、main キューの 2 つの要求の順の assertion を足した |

## v2 で確かめられたこと

- v1 の 3 件は直った。A-2 の直しで、既存の VM の資格は緩んでおらず、ランナーからこの Mac で新しい試験やアプリを動かす道も無い
- 監査の木（5 つのパス）と監査表は、`cd28703e` と `cd07efd0` の間で差が無い。v1 では、workspace の 1 行の追加（capi の project の参照）だけが前の表との差で、許した suite が私物に触れる新しい道は無いと確かめられた

## 残った指摘（v2 の B-1）と扱い

- 15 の VM の C ABI の結果に、実際にビルドと試験に使った 26.6 ではなく、VM の既定の 26.3 が記録される（ランナーの `capi-summary` の `xcode`）
- ランナーは監査の木の外で、表の中身にも許す suite にも関わらない。C ABI の道は `--baseline` を受け付けないので、基準を誤らせる道も無い。親の判断で、監査表は決定とし、この B-1 はランナーの直しとして別に入れる

## 表に書いた値

- `treeHash`: `f76762cfbebc2acbc0238ea6cec4fe58e24084cf48182423c853a283e7ca5e68`（161 ファイル。Codex が `mac_ui_runner.py` を import せずに計算し、表の値と一致）
- `tableDigest`（`review` を除いた表）: `a5fc2aad0fcc1a655956fee990e01caf8f01ef11e24fbddebc7b250aaeb6eeb5`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 41、問題は 0

## 残る限界

- 静的なレビューで、capi の試験の合格は VM の回（作業の記録の「TB-2 の VM」）で確かめる
- 以降の段で `MacLibrary` のソース・試験・project・scheme・workspace が変われば表は失効する
