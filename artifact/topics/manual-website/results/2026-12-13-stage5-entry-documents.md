# 段階 5（入口の README をサイトへ向ける）

- 日付: 2026-12-13
- 出所: [企画 v3](../plans/2026-12-12-manual-website-plan-v3.md) の段階 5、[段階 3 の設計 v2](../plans/2026-12-13-stage3-design-v2.md) の R-5（1.16.0 のリリースの前に行う）
- `docs/README.md`・`manual/README.md`・`scripts/README.md`・`agent-rules` は段階 3 で済んでいる

## したこと

- ルートの README（3 言語）のマニュアルと API リファレンスへの案内を、サイト（`/latest/` と版の一覧）に向けた。サイトが開くまでの間と、リポジトリの中で見る人のために、原稿へのリンクも並べた（R-5）
- **版の数字を書かない形にした。** 配布物の名・場所、ビルドの例、対応 OS の見出しに 1.15.0 や 2.0.0 が各言語 15 か所ほどあり、リリースの手順のどこにも「README の版を上げる」が無かった。`<version>`・`<library version>` と書き、今の版は GitHub の最新の Release と `website/release.json` を指す
- `verify_manual.sh` に検査 13（entry documents、止める）を足した: README が凍結した `docs/`・`manual/` の版を案内していない、配布物やコマンドに版の数字が無い、リポジトリの中へのリンクと見出しへのリンクが届く。過去の版は `docs/README.md` を通して案内する
- 元からあった誤りを直した: Windows のビルドの例に `-r` と `-Package` が無く、書いてある配布物ができなかった。Android の必要環境の JDK 11 では今の Gradle が動かない（17 以降）
- `results/stage1-ledger/README.md` を `ledger-record.md` に名を変えた（入口の README ではなく記録。20 KB を超えていて、リリースのチェックで止まる所だった）

## 確かめたこと

- `verify_manual.sh` は停止 0・警告 0（`site-build` の仕事 `build` と同じ取り出しの写しでも）
- 検査 13 の自己テスト: 古い書き方 14 種がそれぞれ止まり、凍結した文書への案内と `<version>` の形は通る
- サイトへの 4 つのリンクは、公開まで開かない

## レビュー

Codex（読むだけ）1 本。文書の変更と小さい検査 1 つなので、1 本にした。A は無い。B 4 件（検査 13 の見落としと誤報、上の元からの誤り 2 つ）と C 2 件（見出しへのリンク、`verify_manual.sh` の使い方の例）は直した。C 1 件（過去の版の文書への直のリンクも止まる）は意図どおり: 過去の版は `docs/README.md` を通す。
