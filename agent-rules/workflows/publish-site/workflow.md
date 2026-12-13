引数: $ARGUMENTS

文書のサイト（https://kimjh4941.github.io/native-toolkit/ ）を公開する手順。製品の版を足す、出した版の文書を直す、戻す、の 3 つに使う。

- 1 つの版は、文書用のタグ `docs/<版>-<番号>`（例: `docs/1.16.0-1`）から 1 回だけ組み、同じ名の Release に固めて添付する（サイトの一式 `site-….tar.gz`。API リファレンスを新しく作った公開には、Xcode で開ける DocC の `docc-….tar.gz` も付く）。製品の版とは別で、文書を直しても製品の版は上がらない
- サイトに何を載せるかは、`main` の `website/versions.json`（目録）で決まる。タグや Release を作っただけでは、サイトは変わらない
- API リファレンスは、その版の最初の公開で、ソースから 7 つとも作る（`website/scripts/build_api.py`）。後の改訂は、最初の公開のものをそのまま使う
- 作りと理由は `artifact/topics/manual-website/plans/` の `2026-12-13-stage2-design-v2.md`（公開）と `2026-12-13-stage3-design-v2.md`（API リファレンス）、道具は `scripts/README.md` の「Publish and verify」

## 守ること

- **公開した `docs/*` の Release・添付・タグは、消さない、動かさない、差し替えない。** 誤りは次の番号で直す
- **次は外への操作。agent は毎回、何が変わるかを示して、ユーザーの許可を取ってから行う**: タグを押す（`docs/*` のタグを押すと、**文書の Release の公開まで自動で進み、取り消せない**。許可を取るときにそう伝える）、PR を作る・マージする、`site-build`・`site-deploy` を手で流す、公開を承認する、Pages・環境・Release の設定や説明文を変える
- 目録を直すのは、`main` から切ったブランチだけ。`develop` では直さない
- 承認待ちの `site-deploy` は、承認か拒否をしてから次を出す。待っている間は、後の仕事が進まない

## 最初の 1 回だけ（まだなら行う）

1. リポジトリの設定で、変えられないリリース（Immutable releases）を有効にする。以後に公開する製品の Release にも効き、公開した版のタグは打ち直せなくなる
2. Pages を有効にし、公開元を GitHub Actions にする
3. 環境 `github-pages`: 許すブランチは `main` だけ。承認者（Required reviewers）にユーザーを足す。「Prevent self-review」は無効のままにする（1 人なので、有効にすると誰も承認できない）

## 版を足す

製品のリリース（タグ `<版>` と Release）が済んでから行う。ここで止まっても、製品のリリースはそのままでよい。

1. `main` で次を確かめる: `website/release.json` の `release` が `<版>`、`agent-rules/workflows/verify-manual/workflow.md` のステップ 2〜4 が通る
2. `site-build` を `main` で手で流す（リハーサル: `gh workflow run site-build.yml --ref main`）。次に押すタグと同じ確かめをすべて受け、公開の手前までを行い、下書きの Release を作って消す。失敗したら、直して `main` に入れてから流し直す。**仕事 `plan`・`api`・`build`・`release` の 4 つとも `success`** で合格（`gh run view <番号> --json jobs`）。飛ばされた仕事があれば、全体が緑でも合格ではない
   - **組む所の誤りは、タグを押した後はそのタグでは直せない**（組むのは、タグのコミットの道具のため）。ここで止めておく
3. **リハーサルが通ったコミット**に、リハーサルの仕事 `plan` が `tag=` に出した名（最初は `docs/<版>-1`）のタグを押す。製品のタグより後のコミットでもよい（製品のタグを含む `main` のコミットなら通る）。`site-build` が組み、Release を公開する
   - 失敗したときは、下の「途中で止まったとき」
4. 「目録を進める」へ

## 出した版の文書を直す

直すのは、今サイトに載せている版の、ガイドの誤り（API の約束と違うことを書いていた、手順どおりに動かない）だけ。説明を足すこと、新しい機能を書くこと、API リファレンスを作り直すことはしない。急がない直しは `develop` の原稿に入れ、次の製品の版で出す。

1. その版の最後の文書用のタグからブランチを切る（例: `git switch -c docs-fix/1.16.0-2 docs/1.16.0-1`）。`develop` の原稿は先の版へ進んでいるので、そこからは出さない
2. 原稿と訳を直す（`agent-rules/workflows/write-manual/workflow.md` のステップ 6・7 の決まり）。組む道具や依存が古くて動かなければ、このブランチで新しくしてよい。`website/`・`scripts/` などの文書の道具のほかは変えない（変えると `site-build` が止める）
3. verify-manual のステップ 2〜4 を通し、コミットしてブランチを push し、そのブランチでリハーサルを流す（`gh workflow run site-build.yml --ref docs-fix/<…>`）。合格は `plan`・`build`・`release` が `success`、`api` が `skipped`（前の改訂のものを使うので組まない）。通ったコミットに、次の番号のタグ `docs/<版>-<次の番号>` を押す。API リファレンスは、前の改訂のものがそのまま使われる
4. 「目録を進める」へ
5. 同じ直しを `develop` の原稿にも入れる

## 目録を進める

1. `main` から切ったブランチで、`website/` から `python3 -I scripts/site_manifest.py add docs/<版>-<番号>` を流す。Release から添付を取り、SHA-256 を計って GitHub の記録と比べ、添付の中の記録（版・番号・コミット）をタグと照らして、行を書く（全ファイルの照らしは、次の `site-deploy` が行う）。**SHA-256 を手で書かない**
2. `main` への PR を作る。`site-deploy` が集めて照らし、要約に「What approving this changes」（足す・改訂する・外す・最新が変わる）を出す。ユーザーに見せる
3. マージすると `site-deploy` が `main` で動き、承認を待つ。要約が 2 と同じことを確かめ、許可を得てから承認する
4. 仕事 `live` が本物のサイトを読んで確かめる。**ここで失敗したときは、新しいサイトがもう出ている。** 「戻す」へ
   - 手元から確かめるとき: `python3 -I scripts/check_live.py`

サイトに載るのは、新しい版から `keep_on_site` 個（初めは 3）。押し出された古い版は、版の一覧から Release へ案内される。大きさが上限（`size_limit_mb`）を超えると `site-deploy` が止まる。上げる前に、1 版を小さくするか `keep_on_site` を下げるかをユーザーに確かめる（Pages の上限は 1 GB）。

## 戻す

まず、今どれが出ているかを `https://kimjh4941.github.io/native-toolkit/site-info.json` で確かめる。

| 悪いもの | すること |
|---|---|
| 1 つの版の文書 | 目録の**その版の行だけ**を前の改訂に戻す: `site_manifest.py add docs/<版>-<前の番号>`。目録の全体を前のコミットに戻さない（後から足した版まで外れる） |
| 1 つの版の文書で、前の改訂が無い | その版の行に `"on_site": false` と `"reason"` を足す。理由は版の一覧に出る（英語で書く）。最新の版なら、次の版が最新になる |
| API リファレンス | その製品の版では作り直せない（後の改訂は、取り下げた改訂のものも含め、前の改訂の API を写す）。ソースを直し、次の製品の版で出す。使えないほど悪ければ、上の行のとおり版ごと外す |
| 出す道具（`deploy_site.py` など） | 道具のコミットを戻す PR を `main` へ |

どれも `main` への PR にし、承認の後に出る。ほかに載せる版が無いときだけは、PR では戻せない。リポジトリの設定で Pages を無効にして、公開そのものを止める（外への操作。許可を取る）。
**古い `site-deploy` の仕事を流し直して戻そうとしない**（`main` が進んでいれば止まる）。同じものを出し直すときは、`site-deploy` を `main` で手で流す。

誤った改訂は、Release の題の頭に `[withdrawn]` を付け、説明文の頭に理由を書く。`site_manifest.py` は、この題の Release を目録に足さず、`site-deploy` は、載せる行がこの題の Release なら止まる。先に目録を戻してから題を変える。

## 途中で止まったとき

| 見えるもの | すること |
|---|---|
| `site-build` が `plan`・`api`・`build` で止まった（Release は無い） | 一時的な失敗なら流し直す。原稿や道具の誤りなら、その番号は欠番にする。直し、リハーサルを通してから、次の番号のタグを押す（まだ何も公開していない版なら、次の番号が最初の公開になる。`main` のコミットに押す） |
| `release` で止まり、下書きの Release が残った | `release` の仕事だけを流し直す（`gh run rerun <番号> --failed`）。同じコミットの下書きなら続きから行う。公開する道具は `main` のものなので、道具の誤りは `main` で直してから流し直せる |
| `api` が道具の版の違いで止まった（Xcode、Doxygen） | ランナーの中身が変わった。`website/api-tools.json` を、ランナーにある版に直す。`website/` の中なので、製品のタグの後でも直せる |
| 最初の公開の `plan` が、製品のタグの後に API リファレンスの元が変わったと言って止まった | 文書の直しに、ソースの変更が混ざっている。製品のタグの後の `main` に入れた変更を見る。文書や道具の直しが要らなければ、ソースの変更の前の `main` のコミットにブランチを切り、`--ref <ブランチ>` でリハーサルして、そのコミットにタグを押す。直しも要るなら、ソースの変更を `main` で戻す PR を入れてから出し、公開の後に入れ直す |
| 「a draft … from another commit」 | 下書きの中身を見る。古いものなら、ユーザーに確かめて下書きを手で消す |
| 「already published from this commit」 | 公開は済んでいる。「目録を進める」へ |
| `site-deploy` の `deploy` が「main has moved on」で止まった | 新しい仕事が出す。無ければ `main` で手で流す |
| `deploy` が途中で切れた | `site-info.json` で、どちらが出ているかを確かめてから動く |

## 失敗しても今のサイトが残ることを確かめる

`site-deploy` を `main` で、`trial` に `missing-asset` か `size-limit` を選んで流す。`gather` が「TRIAL …: failed for the reason it should」と出して失敗し、`deploy` が動かず、`site-info.json` が前と同じなら合格。目録も設定も変えない。公開の仕組みを変えたときに流す。
