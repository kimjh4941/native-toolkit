# 段階 1 の 1d（検査と訳の道具を新しい源に向ける）

- 日付: 2026-12-12
- 出所: [設計 v2](../plans/2026-12-12-stage1-design-v2.md) の 3.2・6.1〜6.3、[1c のレビュー](../reviews/2026-12-12-stage1c-review.md) で 1d に回した 2 つ
- レビュー: [1d のレビュー](../reviews/2026-12-12-stage1d-review.md)（下の表は、その指摘を直した後の形）
- 作業のブランチ: `feature/NTKIT-20`

## 作ったもの、直したもの

| ファイル | 中身 |
|---|---|
| `scripts/common/docs_source.py` | 節の形を読む `shape()`・`shape_differences()`（intro にも使う `shape_of`・`shape_compare`）を足した。見出しの段、コメントを除いたコードの塊（言語ごとの除き方。台帳の道具から移した `code_only`。`#` の言語は単引用符も文字列、cmake を除く）、画像、サイトの中へのリンクの行き先、外のサイトへのリンクのホスト、名前らしい行内コード（英語のものを訳がすべて持つ）。リンクの行き先は CommonMark の書き方（`<...>`、title 付き）で読む（`DEST`）。読めない書き方（閉じないコードの塊、参照形式のリンクの定義）は止める。括弧を誤った版の印を見つける `BROKEN_MARK`。ページの種類（概要、OS の index、移行、機能、仕様）と言語・OS を道から決める `classify()` を置き、ほかの検査はこれを使う（知らない場所のページは止める） |
| `scripts/common/translation_status.py` | 合う節と intro の形が英語と違えば止める。節の順が英語と違えば警告。`--diff <page>` で、古い節と intro ごとに、訳したときの英語（記録したハッシュを持つ最後のコミット。git が無ければ今の英語全体）から今の英語までの差分、今の訳、訳を直した後に書くハッシュを出す。訳の無い節も書くハッシュと一緒に出す。止めるものがあれば終了コード 1 |
| `scripts/common/verify_manual.sh`・`verify_manual.py` | 入口の名は保ち、中身を Python のファイルに分けた（Windows でも Python だけで流せ、テストできる）。版の引数はやめ、`website/release.json` を読む。古い使い方は理由を出して止める（下の表）。画像と dist の道は、ファイルシステムに聞かず文字どおり照らす（macOS と Windows は大文字と小文字を区別しないが、GitHub Pages は区別する） |
| `website/scripts/check_site.py` | 組み上がりの検査（下）。`npm run check` が組んでから流す |
| `website/src/content/docs/{,ja/,ko/}index.md` | 概要の機能の一覧の、OS ごとの最上段の項目を、その機能のページへのリンクにした（9 の項目が照らす）。ja・ko も同じに直し、`src` を付け直した |
| `scripts/common/manual_c_examples_common.py` と 4 つの照合器 | 各機能のページの id `c-abi` の節（とその下の節）の C の塊を読む。版の引数と `--require-examples` をやめた（どの機能のページにも節が要る。外すものは `EXEMPT` の表、今は空。表に無いページや節を持つページが載れば止める）。`c-abi` の見出しを失って下の節だけ残した訳は古いと見て、そのコードも照らす。網羅は注釈でなくコードに出る名前で数える |
| `scripts/android/check_android_dist.py` | 依存の一覧を `{,ja/,ko/}guide/android/index.md` の目印から読む。訳の無い言語と、目印のある英語の節を持たない訳は飛ばす（SKIP の行に出す）。照らす dist の版が `release.json` と違えば失敗。古い版の dist をわざと照らすときだけ `--skip-manual` |
| `scripts/common/c_abi_contract_common.py` | `Report` に `warn` を足した（古い訳の違いを、止めずに出すため） |
| `scripts/README.md` | 変えたスクリプトの使い方 |

### `verify_manual.sh` の項目

| # | 項目 | 扱い | 前（`manual/<version>/`）との違い |
|---|---|---|---|
| 1 | images | 止める | 画像の道はサイトの根から（`/images/...`）。ファイルは `website/public/`。大文字と小文字も照らす |
| 2 | unused images | 警告 | 新しい |
| 3 | sample conformance | 警告 | OS はページの道から。375 の値とラベルを見本と照らした。見本のファイルが見つからないことも警告 |
| 4 | links and anchors | 止める | ページをまたぐリンクも。訳が無いページへのリンクは英語のページで照らす（サイトが英語を出すため） |
| 5 | artifact names | 止める | 版の印を置き換えてから `dist/<release>/` と照らす。Maven の座標も `m2/` と照らす。数字で書いた版、`release.json` に無い印、括弧を誤った印、dist の下に無い道は止める |
| 6 | prose style | 警告 | 同じ |
| 7 | source format | 止める | 新しい。`docs_source` が読めること（id、front matter）と、`translation_status` が止めるもの |
| 8 | translations behind | 警告 | 前の「言語の対応」に替わる。古い節、訳の無い節、訳の無いページ、節の順の違い |
| 9 | overview features | 止める | 概要の機能の一覧の、OS ごとの最上段の項目のリンク先の集まりと、`guide/<os>/` の機能のページの集まりが同じ。訳は合う節なら止め、古い節なら注記 |
| 10 | spec markers | 止める | 新しい。`spec-todo` の印がガイドの節に届く |

前の 8 項目目（節の中のアンカー）は外した（1 ページ 1 OS になり、目次はサイトが作る）。

### `check_site.py`（組み上がり）

止めるもの: 組んだページが 0、あるはずのページの集まり（英語の下書きでないページ × 3 言語と 404）と違う、リンク・画像・スクリプト・スタイルシートの行き先が無い、`#` の id が行き先に無い、版の外への内部の道（`..` で版の外や組み上がりのフォルダーの外へ出る相対・絶対の道も。API リファレンスの 7 つの根だけは段階 1 で「未配置で許す」）、ページの中の id の重なり、h1 が 2 つ以上、本文の見出しの id が原稿の id のコメントと同じ順で同じでない（1c で 1d に回したもの）、版の印の残り（括弧を誤ったものも）。道は文字どおり照らす（大文字と小文字）。`#` の行き先は本文の中の id と `_top` に限る（テーマの id は数えない）。

## 確かめたこと

| 対象 | 結果 |
|---|---|
| `verify_manual.sh` | 今の原稿で止めるもの 0、警告 0 |
| `translation_status.py` | 48 ページ、合う節 1,094。形の違い 0（外のサイトへのリンクを日本語のページに替えた ja の所は、行き先ではなくホストを比べて通す）。`--diff` は一時的な git のリポジトリでテストした |
| `npm run check` | 73 ページ、参照 9,096、問題 0 |
| C の例の照合器 | 4 OS とも、前の照合器が `manual/1.15.0` から読んだ塊と、新しい原稿から読んだ塊が全機能で同じ。関数の数（Android 155、iOS 134、macOS 104、Windows 105）と組んだ例の数（17、18、17）も同じ。Windows の組み立ては Mac では SKIP（前と同じ） |
| `check_android_dist.py` | 本物の `dist/1.15.0` で全項目 OK（依存の一覧は原稿と Module Metadata が合う） |

自己テスト（すべて通る）:

| テスト | 数 | 足したもの |
|---|---|---|
| `website/scripts/test_check_site.py` | 18 種の誤り | 新しい。組み上がりの写しを壊し、写しそのものが通ることも先に確かめる。誤りごとに、出るはずの言葉で捕まえたかを見る（別の理由で落ちたら見逃し） |
| `scripts/common/tests/test_translation_status.py` | 35 | 新しい。止めるものと、それに似て通るもの（訳したコメント、外のサイトの日本語のページ）を組にした。intro の形、知らない場所のページ、閉じないコードの塊、参照形式のリンク、`--diff`（一時的な git のリポジトリ）、title 付きのリンク、行内コードの名前 |
| `scripts/common/tests/test_verify_manual.py` | 38 | 新しい。小さな作りの原稿を項目ごとに壊す。概要の一覧は、リンクの欠け、別の OS のページ、合う訳の欠け（止める）と古い訳の欠け（注記）を見る。大文字と小文字、外のサイトの画像、title 付きと `<...>` のリンク、括弧を誤った印、dist の下の道、サンプルとの一致、id の重なりと崩れた id コメント、合う訳の行内コードの名前 |
| C の例の照合器の 4 つ | Android 33、iOS 37、macOS 23、Windows 17 | 新しいページの形（`scripts/common/tests/manual_pages.py`。全関数は注釈でなく `(void)ntk_x;` で使う）。合う訳の違いは止め、古い訳の違いは警告、古い訳が見せるコードも名前を照らす、訳の無い言語は飛ばす、id `c-abi` でない「C ABI」の見出しは止める、見出しを失って下の節だけ残した訳のコードも照らす、注釈だけに出る名前は数えない、`EXEMPT` の誤り、止めの理由は正しい節を持つ 2 枚目のページを置いて言葉で照らす、MSBuild が無いときの `--require-compile` は失敗、古い引数は使い方の誤り |
| `test_check_android_dist.py` | 31 | 訳の無い言語と目印の節の無い訳は飛ばす、別の版の原稿なら失敗、`--skip-manual` なら SKIP |

## 設計との違い

[設計 v2 の 11 章](../plans/2026-12-12-stage1-design-v2.md) に移した（3.2 の形の比べ、6.1 の 9 の項目、6.3 の 2 つ、6.5）。要点:

- 6.5 は「1b〜1d は今の検査の横に新しいものを足す」としたが、1d は検査のスクリプトをその場で作り替えた。名と入口を保つ（6.1）ので、横に置くと同じ名の 2 つができるため。規則と手順（verify-manual・write-manual のワークフローと skills）は今の使い方（版の引数、`--require-examples`）のままで、1e でまとめて切り替える。それまでの間、このブランチで verify-manual の手順どおりに流すと、使い方の誤りで止まる（黙って通ることは無い）
- C の例の 3 言語の比べは、設計 6.3 のとおり 3.2 の決まりに合わせた。加えて、古い訳が英語と違うコードを見せているときは、そのコードも名前の照らしと組み立てにかける（3.2 の「見せているコードが照合器に通らない…古さに関係なく止める」）

## 分かっている限り

- C の例の照合器が塊の前に置く `#include` などの前置きは照合器のもので、ページのものではない。ページが書き忘れた include は、ここでは捕まらない（`manual_c_examples_common.py` の頭に書いた）
- 成果物の名は dist 全体のファイル名と照らす。iOS のページに mac の成果物の名を書いても通る（今は 4 OS とも 2.0.0 で、印の取り違えも区別できない）。OS ごとの版が分かれたら、ページの OS と成果物の OS を照らす
- `code_only` の `#` の言語では、引用の外の語の中の `#`（`${x#y}`、URL の `#frag`）も注釈の始まりと読む。そういう塊を書く前に見直す（`docs_source.py` に書いた）

## 1e への申し送り

- `check_android_dist.py` は版がずれると失敗する。release のワークフロー（`agent-rules/workflows/release/workflow.md` の「dist 整合（Android）」）は出す版で流すので合うが、その手順に「出す版は `website/release.json` と同じ」と、古い版の dist を照らすときの `--skip-manual` を書く

- verify-manual のワークフロー（版を選ぶ所、照合器の版の引数と `--require-examples`、8 項目の表、前の版との比べ）と skills の説明文
- write-manual（6.4）。英語を直したら、訳を直すか古いまま残すかを決め、`translation_status.py --diff` を見てから `src` を書く
- `npm run dev` の間は訳の状態が作り直されないこと（1c からの申し送り）
