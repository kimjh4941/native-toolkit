# 変えた機能のテストだけを流す — 結果

- 日付: 2026-12-14（実装は 2026-12-13〜14）
- 設計: [設計 v2](../plans/2026-12-13-feature-scoped-testing-design-v2.md)（G-1〜G-3 は利用者が推奨のとおりに決めた）
- レビュー: [実装のレビュー](../reviews/2026-12-13-feature-scoped-testing-implementation-review.md)
- 使い方: `scripts/README.md`「The tests of one feature」

## 1. できたもの

| もの | 中身 |
|---|---|
| `scripts/common/test_feature.py` | 入口。`--feature`・`--changed`・`--since` から、流すものを決めて（`plan`）、OS のスクリプトを呼び、結果を 1 つにまとめる（`run`） |
| `scripts/common/feature_names.py`・`test_features.json` | 名前から機能を読む決まりと、その例外の表。書き忘れと、もう要らない項目は自己テストが失敗にする |
| Android `test_android.sh --feature` | 判定は `android_selection.py`。C ABI の GoogleTest は、機能の組だけを外す引数（`ntkSkipSuites`）で分ける |
| iOS `test_ios.sh --feature` | サンプル、`--capi`、`--capi-ui` の 3 つとも。C ABI の往復の UI テスト 1 クラスを、機能ごとの 7 クラスに分けた（中身は同じ） |
| macOS `test_mac.sh --feature` | 単体テストは外さない。`--capi`・`--capi-ui` はいつも全部（短いため） |
| Windows `test_windows.ps1 -Feature` | 書いただけ。**Windows ではまだ流していない** |
| 抜けの検査 | 今あるテスト・選んだもの・流れたもの・基準を照らす。照らす基準が無いこと、消えたテスト（流さない機能のものも）は失敗。流していないものは `[not run]` の行で言う |
| `.github/workflows/script-tests.yml` | 選び方の自己テストを、pull request のたびに流す。サイトの組み立てとは別にした（これが落ちてもサイトの公開を止めない） |

## 2. 本物の端末での確かめ

| OS と端末 | 流したもの | 結果 |
|---|---|---|
| Android エミュレーター（API 35） | 全件 | 649 件合格、1 件は対象外（32 ビットの ABI）。47 分。基準を取り直した |
| 同じ | 入口から `--feature Share`・`--feature Dialog` | 466 件・460 件合格。Dialog は 12.7 分 |
| iOS シミュレーター（iPhone 17、iOS 26.2） | `--capi`・`--capi-ui` の全件 | 合格。名の基準（474 件と 59 件）を初めて作った |
| 同じ | 入口から `--feature Dialog`（C ABI、C ABI の UI、サンプルと単体） | 4 件・29 件・630 件合格。合わせて約 30 分。サンプルは 1 回目に 1 件落ち（3 章の `didReceive`）、直してから流し直した |
| macOS 15 の VM | `--capi` の全件 | 合格。名の基準（315 件）を初めて作った |
| 同じ | 入口から `--feature Dialog`（サンプルと単体、C ABI、C ABI の UI） | 600 件、C ABI は合格、28 件合格。合わせて 22 分 |
| Windows | — | 流していない（機械が無い） |

Dialog で比べると、Android は 47 分が 13 分に、iOS は約 3 時間（1 台の全件、2026-12-13 の測り直し）が約 30 分になる。Android では、一覧に書いていないテストのクラスを足すと、端末に触れる前に止まることも確かめた。

## 3. 確かめて見つけたもの

| 見つけたもの | 扱い |
|---|---|
| Android のエミュレーターの基準に、2026-10-10 にわざと消したテストが 2 件残っていた（`ExistingShareApiTest`）。新しい照合が、最初の本物の実行で見つけた | 全件を流して取り直した。差分はこの 2 件だけ |
| `ShareUiTest#s18` がときどき落ちる。共有のシートが下の画面を隠す前に、状態の文字を読めるかの競争だった（単独で 12 回中 8 回失敗） | 先に 1 回閉じて番号を読む形に直した（12 回中 0 回） |
| C ABI の `NotificationEvent.TheDefaultTap…` がときどき落ちる。通知を払う操作を、同じ速さで 2 回だけ試していた（3 回中 1 回失敗） | 速さを変えて 4 回まで試す（8 回中 0 回。うち 2 回は最初の速さでは払えていない） |
| ランナーの変異の確かめ（iOS・macOS）のうち 10 件が、もう無い行を書き換えようとしていて、何も確かめていなかった | 直した。変異の文がランナーに無ければ失敗する自己テストを足した |
| iOS の実機の経路が、許可した計画の読み取り専用の写しに替わることの自己テストが、後から足した C ABI の経路だけを見ていた（守りそのものは両方に残っていた） | 両方を見る形にし、変異も足した |
| 全件の Android が、置き場所を移した自己テストを古い名で呼んでいて、必ず失敗していた。N30（macOS のレビューの置き場所）も同じ回に直した | 設計 4 章のとおり |
| `NotificationDelegateRouter` の `didReceive` のテストがときどき落ちる。main に渡した仕事と、呼ばれた数を読むことの競争だった。iOS のサンプルの Dialog の実行で 630 件中 1 件落ちた | 呼ぶことと数えることを同じ `MainActor.run` の中にした（iOS で 60 回くり返して 0 回）。同じ形の macOS のテストも直した |
| iOS の `--capi` の全件が、2026-11-30 から流せなかった（`30a6a18c` の守りが、テストの出力先への組み立てを断っていた） | 守りに、テストの出力先の中だけを足し、自己テストも足した |

## 4. 設計との違い

| 設計 | 実装 | 理由 |
|---|---|---|
| 4 つの OS が同じ `feature_names.py` を使う | iOS と macOS のランナーは、自分のクラスの表と `ALSO_FEATURES` を持ったまま。自己テストが JSON の表と照らす | macOS の VM に渡すファイルを増やさない（渡す物はハッシュで確かめている） |
| Android の今のテストは、ビルドしたものの一覧から | ソースから読む（サンプルの `@Test`、GoogleTest の `TEST_F`）。読めない `@Test` があれば止まる | 端末に触れる前に止められる。一覧を 2 つ（`UI_CLASSES`・`HOST_STATE_CASES`）持つことは変わらない |
| iOS の契約の照合 | `--feature` のときは、Debug のライブラリを `--debug-library` で照らす | Debug のフレームワークは Swift の名（`_$s…`）も 1107 個出す。配布物を組まない実行では Release が無い |
| C ABI の名の基準 | 機種ごとでなく、OS に 1 つ（`test_ios.capi.names.json`・`test_ios.capi-ui.names.json`・`test_mac.capi.names.json`） | 名は機種で変わらない |
| 公開面を変えたら全機能 | 公開関数の一覧（`.map`・`.exp`・`.def`）だけなら、Dialog・契約の照合・配布物の確かめ | 関数を足すたびに変わるファイルなので、全機能では毎回全件になる。足した関数の機能は、一緒に変わるソースの道が決める |
| 配布物の確かめは、要るときに自動で足す | macOS と Windows は、それを流すスクリプトが無い。要るのに済んでいなければ失敗になり、手で済ませて `--skip mac-dist`・`--skip windows-dist` と言う | 手順は `plan` が出す |

## 5. 残ったこと

- **Windows**: Windows の機械で `-Feature Dialog` を流すこと。判定の式は、ソースと基準の 89 件で照らしてある
- 選ぶ仕組みそのもの（`scripts/common/` の 3 つ、OS のランナー）を変えると、使う OS すべての Dialog の実行を求められる。Windows の PC が手元に無いときは `--skip windows` と書き、結果に残る
- 実機（iPhone、Pixel）では流していない。実機で 1 つの機能だけを流すときは、今までどおり `test_ios.sh --dry-run` の許可から
