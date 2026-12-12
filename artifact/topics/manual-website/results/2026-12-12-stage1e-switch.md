# 段階 1 の 1e（手順と skills を新しい源に切り替える）

- 日付: 2026-12-12
- 出所:
  - [設計 v2](../plans/2026-12-12-stage1-design-v2.md) の 6.4・6.5
  - [1d の記録](2026-12-12-stage1d-checks.md) の「1e への申し送り」
- レビュー: [1e のレビュー](../reviews/2026-12-12-stage1e-review.md)
- 作業のブランチ: `feature/NTKIT-20`

これで段階 1 は終わる（6.5）。規則・手順・照合器が、どれも `website/src/content/docs/` を向く。

## 変えたもの

| ファイル | 中身 |
|---|---|
| `agent-rules/workflows/verify-manual/workflow.md` | 版を選ぶ所と版の引数をやめた。`verify_manual.sh` の 10 項目、C の例の 4 つの照合器（版の引数も `--require-examples` も無い）、`npm run check` を流す。作り込んだものと前から残るものの区別は `git worktree` で取り出した基のコミットで流して比べる。凍結した版は、そのタグを取り出して、そのときのスクリプトと手順で照らす。write-manual からも呼ぶ（画像は原稿と一緒に置くため） |
| `agent-rules/workflows/write-manual/workflow.md` | 版のフォルダーを写す所、`manual/<version>/` を読む・書く所、index と README を版ごとに直す所、`publish_docs.sh` で公開する所をやめた。代わりに、機能 × OS のページ、front matter、id の決まり（一度出したら変えない）、C ABI の節、版の印、リンクと画像（可逆の WebP）、仕様の `spec-todo`、訳の扱い（`translation_status.py --diff` を見てから `src` を書く）、概要の機能一覧のリンク、検査、dev のサーバーの起動し直し |
| `agent-rules/workflows/release/workflow.md` | ステップ 3 の manual・manual 整合・dist 整合（Android）の行と、前のリリースとの比べ方。release の作り替え（`release.json` を進める、`publish_docs.sh`）は段階 3 のまま |
| `.claude/skills/verify-manual`・`write-manual`、`.codex/skills/write-manual`（`SKILL.md` と `agents/openai.yaml`） | 説明文を新しい形に。`version=1.9.0` の例をやめた |

レビューの指摘で、道具も直した（手順の文だけでは守れないもの）:

| ファイル | 中身 |
|---|---|
| `scripts/common/convert_manual_images.py`（新しい）と自己テスト 6 件 | 足す画面の写しを可逆の WebP にし、戻した画素が PNG と同じことを確かめ、道具の版・寸法・SHA-256 を出す。16 ビット・パレット・グレー・インターレースの PNG、URL にならない名、既にある WebP は止める |
| `scripts/android/check_android_dist.py` | 版を省くと `release.json` の版を照らす（前は `dist/` の最大の版） |
| `scripts/common/translation_status.py` | 訳の `sidebar.order` が英語と違えば止める（言語でサイドバーの並びが変わるため） |
| `scripts/common/verify_manual.py` | 仕様のページが下書き（`draft: true`）でなければ spec markers が止める（段階 4 で外す） |
| `scripts/common/tests/test_verify_manual.py` | verify-manual のワークフローの表の項目の名と区分が、スクリプトの一覧と同じことを確かめる |

## 確かめたこと

- `translation_status.py --diff` の流れを、一時的な写しで試した。src の無い新しい訳に対して、ERROR を並べたうえで、節ごとに書く `src` と intro のハッシュを出す。write-manual の手順はこの流れで書いた
- レビューのサブエージェントが、写しで write-manual の手順どおりに新しい機能のページと ja・ko の訳を書き、`verify_manual.sh`・C の例の照合器・`npm run check` が通るところまで進めた。詰まった所は直した（[1e のレビュー](../reviews/2026-12-12-stage1e-review.md)）
- 直した後: `verify_manual.sh` は止めるもの 0・警告 0、訳は合う節 1,094、`npm run check` は 73 ページ・問題 0、共通の自己テスト 5 ファイルと `test_check_android_dist.py` が通る

## 段階 1 の後に残るもの

- 段階 2: サイトを GitHub Actions で組んで出す。API リファレンスを置き、`check_site.py` の `UNPLACED_API` の例外を外す
- 段階 3: release のワークフローに `release.json` を進める手順を入れ、`publish_docs.sh` が `manual/<版>/` を求める所を直す。それまで新しい SDK の版は出さない
- 段階 5: 入口の文書（`README.md` と ja・ko、`docs/README.md`、`manual/README.md`）をサイトに向ける
