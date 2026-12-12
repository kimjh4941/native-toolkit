# レビュー結果

- 日付: 2026-11-30
- 対象: `MacLibrary` に触れたまとまり（`921551dc` の TB-0b、`3e3c2092` の版 2.0.0、`6de3b529` の 15 の N22 の Support の規則・`lsregister` の失敗で止める直し・監査表の取り直し）と、その直し（`eb848d00`）、`scripts/mac/mac_unit_audit.json`（U-29）
- トピック名: macos-c-abi（段階 2b の TB-0b・版・N22 と単体テストの監査）
- 判定: **v2 で区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。読むだけの git・`shasum`・`python3 -I` の短い式と、ランナーの自己テストだけを許した）
- 全文: scratchpad の `review/maclib2-codex-v1.md`（A 0、B 0、C 1）と `review/maclib2-codex-v2.md`（A 0、B 0、C 0）
- 前の回: `2026-11-30-macos-c-abi-unit-audit-review-v7.md`（TB-2 の表。TB-0b と版で木が変わって失効した）

## v1 で確かめられたこと

- `isCategoryNotReadBack` は読み直しの失敗だけで真になり、C ABI の写し（検査の失敗は 1、読み直しの失敗は 13）は第 2 部の MP2-23・11.2 のとおり。今通る Swift の呼び出しは変わらない（K-9）
- サンプルの Support の `closingRoot` の広げ方（15 の本文の押下だけ）に、偽の成功が入る道は見つからなかった。サンプルの `TRUSTED_FILES` と `CAPI_TRUSTED_FILES` のハッシュは今のファイルと一致した
- `vm_unregister_outside` の直しで、TB-7 の確かめ v2 の B-1 は閉じた
- 変わった suite（`NotificationDomainErrorTests`・`NotificationOperationTests`）は私物に触れない

## v1 の指摘と直したこと

| # | 指摘 | 直したこと（`eb848d00`） |
|---|---|---|
| C-1 | Domain の `NotificationDomainError.isCategoryNotReadBack` が、Data 層の `NotificationCategoryQueue.notReadBackReason` を直に参照する（「Domain は他の層に依存しない」に反する） | 理由の定数を Domain の internal な `NotificationDomainError.notReadBackReason` に移し、プロパティと queue の失敗の生成の両方がそれを参照する。公開の case・reason・errorCode は変えず、swiftinterface の差は 0 |

## 表に書いた値

- `treeHash`: `52a38708a04fc80a32fcdc0c81595b8f99aef5c11f2875655562ed0490552e1a`（Codex が `mac_ui_runner.py` を import せずに計算し、表の値と一致）
- `tableDigest`（`review` を除いた表）: `68301a2a910b5f21c271f779cc43dc5ca39d0b9870ddf74e191b04ad8d7c7da8`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 41、問題は 0

## 残る限界

- 静的なレビューで、テストの合格は 2b の終わりの両 VM の全件の回で確かめる
- 以降に `MacLibrary` のソース・試験・project・scheme・workspace が変われば表は失効する
