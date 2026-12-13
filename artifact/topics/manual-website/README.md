# マニュアルの Web 化と仕様のページ

- 状態: 段階 0 が済んだ（2026-12-12。道具は Astro Starlight で確定）。段階 1 の設計は v2 で、S-1〜S-9 を利用者が決めた（推奨のとおり）。1b（台帳の道具と行き先の表）が済んだ。仕様には段階 1 で何も移さない（`todo`、利用者が決めた）。1c（3 言語の新しい原稿 76 ページ、照合の問題 0、`website/` の土台、画像の WebP）が済んだ。1d（検査と訳の道具を新しい源に向けた。レビューの A 7 件はすべて直した）が済んだ。1e（手順と skills を切り替えた）が済み、段階 1 が終わった。段階 2 の設計 v2 ができた（2026-12-13。P-1〜P-8 は利用者が決めた）。2b（組む・集める・出す道具とワークフロー、公開の手順）が済み、**公開待ち**。公開は次のリリース 1.16.0 のときに行い、サイトも 1.16.0 から始める（利用者）。それまでこのブランチは `develop`・`main` に入れない。段階 3（API リファレンスとリリースの手順）の設計 v2 が決まった（2026-12-13。R-1〜R-6 は利用者が推奨のとおりに決めた。段階 5 は 1.16.0 のリリースの前に行う）。3b・3c（API リファレンスを作る道具、`site-build`、リリースの手順）と 3d（本物の Actions での試し。1 回で合格）が済み、段階 3 が終わった。段階 5（README をサイトへ）も済み、段階 4（仕様のページ。V-1〜V-3 は利用者が推奨のとおりに決めた）も済んだ（2026-12-13）。**残りは 1.16.0 のリリースでの公開だけ**
- 記録日: 2026-12-12
- 分類: ドキュメント（横断課題。機能追加ではない）
- 出所: [sdk-maintenance](../sdk-maintenance/README.md) の段階 5（項目 K）

## 要約

版ごとに丸写ししている `manual/<版>/`（16 版で 481 MB）と、生成物をコミットしている `docs/<版>/`（1.0 GB）を、1 つの源から組む Web のサイトに替える。
仕様の正本を 3 つの層に分ける: API リファレンス（ヘッダーと各言語の doc コメントから生成）、機能ごとの振る舞いを書く仕様のページ、使い方のガイド。
決まったこと: 源は同じリポジトリの `website/` に 1 つ（過去の版はタグから組む）、英語が正本（日本語・韓国語は使い方のガイドだけ）、GitHub Actions で組んで GitHub Pages に出す。Web は 1.16.0 から（企画では 1.15.0。2026-12-13 に利用者が変えた）。道具は Astro Starlight（段階 0 で確定。次点は Docusaurus）。各版は 1 回だけ組んで Release に添付し、目録から集めて出す。サイトに載せるのは新しい版から 3 つと `/latest/`。

## 次にすること

1. 1.16.0 のリリースで、段階 2 の公開（`agent-rules/workflows/release/workflow.md` のステップ 8 と、段階 2 の設計 v2 の 7 章）。サイトが開いたら、README の 4 つのリンクが届くことを見る
2. 同じリリースの PR で、段階 4 で足した自己テストが `site-build`（Linux）でも通ることを見る

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-12-12-manual-website-plan-v3.md](plans/2026-12-12-manual-website-plan-v3.md) | 企画（最新）: 何が問題か、決まったこと、3 つの層、道具と版の出し方、段階と段階 0 の確かめ、外すもの、影響を受けるもの |
| [plans/2026-12-12-manual-website-plan-v2.md](plans/2026-12-12-manual-website-plan-v2.md) | 企画の v2 |
| [plans/2026-12-12-manual-website-plan.md](plans/2026-12-12-manual-website-plan.md) | 企画の v1 |
| [plans/2026-12-13-stage3-design-v2.md](plans/2026-12-13-stage3-design-v2.md) | 段階 3 の設計（最新）: API を作る道具と中身の検査、`site-build` の作り替え、`release.json` を進める手順、release のワークフロー、決まったこと R-1〜R-6 |
| [plans/2026-12-13-stage3-design.md](plans/2026-12-13-stage3-design.md) | 段階 3 の設計の v1（Windows の図の事実に誤りがある。v2 の 11 章） |
| [reviews/2026-12-13-stage3-design-review-v1.md](reviews/2026-12-13-stage3-design-review-v1.md) | 段階 3 の設計のレビュー 1 回目（サブエージェントが故障を入れて試した。Codex。指摘はすべて v2 に入れた） |
| [results/2026-12-13-stage5-entry-documents.md](results/2026-12-13-stage5-entry-documents.md) | 段階 5: README（3 言語）をサイトへ向け、版の数字を書かない形にした。検査 13、レビュー |
| [results/2026-12-13-stage4-specification.md](results/2026-12-13-stage4-specification.md) | 段階 4: 仕様の 4 ページ、表を作る道具と検査、ガイドの直し、何で確かめたか、設計から変えたこと、残ること |
| [reviews/2026-12-13-stage4-implementation-review.md](reviews/2026-12-13-stage4-implementation-review.md) | 段階 4 の実装のレビュー（サブエージェントがソースと照らし、Codex が検査の穴を見た。A と B はすべて直した） |
| [plans/2026-12-13-stage4-design-v2.md](plans/2026-12-13-stage4-design-v2.md) | 段階 4 の設計 v2: 仕様のページ。約束はガイドに残し、OS を比べる表を記録とヘッダーから作る。[v1](plans/2026-12-13-stage4-design.md) |
| [reviews/2026-12-13-stage4-design-review-v1.md](reviews/2026-12-13-stage4-design-review-v1.md) | 段階 4 の設計 v1 のレビュー（サブエージェントと Codex） |
| [results/2026-12-13-stage3-api-and-release.md](results/2026-12-13-stage3-api-and-release.md) | 段階 3 の 3b〜3d: 作った道具、消したもの、確かめたこと、設計から変えたこと、本物の Actions での試し、残ること |
| [reviews/2026-12-13-stage3-implementation-review.md](reviews/2026-12-13-stage3-implementation-review.md) | 3b・3c のレビュー（サブエージェントが故障を入れ、1.16.0 のリリースを通して試した。Codex。A はすべて直した） |
| [plans/2026-12-13-stage2-design-v2.md](plans/2026-12-13-stage2-design-v2.md) | 段階 2 の設計（最新）: 組んで添付する仕事、目録、集めて出す仕事、古い版の帯、手順と戻し方、外への操作、決まったこと P-1〜P-8 |
| [plans/2026-12-13-stage2-design.md](plans/2026-12-13-stage2-design.md) | 段階 2 の設計の v1 |
| [results/2026-12-13-stage2b-tools.md](results/2026-12-13-stage2b-tools.md) | 段階 2 の 2b: 作った道具とワークフロー、手元の通し、設計から変えたこと、段階 3 への申し送り、リリースのときに確かめること |
| [reviews/2026-12-13-stage2b-review.md](reviews/2026-12-13-stage2b-review.md) | 2b のレビュー（サブエージェントが誤りと変異を入れて試した。Codex。B 16 件はすべて直した） |
| [reviews/2026-12-13-stage2-design-review-v1.md](reviews/2026-12-13-stage2-design-review-v1.md) | 段階 2 の設計のレビュー 1 回目（サブエージェントと Codex。A はすべて v2 で直した） |
| [plans/2026-12-12-stage1-design-v2.md](plans/2026-12-12-stage1-design-v2.md) | 段階 1 の設計（最新）: 機能 × OS のページ、見出しの id と節ごとの翻訳の記録、移すスクリプトと台帳、画像と版の印、検査と手順の作り替え。11 章に 1b〜1d で変えた所 |
| [plans/2026-12-12-stage1-design.md](plans/2026-12-12-stage1-design.md) | 段階 1 の設計の v1 |
| [results/stage1-ledger/ledger-record.md](results/stage1-ledger/ledger-record.md) | 段階 1 の 1b・1c: 単位に切る道具、ja・ko の当て方（コメントを除いて違うコードの塊 0）、行き先の表 `routes.toml`、仕様に移す節。移したもの、照合（問題 0、自己テスト 29 種）、画像、サイトの土台 |
| [results/2026-12-12-stage1e-switch.md](results/2026-12-12-stage1e-switch.md) | 段階 1 の 1e: 手順（verify-manual・write-manual・release）と skills の切り替え、レビューで足した道具（画像の変換、訳の order、仕様の下書き）、段階 1 の後に残るもの |
| [reviews/2026-12-12-stage1e-review.md](reviews/2026-12-12-stage1e-review.md) | 1e のレビュー（サブエージェントが写しで手順どおりにページを書いて試した。Codex。A 5 件と B 8 件はすべて直した） |
| [results/2026-12-12-stage1d-checks.md](results/2026-12-12-stage1d-checks.md) | 段階 1 の 1d: 作り替えた検査（`verify_manual.sh` の 10 項目、`check_site.py`、C の例と配布物の照合器）、訳の状態と差分の道具、確かめと自己テスト、分かっている限り、1e への申し送り |
| [reviews/2026-12-12-stage1d-review.md](reviews/2026-12-12-stage1d-review.md) | 1d のレビュー（サブエージェントと Codex。A 7 件と B 9 件はすべて直した） |
| [reviews/2026-12-12-stage1c-review.md](reviews/2026-12-12-stage1c-review.md) | 1c のレビュー（サブエージェントと Codex。A 10 件はすべて直した） |
| [reviews/2026-12-12-stage1b-review.md](reviews/2026-12-12-stage1b-review.md) | 1b のレビュー（サブエージェントと Codex。A 3 件はすべて直した） |
| [reviews/2026-12-12-stage1-design-review-v1.md](reviews/2026-12-12-stage1-design-review-v1.md) | 段階 1 の設計のレビュー 1 回目（サブエージェントと Codex。A はすべて v2 で直した） |
| [results/2026-12-12-stage0-prototype.md](results/2026-12-12-stage0-prototype.md) | 段階 0（Actions の上の試作）の結果: 9 つの確かめ、測った数、企画への直し 4 つ |
| [reviews/2026-12-12-manual-website-plan-review-v1.md](reviews/2026-12-12-manual-website-plan-review-v1.md) | 企画のレビュー 1 回目（サブエージェントと Codex。A はすべて v2 で直した） |
| [reviews/2026-12-12-manual-website-tool-review.md](reviews/2026-12-12-manual-website-tool-review.md) | 道具の選び方の見直し（Codex が一から選び、同じ結論。指摘は v3 に入れた） |

## 関連

- [sdk-maintenance](../sdk-maintenance/README.md) の項目 K（決定の記録）、J（配布の形と `dist/`・`docs/` の版ごとのコミット）、L（完了した課題をフォルダーごと消す目標。照合器が artifact を読まなくなるのが条件）、N3（前の版と公開面を比べる仕組み）
- [repository-size](../repository-size/README.md)（`docs/`・`manual/`・`dist/` の版ごとのコミット）
- [manual-integrity](../manual-integrity/README.md)（`verify_manual.sh` の 8 項目）
- `agent-rules/workflows/write-manual/`・`verify-manual/`・`release/`・`publish-site/`、`scripts/common/verify_manual.sh`、`scripts/<os>/check_manual_c_examples_<os>.py`
