# レビュー結果

- 日付: 2026-11-30
- 対象: TB-0（`d74c9469`。`MacLibrary` に第 2 部 7 章の MP2-10・MP2-20・MP2-21・MP2-22 を足した変更）、その直し（`fb42bfeb`）、`scripts/mac/mac_unit_audit.json`（U-29）の取り直し
- トピック名: macos-c-abi（段階 2b の TB-0 と単体テストの監査）
- 判定: **v2 で区分 A・B・C とも 0 → 決定**。表の `review` に Codex の値を書いた
- 別モデルによる独立レビュー: Codex（モデルは Codex の申告で GPT-6。読むだけ。`treeHash` の独立な計算のため、読むだけの git・`shasum`・`python3 -I` の短い式だけを許した）
- 全文: scratchpad の `review/tb0-codex-v1.md`（A 1（Codex の判定で致命的 1）、B 3、C 2）と `review/tb0-codex-v2.md`（A 0、B 0、C 0）
- 前の回: `2026-11-29-macos-c-abi-unit-audit-review-v5.md`（0g の表。1b と TB-0 で木が変わって失効した）

## v1 の指摘と直したこと（`fb42bfeb`）

| # | 指摘 | 判定 | 直したこと |
|---|---|---|---|
| A-1 | 削除の 4 つの口に既定値付きの完了を足したため、関数参照（`let f: () -> Void = manager.cancelAllScheduled` など）が組めなくなる | Codex は致命的とした。親の判定は致命的でない（利用者のアプリのビルドの互換の話で、この Mac の私物・秘密・基準に届かない）。ただし K-9 に反するので直した | 元の 4 つの宣言を戻し、完了を取る形は既定値なしの別の overload（`@_disfavoredOverload`）にした。関数参照のコンパイルの確かめを足した |
| B-1 | 名指しの Share のテストが、本番の前面の判定と枠の返しを通らない | 確かめの不足 | 本番の道に app の状態を差し込めるようにし、`notForeground`・`noPresenter`・枠の返しを試験した |
| B-2 | 削除の完了のテストが「同期の削除が戻った後」を見分けられない | 確かめの不足 | background から呼び、削除の途中で止めて、完了が 0 回 → 戻った後に main で 1 回を確かめた |
| B-3 | `isDelegateInstalled` の公開の照会と process の状態の結線を試験していない | 確かめの不足 | 本番の installer を 1 か所にまとめ、exit test（子のプロセス）で照会・install・置き換え・`shared` を作らないことを確かめた |
| C-1 | 第 2 部の「schedule の照らしが isValid を使う」が実装と違う | 記述 | 第 2 部を Repository の共通の照らしに合わせた |
| C-2 | サンプルの Share のエラーのログが、エラー全体を public で出す | 記述（新しい漏れの道は無い） | `errorCode` だけにした |

## v2 で確かめられたこと

- v1 の 6 件は直った。overload の選び方（元の呼び方・型を書かない参照・完了付き）は、宣言からは意図どおり
- exit test の状態の変更は子のプロセスの中だけで、ほかの試験と隔離されている
- 変わった suite と新しい suite（`NotificationInstallProcessStateTests`）は私物に触れない。子のプロセスの `NotificationCenter.default` は process の中の observer で、利用者の通知センターではない
- `treeHash` を `mac_ui_runner.py` を import せずに 161 ファイルから計算し、表の値と一致した

## 表に書いた値

- `treeHash`: `b6560fcb80fe91ed7bf53b8b62a7fc453f4704b231fd6f712872e34be2c562fb`
- `tableDigest`（`review` を除いた表）: `8f3cbcdd95ef66aa91f01536f21a1f4aba31d54b8eba6541ed84aa0ab2c3b1d5`。`review` を書いた後に計算し直し、同じ値だった
- 書いた後、ランナーの `_audit_for` で照らした（この Mac。読むだけ）: `expired` は false、許す suite は 41、問題は 0

## 残る限界

- 静的なレビューで、テストの合格は VM の回（作業の記録の「TB-0 の VM」）で確かめる。exit test が VM の test runner で子のプロセスを起こせるかも、そこで確かめる
- 2b の以降の段（TB-0b など）で `MacLibrary` のソースが変われば表は失効する
