# マニュアルの Web 化と仕様のページ

- 状態: 企画は v3（2026-12-12）。版・言語・置き場所と公開先、企画の Q1〜Q6（道具は Astro Starlight など）を利用者が決めた。次は段階 0
- 記録日: 2026-12-12
- 分類: ドキュメント（横断課題。機能追加ではない）
- 出所: [sdk-maintenance](../sdk-maintenance/README.md) の段階 5（項目 K）

## 要約

版ごとに丸写ししている `manual/<版>/`（16 版で 481 MB）と、生成物をコミットしている `docs/<版>/`（1.0 GB）を、1 つの源から組む Web のサイトに替える。
仕様の正本を 3 つの層に分ける: API リファレンス（ヘッダーと各言語の doc コメントから生成）、機能ごとの振る舞いを書く仕様のページ、使い方のガイド。
決まったこと: 源は同じリポジトリの `website/` に 1 つ（過去の版はタグから組む）、英語が正本（日本語・韓国語は使い方のガイドだけ）、GitHub Actions で組んで GitHub Pages に出す。Web は 1.15.0 から。道具は Astro Starlight（段階 0 で確定。次点は Docusaurus）。各版は 1 回だけ組んで Release に添付し、目録から集めて出す。サイトに載せるのは新しい版から 3 つと `/latest/`。

## 次にすること

1. 段階 0（GitHub Actions の上の試作。企画 v3 の 5.1 の 9 つを確かめ、道具を確定する）。ワークフローを置くことと Pages を有効にすることは外に出る操作なので、利用者の許可を得てから

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-12-12-manual-website-plan-v3.md](plans/2026-12-12-manual-website-plan-v3.md) | 企画（最新）: 何が問題か、決まったこと、3 つの層、道具と版の出し方、段階と段階 0 の確かめ、外すもの、影響を受けるもの |
| [plans/2026-12-12-manual-website-plan-v2.md](plans/2026-12-12-manual-website-plan-v2.md) | 企画の v2 |
| [plans/2026-12-12-manual-website-plan.md](plans/2026-12-12-manual-website-plan.md) | 企画の v1 |
| [reviews/2026-12-12-manual-website-plan-review-v1.md](reviews/2026-12-12-manual-website-plan-review-v1.md) | 企画のレビュー 1 回目（サブエージェントと Codex。A はすべて v2 で直した） |
| [reviews/2026-12-12-manual-website-tool-review.md](reviews/2026-12-12-manual-website-tool-review.md) | 道具の選び方の見直し（Codex が一から選び、同じ結論。指摘は v3 に入れた） |

## 関連

- [sdk-maintenance](../sdk-maintenance/README.md) の項目 K（決定の記録）、J（配布の形と `dist/`・`docs/` の版ごとのコミット）、L（完了した課題をフォルダーごと消す目標。照合器が artifact を読まなくなるのが条件）、N3（前の版と公開面を比べる仕組み）
- [repository-size](../repository-size/README.md)（`docs/`・`manual/`・`dist/` の版ごとのコミット）
- [manual-integrity](../manual-integrity/README.md)（`verify_manual.sh` の 8 項目）
- `agent-rules/workflows/write-manual/`・`verify-manual/`・`release/`、`scripts/common/publish_docs.sh`、`scripts/common/verify_manual.sh`、`scripts/<os>/check_manual_c_examples_<os>.py`
