# 機能を足す前の整備（全 OS）

- 記録日: 2026-12-06
- 分類: 横断課題（整備。機能追加ではない）
- 状態: 進行中（段階 1・1b・2・3・4・4b は済んだ。段階 5（K）は中身が済み、1.16.0 での公開を待っている。段階 6 も F と G が済んだ。N36 も済んだ（2026-12-19）。H も済んだ（2026-12-26）。残りは [残りの計画](plans/2026-12-27-remaining-maintenance-plan.md) の順に行い、全部終えてから 1.16.0 を出す（利用者の決定、2026-12-27））
- 関連: 下の表の各トピック、[iOS の終わりの記録](../ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) と [macOS の終わりの記録](../macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) の 3 章、[android-c-abi](../android-c-abi/README.md) の 5 章の「小さな残り」

## なぜ今やるか

native-toolkit は OS の基盤の SDK になるので、機能を足す前に、今あるものを整える（利用者の方針。2026-12-06）。
1.15.0 で全 OS の C ABI がそろい、進行中の大きな課題は無い。規則・記録・テストの口・配布の形の古さや抜けは、
機能を足すたびに写されて広がるので、今のうちに直す。

## 順番

段階 8 までの記録。**2026-12-27 からの順番は[残りの計画](plans/2026-12-27-remaining-maintenance-plan.md)が正本**で、下の表の「未」と「残る」はそちらの段階で行う（段階の番号は別の数え方）。

| 段階 | 項目 | この順にする理由 | 状態 |
|---|---|---|---|
| 1 | A | 小さく、後の段階が読む記録を先に正しくする | 済み（2026-12-06） |
| 1b | S（scripts/ の整理） | 利用者の依頼（2026-12-12）。64 個が平らに並び、データと名前の決まりが崩れていた | 済み（2026-12-12、`5ed37813`） |
| 2 | B、L の運用の規則 | これからの作業はすべて規則に従って書かれる。古い規則のままだと、整備の中で書くコードがまた 1.x の形になる。L もワークフローを書き換えるので、同じ回で行うと手戻りが少ない（利用者の決定、2026-12-12） | 済み（2026-12-12、`95264953`。レビューは `reviews/2026-12-12-stage2-rules-review.md`） |
| 3 | C | 進行中のトピックが無い今が時期（途中で分けると参照が崩れる）。D の仕分けもこの後の方が読みやすい | 済み（2026-12-12、`7f628f99`） |
| 4 | D | 未決の項目を、利用者に 1 回でまとめて尋ねる形にする。E と I の中身はここで決まる | 済み（2026-12-12。[仕分けの表](results/2026-12-12-stage4-triage.md)） |
| 4b | L の畳む部分（ios-c-abi・android-c-abi・macos-c-abi） | D で終わりの記録の未決を片付けてから畳むと、畳んだ後に掘り返さない。K の仕様のページは設計書の最終版から書くので、先に畳むと読み違えない（利用者の決定、2026-12-12） | 済み（2026-12-12。保存のコミット `7668e5fc`、タグ `records/<topic>`） |
| 5 | K（マニュアルの Web 化と仕様のページ。[manual-website](../manual-website/README.md)） | F・E・J は K の形（API リファレンスの載せ方、マニュアルの置き場、版ごとのコミット）に合わせるので、それより先にする。まず版の扱い・言語・源の置き場所と公開先を利用者と決める（利用者の決定、2026-12-12） | 進行中（2026-12-12 に企画の Q1〜Q6 を決め、段階 0 の試作が済んだ。道具は Starlight で確定。2026-12-13 に段階 1〜5 が済んだ。残りは公開だけで、1.16.0 のリリースのときに行う。今の状態は manual-website の README） |
| 6 | F、G | Mac で行え、公開物の形を変えない。G は E の版の確かめを速くする | 済み（F は 2026-12-13、G は 2026-12-14。G の[結果](../feature-scoped-testing/results/2026-12-14-feature-scoped-testing-result.md)。Windows の機械での G の確かめも 2026-12-14 に済んだ。[Windows の結果](../feature-scoped-testing/results/2026-12-14-feature-scoped-testing-windows-result.md)） |
| 7 | E | 直すと dist と `.swiftdoc` が変わり、`unity-native-plugin` の確かめにも響くので、まとめて 1 つの版にする | Mac の側は済み（2026-12-19。4 つの OS とも 2.0.1。[結果](results/2026-12-19-stage7-e-result.md)）。Windows の組み立て・全件・ASan も合格（2026-12-21。[結果](../memory-sanitizers/results/2026-12-14-windows-asan-result.md) の 7 章）。`dist/1.16.0` の組み立てと、1.16.0 での公開が残る |
| 8 | H → I | Windows の機械が要る。機械が使えるときは、段階に関係なく H を先に差し込む（基盤の SDK で、C ABI のメモリの誤りは利用者のアプリを壊すため） | H は済み（2026-12-15。[結果](../memory-sanitizers/results/2026-12-14-windows-asan-result.md)）。I は未 |
| 9 | J | 配布の形を変えると dist・照合・マニュアル・`unity-native-plugin` のすべてに響く。規則・テスト・文書が整ってから、全 OS をまとめて測って決める | 済み（2026-12-29。機能ごとに分けない。[設計](designs/2026-12-29-stage5-distribution-design-v2.md)） |

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-12-06-sdk-maintenance-items.md](plans/2026-12-06-sdk-maintenance-items.md) | 項目: 整備の項目 A〜L（2026-12-06 の棚卸しと、その後に足したもの）、新しく見つけた項目 N1〜 |
| [plans/2026-12-14-windows-agent-tasks.md](plans/2026-12-14-windows-agent-tasks.md) | 依頼: Windows 端末の agent が行うこと（G の Windows の分などの確かめと、H）。手順・合格の条件・尋ねること |
| [plans/2026-12-19-windows-agent-tasks-e.md](plans/2026-12-19-windows-agent-tasks-e.md) | 依頼: Windows 端末の agent が段階 7（E）を H に取り込んで確かめること（作業 3）と、1.16.0 の Windows の配布物（作業 4。保留） |
| [plans/2026-12-27-remaining-maintenance-plan.md](plans/2026-12-27-remaining-maintenance-plan.md) | 計画: 残りの項目の順番、完了の線引き、決めること。Windows は最後、リリースは全部終えてから |
| [designs/2026-12-27-api-compare-and-release-check-design-v1.md](designs/2026-12-27-api-compare-and-release-check-design-v1.md) | 設計: 前のリリースと公開の API を比べる仕組み（N3）、リリースの検査の 1 つの口とテストの記録（N38 の K3） |
| [designs/2026-12-28-checkers-without-artifact-design-v1.md](designs/2026-12-28-checkers-without-artifact-design-v1.md) | 設計: C ABI と C++ の照合器が artifact の文書を読むのをやめる（N31）。検査ごとの行き先 |
| [designs/2026-12-27-one-person-steps-design-v1.md](designs/2026-12-27-one-person-steps-design-v1.md) | 設計: AI なしでも一人で回せる最小の手順（N38）。リリースの検査の 3 つの区分と、作るもの・消すもの |
| [designs/2026-12-28-stage3-product-code-design-v1.md](designs/2026-12-28-stage3-product-code-design-v1.md) | 設計: 段階 3 の製品のコードの直し（N2・N24・N9・N7・N8・N4・N20・N21）。済み（2026-12-28） |
| [designs/2026-12-28-stage4-tests-and-environment-design-v1.md](designs/2026-12-28-stage4-tests-and-environment-design-v1.md) | 設計: 段階 4 のテストと環境（N17・N25・N26・N28）。iOS の実機のほかは済み（2026-12-28。[実装のレビュー](reviews/2026-12-28-stage4-implementation-review.md)） |
| [results/2026-12-06-sdk-maintenance-log.md](results/2026-12-06-sdk-maintenance-log.md) | 記録: 決定・作業・見つけたことを日付の順に |
| [designs/2026-12-29-stage5-distribution-design-v2.md](designs/2026-12-29-stage5-distribution-design-v2.md) | 設計: 段階 5 の配布の形（J・N10・N12・N16）。測った数と決定 H1〜H8。Windows の分と、古い版を消すこと（H3）のほかは済み（2026-12-29。[設計のレビュー](reviews/2026-12-29-stage5-distribution-design-review-v1.md)、[実装のレビュー](reviews/2026-12-29-stage5-implementation-review.md)） |
| [results/2026-12-12-stage4-triage.md](results/2026-12-12-stage4-triage.md) | 段階 4: 終わりの記録に残した 51 件の仕分けと利用者の決定 |
| [results/2026-12-19-stage7-e-result.md](results/2026-12-19-stage7-e-result.md) | 段階 7 の E: 公開面の文書の直しと版 2.0.1。確かめと気づいたこと（設計は [v2](designs/2026-12-19-stage7-e-design-v2.md)、レビューは `reviews/` の 2026-12-19） |
| [results/2026-12-19-n36-api-entry-pages.md](results/2026-12-19-n36-api-entry-pages.md) | N36: Doxygen の API リファレンスの入口のページ。確かめとレビュー |
| [results/2026-12-13-stage6f-windows-api-reference.md](results/2026-12-13-stage6f-windows-api-reference.md) | 段階 6 の F: Windows の API リファレンスを C++ と C に分けた。確かめとレビュー |
| `reviews/` | 段階ごとのレビュー |

## 章の行き先

2026-12-12 に、項目の表と記録を README から移した（段階 3）。ほかの文書の「sdk-maintenance の README の N1」「同じ README の K」のような参照は、項目のファイルの同じ記号で引ける。この README には状態・順番・文書だけを置く。

| README の節 | 今の場所 |
|---|---|
| 整備の項目（2026-12-06 の棚卸し。A〜L） | [plans/2026-12-06-sdk-maintenance-items.md](plans/2026-12-06-sdk-maintenance-items.md) |
| 新しく見つけた項目（2026-12-06 の調査。N1〜） | [plans/2026-12-06-sdk-maintenance-items.md](plans/2026-12-06-sdk-maintenance-items.md) |
| 記録 | [results/2026-12-06-sdk-maintenance-log.md](results/2026-12-06-sdk-maintenance-log.md) |
