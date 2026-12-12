# マニュアルの Web 化と仕様のページ — 企画

- 日付: 2026-12-12
- 状態: 初版（レビューの前）
- 出所: [sdk-maintenance の項目 K](../../sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md)

## 1. 何が問題か

1. **版ごとの丸写し**: 新しい版は `manual/<前の版>/` を写して作る（write-manual のステップ 1）。1 版は文 2.4 MB（5 文書 × 3 言語）と画像 152 枚 43 MB で、16 版で作業ツリーが 481 MB。直しや画像の撮り直しは版の数だけ要り、出した版を直さない決まりと合わせると、どの写しが正か分かりにくい
2. **生成物のコミット**: `publish_docs.sh` が API リファレンス（Dokka・DocC・Doxygen の HTML）と manual の写しを `docs/<版>/`・`docs/latest/` に置き、コミットする。作業ツリーで 1.0 GB
3. **読み手の入口が GitHub の Markdown**: ルートの README が `docs/latest/manual/index.md` を指す。検索・版の切り替え・言語の切り替えが無く、1 ページが 120〜260 KB と長い
4. **使い方と仕様が混ざっている**: 機能のページ（例: `clipboard.md` 217 KB）は OS ごとの章に、統合の手順・コード例・振る舞い（権限、制限、エラーの意味、スレッドと寿命）・確かめていない組み合わせが混ざる。利用者との約束がどこに書かれているかが決まっていない
5. **3 言語を同じ重さで保っている**: 約束（振る舞い）が 3 言語にあると、食い違ったときにどれが正か決められない。`verify_manual.sh` の言語の対応（6）は警告だけ
6. **宣言の正本が閉じた課題の設計書にある**: C ABI の照合器（`check_c_abi_contract_*`）は設計書の第 2 部の付録 A と企画の 6 章を正本として読む。そのため完了した課題のフォルダーを消せない（L の目標）

## 2. 決まったこと（2026-12-12、利用者。3 つとも推奨のとおり）

| # | 決まったこと |
|---|---|
| D-1 | 版: 源は 1 つ（版の無い形。main が最新）にし、過去の版はタグから組む。Web は 1.15.0 から出す（全 OS が 2.0.0 の形になった最初の版）。それより前はタグの中の Markdown へ案内する。今の 16 版のフォルダーは消さない（外すかは J） |
| D-2 | 言語: 英語が正本。日本語・韓国語は使い方のガイドだけの翻訳で、見出し・コード・アンカーの対応を機械で照らす。仕様のページと API リファレンスは英語だけ |
| D-3 | 置き場所と公開先: 同じリポジトリに源を置き、GitHub Actions で組んで GitHub Pages に出す。API リファレンスも Actions で組んで同じサイトに載せ、サイトができたら `docs/<版>/` のコミットをやめる |

## 3. 目標の形

### 3.1 3 つの層

| 層 | 中身 | 正本 | 言語 |
|---|---|---|---|
| API リファレンス | 型・関数・引数・戻り値・エラーの列挙 | Kotlin・Swift・C++ の doc コメントと C ABI のヘッダー（生成） | 英語 |
| 仕様のページ | 機能ごとの振る舞い: OS ごとの対応の表、権限、制限、エラーの意味（OS の差）、スレッドと寿命、確かめていない組み合わせ | 仕様のページの Markdown。エラーの表は `scripts/common/c_abi_error_numbers.json` から生成する | 英語 |
| ガイド | 導入（配布物の置き方、ビルドの設定）、使い方の手順とコード例、サンプル、移行の手引き | ガイドの Markdown | 英語が正本、日本語・韓国語は翻訳 |

- 仕様のページの元: 各 C ABI の設計書の最終版、決定の文書、終わりの記録、段階 4 の仕分け（MS-S5・MM-1・N28 の「確かめていない」）
- 宣言の正本はヘッダーに移す（5 章の段階 5）。その後、照合器は「ヘッダーと実装」「ヘッダーと前の版のヘッダー（N3）」を比べ、artifact の設計書を読まない

### 3.2 源の形（案。道具で変わる）

```text
website/                 サイトの設定と源（4 章の道具の形に合わせる）
  guide/<feature>.md     英語。ja・ko は道具の多言語の形で置く
  spec/<feature>.md      英語だけ
  images/<os>/<feature>/
manual/<版>/             今の 16 版。凍結（D-1。外すかは J）
```

- 源の場所を `manual/` の直下にしない案を推す（7 章の Q2）。凍結した 16 版と新しい源が同じ階層に並ぶと、agent も人も取り違える

### 3.3 公開の形（案）

- URL: `https://kimjh4941.github.io/native-toolkit/<版>/…` と `/latest/…`（既定のドメイン。独自のドメインは 7 章の Q4）
- 版の切り替え: 1.15.0 から。1.14.0 以前は、版の一覧のページからタグの中の `manual/<版>/index.md`（GitHub の上）へ案内する
- API リファレンス: `/<版>/api/{android,ios,mac,windows,c}/…`

## 4. 道具と版の出し方（2026-12-12 に調べた）

別のエージェントが公式の文書・リリース・保守者の告知で調べた（出典は 4.4）。

### 4.1 道具

| 道具 | 保守（2026-12-12） | 版 | 多言語 | 判断 |
|---|---|---|---|---|
| MkDocs と Material for MkDocs | MkDocs 1.x は 2024-08 の 1.6.1 が最後。2.0 は互換が無い（設定が TOML に）。Material は保守だけの状態で、2027-05-05 に終わる | 組み込みは無い（`mike`） | プラグイン | 採らない（数年もたない） |
| Zensical（Material の後継） | 0.1.6、ベータ | `mike` の一時的なフォーク | 1 つのサイトに言語は 1 つ。ほかの言語は別のサイト | 採らない（まだ早い。ページごとの翻訳ができない） |
| Docusaurus | 3.10.2（2026-07）。v4 を準備中 | 源に版ごとの写しを持つ（`versioned_docs/`。10 版より少なくと勧める） | 翻訳の無いページは英語で出るが、注は出ない（部品の差し替えが要る） | 次点（実績が一番長い） |
| Astro Starlight | 0.43.3（2026-12-11）。0.x。Astro は 2026-01 に Cloudflare に入った（MIT のまま） | 組み込みは無い（プラグインは開発の初期） | 翻訳の無いページを英語で出し、「未翻訳」の注を出す（組み込み） | **推す** |
| VitePress | 1.6.4（2025-08）。2.0 は alpha | 無い | 言語ごとのフォルダー。代わりに出す動きは書かれていない | 採らない |
| Rspress | 2.2.0（2026-12） | 源に版ごとのフォルダーが要る | 版 × 言語 | 採らない（D-1 に反する） |

### 4.2 版の出し方

| 案 | 中身 | 判断 |
|---|---|---|
| (a) 出すたびに全部のタグを組み直す | 簡単。ただし古いタグには古い Xcode・Node が要る。GitHub のランナーは古い Xcode を外すので、いずれ古い版の DocC が組めなくなる | 採らない |
| (b) `gh-pages` ブランチに版ごとの組み上がりを積む（`mike` の形） | 版ごとに 1 回だけ組む。ただし生成物がリポジトリの履歴に積もる（D-3 で `docs/` のコミットをやめるのと同じ問題がブランチに移る） | 採らない |
| (c) 各タグを 1 回だけ組んで保存し、出すときは保存したものを集めて Pages に上げる | 道具は版の機能を使わない（どの道具でもよい）。保存場所は 2 通り: (c1) 保存用のブランチ、(c2) GitHub Release の添付ファイル（版ごとに組み上がりの tar を付ける） | **(c2) を推す**（7 章の Q5。履歴に生成物が入らない。リリースと版が 1 対 1）。添付の大きさの上限は段階 0 で確かめる |

- 版の切り替え: サイトの根に道具によらない `versions.json` と版の一覧、`/latest/` から最新の版への転送を置く
- API リファレンス: 各版の組み上がりの `/<版>/api/{kotlin,swift,c}/` に、Dokka・DocC（macOS のランナー）・Doxygen の出力を写す
- (c) では、道具の版を上げたり道具を替えたりしても、すでに出した版は組み直さない。道具を選び違えたときの損は、次の版から先に限られる

### 4.3 GitHub Pages と DocC の制約

- Pages: 公開するサイトは 1 GB まで、出す処理は 10 分まで、帯域は月 100 GB（目安）。上げる成果物に symlink を入れられない（`mike` の symlink の別名は使えない）。公開リポジトリでは macOS を含む標準のランナーは無料
- DocC: `--hosting-base-path`（Xcode は `DOCC_HOSTING_BASE_PATH`）で置き場所の道を組み込む。組んだ後に道を変えられないので、`/native-toolkit/<版>/api/swift` を組むときに決める。新しい swift-docc には道を後から変えられる出力があるが、どの Xcode に入るかは確かめられなかった
- 大きさ: DocC の 1 版の大きさは測っていない。版が増えると 1 GB に届くので、古い版の API リファレンスを外す決まりが要るかもしれない（段階 0 で測る）

### 4.4 出典

- MkDocs: https://pypi.org/project/mkdocs/#history 、https://squidfunk.github.io/mkdocs-material/blog/2026/02/18/mkdocs-2.0
- Material: https://pypi.org/project/mkdocs-material/#history 、https://github.com/squidfunk/mkdocs-material/issues/8523
- mike: https://github.com/jimporter/mike
- Zensical: https://pypi.org/project/zensical/#history 、https://zensical.org/docs/compatibility/mkdocs/mike/ 、https://zensical.org/docs/setup/language/ 、https://zensical.org/compatibility/plugins/
- Docusaurus: https://github.com/facebook/docusaurus/releases 、https://docusaurus.io/docs/versioning 、https://docusaurus.io/docs/i18n/tutorial 、https://github.com/facebook/docusaurus/discussions/9947
- Starlight: https://github.com/withastro/starlight/releases 、https://starlight.astro.build/guides/i18n/ 、https://starlight-versions.vercel.app/getting-started/ 、https://astro.build/blog/joining-cloudflare/
- VitePress: https://github.com/vuejs/vitepress/releases 、https://vitepress.dev/guide/i18n
- Rspress: https://rspress.rs/guide/basic/multi-version
- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits 、https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages 、https://github.com/actions/upload-pages-artifact 、https://github.com/actions/runner-images
- DocC: https://github.com/swiftlang/swift-docc-plugin （Publishing to GitHub Pages）、https://github.com/swiftlang/swift-docc （distributing-documentation-to-other-developers）

## 5. 段階（案）

| 段階 | 中身 | 終わりの条件 |
|---|---|---|
| 0 | 試作: 1.15.0 の manual の一部を Starlight で組み、多言語の注、版の道（`base`）、DocC・Dokka・Doxygen の出力を版の下に置くこと、1 版の組み上がりの大きさ、Release の添付への保存と取り出しを確かめる | 試作が手元で組めて、測った値と決めたことが記録にある |
| 1 | 源を 1 つにする: 1.15.0 の manual を、ガイド（3 言語）と仕様の下書き（英語）に分けて新しい源に移す。write-manual・verify-manual・`verify_manual.sh`・C の例の照合器を新しい源に合わせる | 照合器が新しい源で通る。`manual/<版>/` を新しく作らない |
| 2 | サイトと Actions と Pages: 版を 1 回組んで Release に添付する仕事と、添付を集めて Pages に上げる仕事。版の一覧（`versions.json`）と `/latest/` | Pages で 1.15.0 と latest が見られる。1.15.0 は、段階 1 で移した源（1.15.0 の中身）から 1 回だけ組む |
| 3 | API リファレンスを Actions で組む（Dokka、DocC は macOS のランナー、Doxygen）。`publish_docs.sh` と release のワークフローを直し、`docs/<版>/` のコミットをやめる | 次の版を出すとき `docs/` に何も足さずにサイトに載る |
| 4 | 仕様のページを書く（機能ごと。エラーの表は生成） | 4 機能の仕様のページがあり、レビューを通っている |
| 5 | 宣言の正本をヘッダーへ移し、照合器の比べる先を変える（N3 と合わせる。大きければ別のトピックに分ける） | 照合器が artifact の設計書・企画・swiftinterface を読まない |
| 6 | 入口と規則: ルートの README、`docs/README.md`、`manual/README.md`、agent-rules のワークフロー、リリースのチェック | 古い入口を指す所が無い |

## 6. 影響を受けるもの

- ワークフロー: write-manual（版のフォルダーを写す手順）、verify-manual、release（`publish_docs.sh` と `docs/` の確認）、design-feature・implement-feature（マニュアルを書く工程）
- スクリプト: `scripts/common/publish_docs.sh`、`scripts/common/verify_manual.sh`（版を引数に取り、`dist/<版>/` と照らす）、`scripts/<os>/check_manual_c_examples_<os>.py`、`scripts/common/manual_c_examples_common.py`、`scripts/android/check_android_dist.py`（manual のパスを持つ）
- 入口: ルートの README（`docs/latest/manual/index.md` を指す）、`docs/README.md`、`manual/README.md`
- 隣のリポジトリ: `unity-native-plugin` は manual・docs のパスを指していない（2026-12-12 に確かめた）

## 7. 決めること（利用者に尋ねる。推奨は仮）

| # | 決めること | 推奨（仮） |
|---|---|---|
| Q1 | 道具 | Astro Starlight（4.1。D-2 の「ガイドだけ翻訳」に組み込みの機能で合う。0.x の危うさは 4.2 の (c) で、出した版に及ばない）。次点は Docusaurus |
| Q2 | 新しい源の場所 | `website/`（凍結した `manual/<版>/` と分ける）。K の決定の「版の無い `manual/`」の言い換えになるので確かめる |
| Q3 | 出した版の文書の直し | 仕様のページとガイドの誤り（約束を違えて書いたもの）だけは直せるようにする: 文書用のタグ `docs/<版>-<n>` から、その版のガイドと仕様だけを組み直して Release の添付を差し替える。API リファレンスは組んだときのまま（古い Xcode が要るため） |
| Q4 | 独自のドメイン | 使わない（DNS と証明書の手入れが増える。後から足せる） |
| Q5 | 組み上がりの保存場所 | GitHub Release の添付（4.2 の (c2)）。リポジトリの履歴に生成物を入れない |

## 8. 危ないこと

- 初めての CI になる（文書を組むだけ。テストは流さない）。macOS のランナーの時間と、DocC の組み立ての Xcode の版
- Starlight は 0.x で、小さな版でも壊れる変更がありうる。版ごとに lockfile を持ち、出した版は組み直さない（4.2 の (c)）ので、影響は次に組む版だけ
- Pages の 1 GB。DocC が版ごとに大きいと届く。段階 0 で測り、古い版の API リファレンスを外す決まりを要るなら作る
- 1 ページを使い方と仕様に分けるときに、書いてあった約束を落とす。分ける前と後で、見出し・コード・表の行を機械で照らす
- 仕様のページと実装の食い違い。エラーの表のように機械で作れるものは生成し、手で書く部分はレビューを通す
