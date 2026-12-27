引数: $ARGUMENTS

マニュアルの原稿は `website/src/content/docs/` にある（英語が正本。`ja/`・`ko/` が訳）。版のフォルダーは無く、成果物の版は `website/release.json` が持つ。以下の手順を実行してください。

1. `$ARGUMENTS` を解析する
   - `lang=ja` または指定なしは出力言語を日本語、`lang=en` は英語として扱う
   - `--strict` が含まれていれば警告も停止扱いにする
   - `version=X.Y.Z` が含まれていれば、凍結した版を照らす依頼として扱う（下の「凍結した版を照らす」）。今の原稿の検査には版を渡さない

2. 原稿の検査を実行する
   - `./scripts/common/verify_manual.sh` を実行する（`--strict` 指定時は `./scripts/common/verify_manual.sh --strict`）
     - 版の引数は渡さない。渡すと使い方の誤り（終了コード 2）で止まる
     - Python 3.10 以上が要る。.sh は bash で動く。bash の無い Windows では `py -3 scripts/common/verify_manual.py` を流す（中身は同じ）
   - スクリプトが次の 13 項目を検査し、終了コードで停止項目の有無を返す。正は `scripts/common/verify_manual.py` の頭の一覧で、下の表の項目の名と区分がそれと同じことは `scripts/common/tests/test_verify_manual.py` が確かめる（項目を足したら両方を直す）

   | # | 検査 | 区分 | 内容 |
   |---|---|---|---|
   | 1 | images | 停止 | ページが見せる画像が `website/public/` にある（サイトの根から `/images/...` で書く。大文字と小文字も照らす） |
   | 2 | unused images | 警告 | `website/public/images/` の画像を、どれかのページが見せている |
   | 3 | sample conformance | 警告 | 英語のページのコード例の識別子形の値・リソース名・引数ラベルが、サンプルアプリの画面のコードにある。画面のコードが見つからないことも警告 |
   | 4 | links and anchors | 停止 | ページへのリンクが届き、すべての `#` が行き先のページの id にある。訳の無いページへのリンクは英語のページで照らす（サイトが英語を出すため） |
   | 5 | artifact names | 停止 | 版の印を `release.json` の値で置き換えてから、成果物の名・Maven の座標・`dist/<release>/` の下の道が実在するか。数字で書いた版、`release.json` に無い印、括弧を誤った印も止める |
   | 6 | prose style | 警告 | ja が です・ます体、ko が 합니다体 か |
   | 7 | source format | 停止 | front matter と見出しの id のコメントの決まり、訳の決まり（`src` の書き忘れ、英語に無い id、合う節の形が英語と違う） |
   | 8 | translations behind | 警告 | 英語が変わって古くなった訳の節と intro、訳の無い節、訳の無いページ、節の順の違い |
   | 9 | overview features | 停止 | 概要（`index.md`）の機能の一覧で、OS ごとの最上段の項目のリンク先が、`guide/<os>/` の機能のページの集まりとちょうど同じか。訳は合う節なら止め、古い節なら注記（8 が警告する） |
   | 10 | specification | 停止 | ガイドのある機能すべてに仕様のページがあり、記録（`website/spec/<feature>.json`）・ガイド・C のヘッダーと合っている。下書きも止まる（`spec_pages.py` が照らす。中身は `write-manual` の仕様の節） |
   | 11 | version notes | 停止 | 概要（`index.md`）の「Version」に、`release.json` の版の見出しがある。作っている途中の先の版を、その上に書いてもよい |
   | 12 | frozen versions | 停止 | git に、`docs/<版>/` と `manual/<版>/` が新しく足されていない（サイトより前の 1.15.0 まで。`website/versions.json` の `before_website`） |
   | 13 | entry documents | 停止 | ルートの README（3 言語）が、凍結した `docs/` を案内していない、配布物やコマンドに版の数字を書いていない（リリースのときに直す手順が無いので、書くと古くなる）、リポジトリの中へのリンクが届く |

3. C の例と配布物を照らす
   - 次の 4 つを実行する。どれも版の引数は取らない（`website/release.json` を読む）。`python3` は Python 3.10 以上（Windows では `py -3`。`python` が Python 2 の機械がある）
     - `python3 scripts/android/check_manual_c_examples_android.py`
     - `python3 scripts/ios/check_manual_c_examples_ios.py`
     - `python3 scripts/mac/check_manual_c_examples_mac.py`
     - `python3 scripts/windows/check_manual_c_examples_windows.py`
   - 各機能のページの id `c-abi` の節（とその下の節）の C の例を、その OS の C ABI のヘッダーと照らす（網羅、宣言、3 言語の比べ、組み立て）。どの機能のページにも節が要る（外すものは `scripts/common/manual_c_examples_common.py` の `EXEMPT`、今は空）。検査 3 はサンプルアプリが Kotlin・Swift・C++ のため C の例を見ない
     - 3 言語の比べ: 合う訳がコメントを除いて英語と違えば失敗、古い訳なら警告（その訳が見せるコードも照らす）、訳の無い言語は飛ばす
     - compile は、Android は NDK の clang、iOS・macOS は Xcode の clang と SDK、Windows は Visual Studio がある所で走る。無い所では SKIP。`--require-compile` を付けると、無いことを失敗にする
   - 成果物の版に触れる変更（`release.json`、Android の依存の一覧）があれば、`python3 scripts/android/check_android_dist.py` も実行する（版を省くと `release.json` の版の `dist/<release>/android/` を照らし、マニュアルの依存の一覧が Module Metadata と合うかを見る。ほかの版を渡すと manual の項目が失敗する。古い版の dist をわざと照らすときだけ `--skip-manual`。ここで見るのは `manual` の行で、配布物を組んだ後にソースが変わっていれば落ちる `source` と `headers` は、リリースの前に組み直して通す）

4. 組んで照らす（Mac。Node 22.23.4 以上）
   - Node は `website/.nvmrc` の版を使う（`cd website && nvm use`。nvm が PATH に無ければ `export PATH="$HOME/.nvm/versions/node/v$(cat .nvmrc)/bin:$PATH"`）。既定のシェルの Node が古いと、Astro が「not supported」で止まる
   - `website/node_modules` が無い木（`git worktree` で取り出した木など）では、先に `npm ci` を流す
   - `website/` で `npm run check` を実行する（訳の状態の JSON を作り、`astro build` で組み、`scripts/check_site.py` で組み上がりを照らす）
   - 止めるもの: あるはずのページの集まりと違う、リンク・画像・スクリプト・スタイルシートの行き先が無い、`#` の行き先が本文の id に無い、版の外への道、仕様のページからほかの言語のガイドへのリンク（訳の無い節が英語へ行くのは正しい）、ガイドの題の下の仕様のページへのリンクの欠け、id の重なり、h1 が 2 つ以上、本文の見出しの id が原稿の id のコメントと違う、版の印の残り
   - 版の外への道は、版の一覧 `/native-toolkit/` だけを許す。API リファレンスは手元の組みには入らないので、入口の道が `website/api-roots.json` と同じことだけを見る（中身は、1 版にまとめるときに `--assembled` で見る）
   - Windows の手元では流さない（Mac で流す。`website/` を変えた PR では、Actions の `site-build` も、ステップ 2・4 と、ステップ 3 の C の例の照合器（compile を除く）を流す）

5. 結果を解釈してユーザーに提示する
   - スクリプトの出力をそのまま貼るのではなく、次の観点で整理する:
     - **今回の作業で作り込んだもの**と**前から残っているもの**を区別する
       - 判定方法: `git stash` などで作業を退けず、`git worktree add <一時フォルダー> <基のコミット>`（作業を始めたコミット。ブランチなら `git merge-base HEAD develop`）で木を取り出し、**その木の** verify-manual のワークフローに書かれたコマンドと引数で流して、差分を取る。終わったら `git worktree remove` で消す
       - 基の木がこの形（`website/`）より前なら、比べられないので、出たものはすべて今回の作業のものとして扱う
       - 前から残っているものは、今回の作業を止める理由にならない場合が多い
     - 停止項目は、修正するか・別途対応にするかをユーザーに確認する
     - 警告項目は、誤検出の可能性を添えて提示する（3・6 の既知の限界は下記）
     - 8 の訳の古さは止めない。訳を直すか古いまま残すかは write-manual の決まり（訳の扱い）で決める

6. 停止項目がある場合の確認
   - 「停止項目があります。どうしますか？」を確認する:
     - 修正する: 該当箇所を修正し、ステップ 2 へ戻る
     - 別途対応にする: `artifact/` に軽量な md として記録し、終了する
     - 無視して続行: そのまま終了する（リリース時に再度検出される）

## 凍結した版を照らす

出した版のマニュアルは、その版のタグにある（1.15.0 までは `manual/<版>/`、それより後はタグの `website/`）。今のスクリプトで古い版を照らす働きは無い。

- `git worktree add <一時フォルダー> <版のタグ>` で取り出し、その木の中で、**その版のときのスクリプトと使い方**で流す。使い方はその木の `agent-rules/workflows/verify-manual/workflow.md` に従う（1.15.0 のタグでは `./scripts/verify_manual.sh 1.15.0`。スクリプトの置き場所も版で違う）
- 終わったら `git worktree remove <一時フォルダー>` で消す
- 公開したもの（タグ、Release、`manual/<版>/`）は変えない。誤りが見つかったら、今の原稿で直し、`artifact/` に記録する。サイトに載せている版の誤りで、すぐ直すものは、新しい改訂として出す（`agent-rules/workflows/publish-site/workflow.md` の「出した版の文書を直す」）

## 検査の限界（提示時に必ず添えること）

### 検査 3 が検出できないもの

**マニュアル側が引数を「書き忘れた」場合は検出できません。**

サンプルアプリに存在する引数ラベルは、マニュアルがそれを省略しても「サンプルに実在する」
ため差分になりません。検出できるのは逆方向（マニュアルがサンプルにない値を書いた場合）だけです。

```
検出できる: マニュアルが displayMode: と書き、サンプルが使っていない
検出できない: サンプルが onPartialFailure: を使い、マニュアルが省略している
```

コールバックの網羅性は目視で確認してください。

### 検査 3 が対象にしないもの

表示用の文字列（`"Copied"` などの UI 文言）は検査しません。マニュアルが説明のために独自の
文字列を書くのは正当であり、全リテラルを対象にすると誤検出が 100 件を超えて実用に耐えません。

対象は次の 3 種類に限定しています。

- 識別子形リテラル（ドットを含む。`public.png` / `com.example.app.custom` など）
- リソース名引数（`forResource:` / `withExtension:` / `ofType:` / `named:` / `imageNamed:`）
- 引数ラベル

また、コードフェンスの言語がプラットフォームと一致するものだけを見ます
（iOS / macOS は `swift`、Android は `kotlin`、Windows は `cpp`）。
`xml` の AndroidManifest や `gradle` の設定はサンプルアプリのコードではないため対象外です。
訳のページは見ません（合う訳のコードは検査 7 が英語と同じことを求めるため）。

### 検査 5 が見ていないもの

成果物の名は `dist/<release>/` 全体のファイル名と照らします。iOS のページに macOS の成果物の名を書いても、
今は 4 OS ともライブラリの版が同じなので通ります。成果物の名がページの OS と合っているかは目視で確認してください。

### 検査 6 の誤検出

体言止めや箇条書きの断片を常体と誤認することがあります。指摘された行を必ず目視で確認して
から修正してください。

### 検査 9 が見ているもの

最上段の項目のリンク先だけを見ます。項目の内訳（子の箇条書き）が機能のページと合っているかは
目視で確認してください。

## 意図的な例外の登録

検査 3 で「利用者が自分の値に置き換える前提」の値を許容する場合は、
`agent-rules/workflows/verify-manual/SAMPLE_CONFORMANCE_IGNORE.txt` に追記します。

実際に動く操作の ID・パラメータ値は例外にしないでください。
サンプルアプリと乖離すると、コード例と画面キャプチャが一致しなくなります。

## 呼び出し元

このワークフローの実体は `scripts/common/verify_manual.sh`（中身は `verify_manual.py`）と、
C の例の 4 つの照合器、`website/` の `npm run check` です。次の 3 箇所から使われます。

- `/verify-manual`（単体起動。本ワークフロー）
- `agent-rules/workflows/write-manual/workflow.md` の検査のステップ（画像は原稿と一緒に置くので、書いた直後に流せる）
- `agent-rules/workflows/release/workflow.md` ステップ 3 のリリース前チェックリスト
