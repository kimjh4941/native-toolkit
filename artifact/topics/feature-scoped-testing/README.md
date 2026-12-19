# 変えた機能のテストだけを流せるようにする（全 OS）

- 記録日: 2026-10-10
- 分類: テスト基盤（横断課題）
- 状態: 完了（2026-12-14。Windows の機械でも同じ日に確かめた。[結果](results/2026-12-14-feature-scoped-testing-result.md)、[Windows の結果](results/2026-12-14-feature-scoped-testing-windows-result.md)、[設計 v2](plans/2026-12-13-feature-scoped-testing-design-v2.md)、[設計のレビュー](reviews/2026-12-13-feature-scoped-testing-design-review-v1.md)、[実装のレビュー](reviews/2026-12-13-feature-scoped-testing-implementation-review.md)。sdk-maintenance の段階 6 の G）
- 関連: [feature-split-distribution](../feature-split-distribution/README.md)（機能ごとの配布物。境目が同じ）、[android-c-abi](../android-c-abi/README.md)（2b のレビューの対処で、関係するテストだけを流して確かめた）

## 何が問題か

全件の実行は時間がかかり、端末も占有する（iOS は 1 台で約 3 時間、Android は 1 台で 44〜56 分。2026-12-13 に測り直した）。利用者の方針は「全件は本当に要るとき（DoD、基準の取り直し）だけ。ふだんは変えたところに関係するテストだけ」（2026-10-10）。今は、関係するテストを人（エージェント）が毎回選んで、絞り込みの引数を手で組み立てている。機能の名前、または変えたファイルから、その機能のテストをまとめて流せる口があれば、選び漏れが減り、早く確かめられる。機能が増えるほど効く。

## できたもの

`scripts/common/test_feature.py` に機能の名前（`--feature Share`）か変えたファイル（`--changed`・`--since <コミット>`）を渡すと、OS ごとのテストをまとめて選んで流し、結果を 1 つにまとめる。使い方は `scripts/README.md`「The tests of one feature」、決めたことと理由は設計 v2、設計との違いと残ったことは結果にある。

## 始める前の案

2026-10-10 の案と、その時の各 OS の絞り込みの表は、設計 v2 に引き継いだので、ここからは消した。元の文は git の履歴にある（`git show eec30173:artifact/topics/feature-scoped-testing/README.md`）。
