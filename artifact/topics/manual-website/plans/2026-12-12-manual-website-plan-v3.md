# マニュアルの Web 化と仕様のページ — 企画（v3）

- 日付: 2026-12-12
- 状態: v3（8 章の Q1〜Q6 が決まった。道具の選び方を Codex に一から見てもらった。v2 との違いは 11 章）
- 出所: [sdk-maintenance の項目 K](../../sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md)

## 1. 何が問題か

1. **版ごとの丸写し**: 新しい版は `manual/<前の版>/` を写して作る（write-manual のステップ 2）。1 版は文 2.4 MB（5 文書 × 3 言語の 15 ファイル）と画像 152 枚 42 MB で、16 版で作業ツリーが 481 MB。直しや画像の撮り直しは版の数だけ要り、出した版を直さない決まりと合わせると、どの写しが正か分かりにくい
2. **生成物のコミット**: `publish_docs.sh` が API リファレンス（Dokka・DocC・Doxygen の HTML）と manual の写しを `docs/<版>/`・`docs/latest/` に置き、release と write-manual のワークフローがそれをコミットする。作業ツリーで 1.0 GB。1.15.0 の 1 版は 94 MB（Android 17、iOS 14、macOS 13、Windows 4.6、manual 45）
3. **読み手の入口が GitHub の Markdown**: ルートの README（と `README.ja.md`・`README.ko.md`）が `docs/latest/manual/index.md`・`docs/<版>/`・`manual/<版>/` を指す。検索・版の切り替え・言語の切り替えが無く、1 ページが 54〜264 KB（目次のページ 54〜70 KB、機能のページ 117〜264 KB）と長い
4. **使い方と仕様が混ざっている**: 機能のページ（例: `clipboard.md` 217 KB）は OS ごとの章に、統合の手順・コード例・振る舞い（権限、制限、エラーの意味、スレッドと寿命）・確かめていない組み合わせが混ざる。利用者との約束がどこに書かれているかが決まっていない
5. **3 言語を同じ重さで保っている**: 約束（振る舞い）が 3 言語にあると、食い違ったときにどれが正か決められない。`verify_manual.sh` の言語の対応（6）は画像の集まりと見出しの数を比べるだけで、警告にとどまる（`--strict` のときだけ止まる）。訳が古いことは分からない
6. **照合器が閉じた課題の文書を読む**: C ABI の照合器は、Android・iOS が設計書の第 2 部（8.1・9・10・11 章と付録 A）と企画の 6 章、macOS が第 2 部と swiftinterface、Windows が `windows-architecture` の C ABI の設計書と C++ の API の設計書を読む。ほかに `check_cpp_api_contract.py`（`artifact/windows/` の設計書）、`check_manual_c_examples_mac.py`（macOS の第 2 部）、`mac_ui_runner.py`（結果のファイル）も artifact を読む。そのため完了した課題のフォルダーを消せない（L の目標）

## 2. 決まったこと（2026-12-12、利用者。3 つとも推奨のとおり）

| # | 決まったこと |
|---|---|
| D-1 | （2026-12-13 に変更: Web は 1.16.0 から出す。[段階 2 の設計 v2](2026-12-13-stage2-design-v2.md) の P-8）版: 源は 1 つ（版の無い形。main が最新）にし、過去の版はタグから組む。Web は 1.15.0 から出す（全 OS が 2.0.0 の形になった最初の版）。それより前はタグの中の Markdown へ案内する。今の 16 版のフォルダーは消さない（外すかは J） |
| D-2 | 言語: 英語が正本。日本語・韓国語は使い方のガイドだけの翻訳で、見出し・コード・アンカーの対応を機械で照らす。仕様のページと API リファレンスは英語だけ |
| D-3 | 置き場所と公開先: 同じリポジトリに源を置き、GitHub Actions で組んで GitHub Pages に出す。API リファレンスも Actions で組んで同じサイトに載せ、サイトができたら `docs/<版>/` のコミットをやめる |

D-1 の「タグから組む」は、この企画では「各版を、その版のタグ（と文書用のタグ）から 1 回だけ組み、組んだものを保存して使い回す」と読む（4.2）。1.15.0 だけは例外で、タグ `1.15.0` に新しい源が無いので、移した源を指す文書用のタグから組む（4.3）。

8 章の Q1〜Q6 も 2026-12-12 に決まった（8 章）。

## 3. 目標の形

### 3.1 3 つの層

| 層 | 中身 | 正本 | 言語 |
|---|---|---|---|
| API リファレンス | 型・関数・引数・戻り値・エラーの列挙 | Kotlin・Swift・C++ の doc コメントと C ABI のヘッダー（生成） | 英語 |
| 仕様のページ | 機能ごとの振る舞い: OS ごとの対応の表、権限、制限、エラーの意味（OS の差）、スレッドと寿命、確かめていない組み合わせ | 仕様のページの Markdown。エラーの表は `scripts/common/c_abi_error_numbers.json` から生成する | 英語 |
| ガイド | 導入（配布物の置き方、ビルドの設定）、使い方の手順とコード例、サンプル、移行の手引き | ガイドの Markdown | 英語が正本、日本語・韓国語は翻訳 |

- 仕様のページの元: 今のマニュアルの約束（3.4 の棚卸しで全部を拾う）、各 C ABI の設計書の最終版、決定の文書、終わりの記録、段階 4 の仕分け（MS-S5・MM-1・N28 の「確かめていない」）
- **2026-12-13 の追記**: 仕様のページの正本は、段階 4 で変えた（V-1）。約束はガイドに残し、仕様のページは OS を比べる表と「確かめていないこと」を持って、ガイドの節を指す。表は `website/spec/<feature>.json` と C のヘッダーから作る（`scripts/common/c_abi_error_numbers.json` ではない）。わけは [段階 4 の設計 v2](2026-12-13-stage4-design-v2.md)
- 照合器が artifact を読まなくなる作業（宣言の正本をヘッダーへ、前の版との比べ）は、このトピックから外し、N3 と合わせた別の項目（N31）にする（6 章）。サイトを出すことの前提ではなく、L のフォルダーごと消す目標の前提

### 3.2 源の形

```text
website/                 サイトの設定と源（Starlight の形）
  guide/<feature>.md     英語。ja・ko は道具の多言語の形で置く
  spec/<feature>.md      英語だけ
  images/<os>/<feature>/
  versions.json          出した版の一覧（4.2 の目録）
manual/<版>/             今の 16 版。凍結（D-1。外すかは J）
```

- 源の場所は `website/`（Q2）。凍結した 16 版と新しい源が同じ階層に並ぶと、agent も人も取り違えるので `manual/` の直下にしない
- 道具の使い方は狭く保つ: 組み込みのテーマ、ふつうの `.md`、組み込みの検索（Pagefind）。テーマの中身の差し替え（fork）はしない。足すのは設定と小さな部品の上書きまで（4.1 の替える条件と対）

### 3.3 公開の形

- URL: `https://kimjh4941.github.io/native-toolkit/<版>/…` と `/latest/…`（既定のドメイン。Q4）
- `/latest/`: 版ごとの組み上がりは `base` が `/<版>/` に固定されるので、`/latest/` へ写しただけでは CSS・JS・画像・検索の道が切れうる。最新版を `base` `/latest/` でもう 1 回組むか、`/latest/` を最新版へ案内するページにするかを、段階 0 で試して決める
- 版の切り替え: 1.15.0 から。サイトに載せない版と 1.14.0 以前は、版の一覧のページから、Release の添付（組んだもの一式）とタグの中の Markdown へ案内する
- 古い版の扱い（ふつうの文書サイトに合わせる）:
  - 最新でない版のページに「最新の版ではない」の帯を出し、最新の版の同じページ（無ければ版の一覧）へのリンクを付ける
  - 検索エンジン向けに、各ページの canonical を最新の版の同じページにする
  - サイトから外した版の URL は消したままにせず、版の一覧へ案内するページを置く（外のリンクを切らない）。Pages には転送の設定が無いので、案内のページ（と 404 のページ）で行う
- API リファレンス: OS と言語で分ける。`/<版>/api/android/kotlin/`（Dokka）、`/api/android/c/`、`/api/ios/swift/`（DocC）、`/api/ios/c/`、`/api/mac/swift/`、`/api/mac/c/`、`/api/windows/cpp/`（Doxygen）。今の `publish_docs.sh` の出力（`android_library`・`android_library_capi`・`IosLibrary`・`IosLibraryCApi`・`MacLibrary`・`MacLibraryCApi`・`WindowsLibrary`）と 1 対 1。英語だけなので言語ごとに写さず、各言語のページから同じ所を指す。段階 2 で、この形の深いリンクが開けることを確かめる

### 3.4 中身を落とさない分け方

ガイドと仕様に分けるとき、見出し・コード・表の行を比べるだけでは、文の中の約束（例: `manual/1.15.0/share.md` 202 行の listener のイベントの取りこぼしと例外の扱い、1873 行の確かめていないサービスの題）を落としても分からない。

- 段階 1 で、今の英語のページを段落・箇条書き・表の行・コードの単位で棚卸しし、1 つずつ行き先（ガイドのどこ、仕様のどこ）か、消す理由を付けた表を作る。理由の無い落としが 0 であることを機械で確かめ、消す理由はレビューを通す
- サイトを出す前に、今のマニュアルの約束をすべて仕様かガイドに置く。仕様の中身を足すのは段階 4

### 3.5 翻訳の照らし方

- ガイドのページと節に、変わらない id を付ける（見出しの文に頼らない）
- 機械で止めるもの: 節の並びと id が英語と同じ、コード例が英語と同じ（または共通の部品から入れる）、アンカーが組んだ後に辿れる、訳のページに元の英語の版（ハッシュ）が書いてある
- 訳が無いか古い（元のハッシュが今の英語と違う）ページは、その旨を出して英語を見せる（Starlight の未翻訳の注を使う）。言い回しが正しいかは機械では分からないので、訳を直したときにレビューする
- 注は 2 つを分ける: ガイドの「まだ訳していない（訳す予定）」と、仕様のページの「英語だけで出す（訳さない）」。組み込みの注は前者の意味なので、後者を同じ注で出すと読み手が訳を待ってしまう。分け方（組み込みの注の文の上書きか、小さな部品か）は段階 0 で試す
- 検索: ja・ko で検索したとき、英語だけの仕様のページと API の名（C ABI の関数名など）が見つかること。言語で絞ったときに消えないかを段階 0 で確かめる

## 4. 道具と版の出し方（2026-12-12 に調べた）

別のエージェントが公式の文書・リリース・保守者の告知で調べ、もう 1 つのエージェントが出典で照らした。そのあと Codex に、こちらの結論を見せずに道具を一から選んでもらい、同じ結論（推すのは Starlight、次点は Docusaurus）になった（[記録](../reviews/2026-12-12-manual-website-tool-review.md)）。出典は 4.5。

### 4.1 道具

物差し（重い順）: 何年も保つ手間（自分で動きを保つ部分の少なさを含む）、ページごとの翻訳の混在（D-2）、今の Markdown の受け入れと他の道具への移しやすさ、長いページの読みやすさと検索、Actions と Pages への合い方。版の機能と API リファレンスの生成は、4.2 の (c) と Dokka・DocC・Doxygen で済むので点を付けない。

| 道具 | 保守（2026-12-12） | 翻訳の混在（D-2） | 判断 |
|---|---|---|---|
| Astro Starlight | 0.43.3（2026-12-11）。0.x。Astro の会社は 2026-01-16 に Cloudflare に入った（MIT のまま） | 訳の無いページを英語で出し、「未翻訳」の注を出す（組み込み）。ふつうの `.md` と検索（Pagefind）も組み込み | **採る**（Q1） |
| Docusaurus | 3.10.2（2026-07-10）。v4 を準備中。実績が一番長い | 訳の無いページは英語で出る（3.10.2 のコードで確かめた）。注は組み込みに無い（部品の差し替えか、組む前に注を足したページを作る）。`.md` も既定で MDX として読む。ふつうの Markdown として読む設定は試験扱い。手元の検索は他の人の部品 | 次点 |
| Hugo と Docsy | Hugo は活発 | 多言語はあるが、訳の無いページの URL に英語と注を出す形は自分で組む | 3 番目（Codex が挙げた） |
| VitePress | 1.6.4（2025-08-05）。2.0 は alpha | 訳の無い本文ページを英語で出す動きは公式の文書に無い。Markdown を Vue の部品として処理する | 採らない |
| Rspress | 2.2.0（2026-12-09） | 訳の無い本文ページを英語で出す要望は未解決（Issue #3137）。英語で出るのは画面の文言だけ | 採らない（v2 の「D-1 に反する」は、版の機能を使わないので当たらない） |
| Sphinx と MyST | 活発 | 翻訳は gettext の形で、言語ごとの Markdown から作り替えが大きい | 採らない（大きすぎる） |
| mdBook | 活発 | 1 冊に 1 言語。混在・切り替え・注を自分で保つ | 採らない |
| Zensical（Material の後継） | 0.1.6（2026-12-08）、ベータ | 言語はサイト全体で 1 つ | 採らない（まだ早い） |
| MkDocs と Material for MkDocs | MkDocs 1.x は 1.6.1（2024-08-30）が最後。2.0 はテーマとプラグインの互換が無い。Material は保守だけの状態で、2027-05-05 に終わる | プラグイン | 採らない（数年もたない） |
| Nimbus（Cloudflare） | 1.0 前。小さな版でも公開の API が変わると README に書いてある | 文書に多言語の記述が無い（無いと決まったわけではない） | 採らない（今は早い） |

Cloudflare の開発者の文書は、2024 年に Hugo から Starlight に移り（記事は 2025-01-08）、今は自社の Nimbus を使っている（スタイルガイド、2026-09-09 更新）。Astro の作り手のいる会社が別の文書の道具を育てているので、Starlight に人手が回りにくくなるおそれはある。ただし Starlight の版は続いて出ており（0.43.2 が 11-26、0.43.3 が 12-11）、Nimbus を使うことが Starlight の終わりを意味する証拠は無い。Nimbus も 1.0 前で、移っても危なさは減らない。

**Docusaurus に替える条件**（0.x という番号だけでは替えない）:

1. 段階 0 か以後の版で、長いページ・画像・翻訳の混在を成り立たせるために、テーマの中身を手で直し続けることになる
2. Astro・Starlight を上げるたびに、ふつうの Markdown や静的な出力を保つための手当てが繰り返し要る
3. Starlight の保守が止まるか方針が変わり、要る機能が保てない。そのときの Docusaurus なら組み込みと小さな足しで済む

替える前に、Docusaurus でも全 15 文書を通し、Markdown の設定、翻訳の注、検索、長いページを測る。出した版は組み直さないので、替えても新しい版だけを組めばよい。

### 4.2 版の出し方

| 案 | 中身 | 判断 |
|---|---|---|
| (a) 出すたびに全部のタグを組み直す | 簡単。ただし古いタグには古い Xcode・Node が要る。GitHub のランナーは古い Xcode を外すので、いずれ古い版が組めなくなる | 採らない |
| (b) `gh-pages` ブランチに版ごとの組み上がりを積む（`mike` の形） | 版ごとに 1 回だけ組む。ふつうの形の 1 つ。ただし生成物がリポジトリの履歴に積もる（D-3 で `docs/` のコミットをやめるのと同じ問題がブランチに移る） | 採らない |
| (c) 各版を 1 回だけ組んで GitHub Release に添付し、出すときは目録にある添付を集めて Pages に上げる | 道具は版の機能を使わない。Release の添付は 1 ファイル 2 GiB 未満・1 リリースに 1000 個まで・合計と帯域の上限は無い。形としては独自で、集めて確かめる仕事を自分で保つ | **採る**（Q5） |

(c) の約束（どれも段階 2 で作り、段階 0 で試す）:

1. **添付の中身**: 組み上がったサイト一式（その版の分）、組む前の出力（`.doccarchive`、Dokka と Doxygen の HTML）、組んだ記録（元のコミット、文書用のタグ、道具と Xcode の版、各ファイルの SHA-256）。DocC の置き場所の道は `.doccarchive` を変換するときに決まる（`ios/generate_docc.sh`・`mac/generate_docc.sh` の `docc process-archive transform-for-static-hosting`）ので、`.doccarchive` を残せば古い Xcode なしに置き場所を変えられる
2. **目録**: `website/versions.json` に、出した版、添付の名前と SHA-256、改訂の番号、サイトに載せるかを持つ。目録はリポジトリの中にあり、変更はコミットとレビューを通る
3. **出す仕事**: 目録の添付をすべて取り、SHA-256 を照らしてから 1 つのサイトにまとめて Pages に上げる。1 つでも無いか合わないときは失敗にして出さない（今のサイトはそのまま残る）。同時に 2 つ走らない（`concurrency`）
4. **添付を消さない**: Release とその添付は消さない（規則に書く。GitHub の変えられないリリースの設定が使えるかを段階 0 で確かめる）。消えたときは、文書の部分は文書用のタグから、API リファレンスは同じ添付の `.doccarchive` などから組み直せる。両方消えたときは製品のタグから組み直す（古い Xcode が要り、組めないことがある）
5. **改訂**: 出した版の文書の直しは、新しい改訂の添付（`<版>-docs.<n>`）を足し、確かめてから目録を進める。前の改訂は消さない（Q3）

### 4.3 1.15.0 の組み方（移すときの例外）

- 文書: 段階 1 で 1.15.0 の中身を移した源のコミットに、文書用のタグ `docs/1.15.0-1` を付け、そこから組む
- API リファレンス: 1.15.0 を出したときにコミットした `docs/1.15.0/{android,ios,mac,windows}` を写す（組み直さない）。元はタグ `1.15.0` の木
- 組んだ記録に、両方の元（文書用のタグ、製品のタグ `1.15.0` の SHA）と道具の版を書く

### 4.4 GitHub Pages の大きさと載せる版

- Pages: 公開するサイトは 1 GB まで、出す処理は 10 分まで、帯域は月 100 GB（目安）。上げる成果物に symlink を入れられない
- 今の 1 版は 94 MB（API リファレンス 49 MB、manual 45 MB のうち画像 42 MB）。このままだと 1 GB に約 11 版しか入らない。2026-02-23 からの 16 版の速さでは、約 8 か月で届く。道具よりも、これが一番大きい構造の危なさ
- **載せる版の決まり（Q6）**: サイトに載せる版は数で決める。新しい版から N 個（推す初めの値は 3）と、それとは別の `/latest/`。外れた版は版の一覧に残し、Release の添付（一式）とタグの Markdown へ案内する（3.3）。出す仕事が目録と決まりから機械で決めるので、手で選ばない
- **大きさは見張り**: サイト全体の大きさに上限（例: 700 MB。3 割を残す）を置き、超えるときは出す仕事を失敗にして知らせる（黙って古い版を落とさない）。超えたら、1 版を小さくするか N を下げるかを人が決める
- SDK にはサポートする版の決まりが無い（2026-12-12 に確かめた）。ここで決めるのはサイトに載せる版の数だけで、SDK のサポートの決まり（直しを出す版など）を作るなら別の項目にする。作ったら、N をその決まりに合わせる
- 1 版を小さくする: 画像を圧縮した形（WebP など）にし、3 言語で同じ画像を 1 つにする。段階 0 で、1 版の大きさと、まとめて上げる時間を測り、10 版・20 版の合計（`/latest/` を含む）を出して N の初めの値を確かめる

### 4.5 出典

- MkDocs: https://www.mkdocs.org/about/release-notes/ 、https://pypi.org/project/mkdocs/#history 、https://squidfunk.github.io/mkdocs-material/blog/2026/02/18/mkdocs-2.0/
- Material: https://squidfunk.github.io/mkdocs-material/ 、https://pypi.org/project/mkdocs-material/#history 、https://github.com/squidfunk/mkdocs-material/issues/8523
- mike: https://github.com/jimporter/mike
- Zensical: https://github.com/zensical/zensical/releases 、https://zensical.org/docs/compatibility/mkdocs/mike/ 、https://zensical.org/docs/setup/language/ 、https://zensical.org/compatibility/plugins/
- Docusaurus: https://github.com/facebook/docusaurus/releases 、https://docusaurus.io/blog/releases/3.10 、https://docusaurus.io/docs/versioning 、https://docusaurus.io/docs/i18n/tutorial 、https://docusaurus.io/docs/markdown-features 、https://docusaurus.io/docs/search 、https://github.com/facebook/docusaurus/discussions/9947 、訳の無いページの扱い: https://raw.githubusercontent.com/facebook/docusaurus/v3.10.2/packages/docusaurus-utils/src/dataFileUtils.ts
- Starlight: https://github.com/withastro/starlight/releases 、https://starlight.astro.build/guides/i18n/ 、https://starlight.astro.build/guides/authoring-content/ 、https://starlight.astro.build/guides/site-search/ 、https://starlight.astro.build/resources/showcase/ 、https://docs.astro.build/en/reference/configuration-reference/#base 、https://astro.build/blog/joining-cloudflare/
- Cloudflare と Nimbus: https://blog.cloudflare.com/open-source-all-the-way-down-upgrading-our-developer-documentation/ 、https://developers.cloudflare.com/style-guide/how-we-docs/our-site/ 、https://github.com/cloudflare/nimbus 、https://nimbus-docs.com/why-nimbus/
- Hugo と Docsy: https://gohugo.io/functions/lang/merge/ 、https://www.docsy.dev/docs/language/
- VitePress: https://github.com/vuejs/vitepress/releases 、https://vitepress.dev/guide/i18n 、https://vitepress.dev/guide/using-vue
- Rspress: https://github.com/web-infra-dev/rspress/releases 、https://www.rspress.rs/guide/basic/i18n 、https://github.com/web-infra-dev/rspress/issues/3137 、https://rspress.rs/guide/basic/multi-version
- Sphinx と MyST: https://www.sphinx-doc.org/en/master/usage/advanced/intl.html 、https://myst-parser.readthedocs.io/en/latest/syntax/optional.html#html-images
- mdBook: https://rust-lang.github.io/mdBook/format/configuration/general.html
- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits 、https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages 、https://github.com/actions/upload-pages-artifact 、https://github.com/actions/runner-images
- DocC: https://github.com/swiftlang/swift-docc-plugin （Publishing to GitHub Pages）、https://github.com/swiftlang/swift-docc （distributing-documentation-to-other-developers）
- GitHub Release の添付: https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases （1 ファイル 2 GiB 未満、1 リリースに 1000 個まで、合計の大きさと帯域の上限は無い）

## 5. 段階

| 段階 | 中身 | 終わりの条件 |
|---|---|---|
| 0 | 試作を GitHub Actions の上で通す（5.1 の確かめ） | 5.1 がすべて記録にあり、合否が付いている。Q1 の道具をここで確定する（合わなければ 4.1 の条件で Docusaurus を同じように試す） |
| 1 | 源を 1 つにする: 1.15.0 の manual を棚卸しして（3.4）、ガイド（3 言語。3.5 の id と元のハッシュを付ける）と仕様の下書き（英語）に移す。write-manual・verify-manual・`verify_manual.sh`・C の例の照合器とその自己テストを、同じ段階で新しい源に合わせる | 棚卸しの表で理由の無い落としが 0。照合器が新しい源で通る。`manual/<版>/` を新しく作らない |
| 2 | 出す仕組み: 版を 1 回組んで Release に添付する仕事、目録から集めて Pages に上げる仕事（4.2 の約束）、版の一覧と `/latest/`、載せる版の決まりと大きさの見張り（4.4）、古い版の帯・canonical・外した版の案内（3.3）。1.15.0 を 4.3 のとおり組んで出す | Pages で 1.15.0 と latest が見られる。添付を 1 つ外した試しで、出す仕事が失敗し今のサイトが残る。大きさの上限を下げた試しで、出す仕事が失敗する |
| 3 | API リファレンスを Actions で組む（Dokka、DocC は macOS のランナー、Doxygen）。7 つの出力がそろわないときは添付も出しもしない（今の `publish_docs.sh` は無い出力を飛ばして成功で終わる）。release のワークフロー（`manual/<版>/`・`docs/<版>/` の確認）と `publish_docs.sh` を同じ段階で直し、`docs/<版>/` のコミットをやめる | 次の版を出すとき、`docs/` と `manual/` に何も足さずにサイトに載る |
| 4 | 仕様のページを書く（機能ごと。エラーの表は生成） | 4 機能の仕様のページがあり、レビューを通っている |
| 5 | 入口と規則: ルートの README（英・日・韓）、`docs/README.md`、`manual/README.md`、`scripts/README.md`、`agent-rules`（`index.md`、`coding-rules/common.md` のマニュアルの記述、write-manual・verify-manual・release のワークフロー）、`.claude/skills` と `.codex/skills` の write-manual・verify-manual | 古い入口と古い手順を指す所が無い |

段階 1〜3 は、作るもの（源、出す仕組み、API リファレンス）と、それを使うワークフローを同じ段階で直す。途中で手順と中身が食い違う期間を作らない。

### 5.1 段階 0 で確かめること

| 確かめ | 中身と合格の条件 |
|---|---|
| 今の文書が通るか | 1.15.0 の 15 文書をすべて入れる。`<p align="center">` に包んだ `<img>`、幅の指定、表、HTML のコメント、コード、UTF-8 の BOM が正しく出る。足した title と今の H1 が重ならない |
| リンクとアンカー | `.md` へのリンクの移し方、記号・重なり・日本語・韓国語の見出しのアンカー、今の手書きの目次を機械で照らす。画像と中のリンクの切れが 0 |
| 翻訳の混在（D-2） | ja・ko のガイドをわざと欠かし、英語の本文と注が出る。訳したページとの行き来、英語だけの仕様のページへの移り。「未翻訳」と「英語だけ」の注を分けられる（3.5） |
| 検索 | en・ja・ko と、英語で代わりに出る本文を検索できる。英語だけの仕様が言語の絞りで消えない。C ABI の名で目当ての節に着く |
| 長いページ | 最大 264 KB の原稿で、組んだ HTML・JS の大きさ、初めの表示、スクロール、目次、検索の起動、メモリを測る。ブラウザの操作が重くならない |
| `base` と `/latest/` | `/native-toolkit/1.15.0/` の形で深い URL を直に開き、CSS・JS・画像・検索が動く。`/latest/` の作り方（3.3）を決める |
| API リファレンスを一緒に置く | Dokka・DocC・Doxygen を本当の道（3.3）で生成して置く。深いページの読み直し、中のリンク、DocC の静的な置き場所の道 |
| 成果物を固定して集め直す | 初めの成果物を Release に添付し、次の試しでは組まずに取って広げるだけにする。古い版のファイルのハッシュが変わらない。変えられないリリースの設定が使えるか |
| これからの大きさ | 測った 1 版の大きさから、10 版・20 版の合計（`/latest/` を含む）を出す。1 GB の中で、出す処理が 10 分に収まる余裕があるか。N の初めの値（4.4）を確かめる |

API リファレンスを組む Actions の時間と、Pages に出す 10 分は分けて測る。

## 6. このトピックから外すもの

- **照合器が artifact を読まなくなる作業**: 宣言の正本をヘッダーへ移し、前の版のヘッダーと比べる（N3）。今の照合器は宣言だけでなく、振る舞いと操作の対応（`check_c_abi_contract_android.py` 312 行）や受け口の対応も見ているので、今の検査を 1 つずつ置き換え先（ヘッダーと書き出しの記号・受け口、目標ごとの前の版の ABI の基準、保守するテストかデータ）に対応させてから外す。大きいので、N3 と合わせた別の項目にした（sdk-maintenance の N31）。L のフォルダーごと消す目標は、その後
- **今の 16 版のフォルダーを外すこと**: J で決める
- **SDK のサポートの決まり**: 4.4。作るなら別の項目にする

## 7. 影響を受けるもの

- ワークフロー: write-manual（版のフォルダーを写す手順）、verify-manual（docs との同期の確認）、release（`manual/<版>/`・`docs/<版>/` の確認、46〜49 行）。design-feature・implement-feature にはマニュアルの工程は無い。`agent-rules/coding-rules/common.md` 20 行のマニュアルの記述と `agent-rules/index.md` 25・26・35 行
- スクリプト: `scripts/common/publish_docs.sh`、`scripts/common/verify_manual.sh`（版を引数に取り、`dist/<版>/` と照らす）、`scripts/<os>/check_manual_c_examples_<os>.py`、`scripts/common/manual_c_examples_common.py`、`scripts/{android,ios,mac}/tests/test_check_manual_c_examples_*.py`、`scripts/android/check_android_dist.py`（manual のパスを持つ）、`scripts/README.md`
- 入口: `README.md`・`README.ja.md`・`README.ko.md`、`docs/README.md`、`manual/README.md`
- skills: `.claude/skills/write-manual`・`verify-manual`、`.codex/skills/write-manual`
- 隣のリポジトリ: `unity-native-plugin` は native-toolkit の manual・docs のパスを指していない（dist とタグだけ。2026-12-12 に確かめた）

## 8. 決まったこと（2026-12-12、利用者）

| # | 決めたこと | 決まったこと |
|---|---|---|
| Q1 | 道具 | Astro Starlight（4.1）。段階 0 の試作が Actions で通ったら確定する。次点は Docusaurus で、替える条件は 4.1 |
| Q2 | 新しい源の場所 | `website/`（凍結した `manual/<版>/` と分ける） |
| Q3 | 出した版の文書の直し | 仕様のページとガイドの誤り（約束を違えて書いたもの）だけ直す。新しい改訂の添付を足して目録を進め、前の改訂は消さない。API リファレンスはその版のまま |
| Q4 | 独自のドメイン | 使わない（DNS と証明書の手入れが増える。後から足せる） |
| Q5 | 組み上がりの保存場所 | GitHub Release の添付（4.2 の (c)）と、リポジトリの中の目録。添付は消さない規則にする |
| Q6 | サイトに載せる版 | 新しい版から N 個（初めの値は 3。段階 0 の測りで確かめる）と `/latest/`。大きさ（例: 700 MB）は見張りで、超えたら出す仕事を止めて知らせる。外れた版は Release の添付とタグの Markdown へ案内する（4.4） |

Q6 は v2 の「大きさの上限に収まるだけ載せる」から直した。大きさで決めると、どこまで古い版が見られるかが版の大きさで変わり、読み手に分かりにくい。ふつうの文書サイトは、載せる版を決まりで決める。

## 9. 危ないこと

- 初めての CI になる（文書を組むだけ。テストは流さない）。macOS のランナーの時間と、DocC を組む Xcode の版
- Pages の 1 GB（4.4）。道具より大きい危なさ。載せる版の数と大きさの見張りで収める
- Starlight は 0.x で、小さな版でも壊れる変更がありうる。版ごとに lockfile を持ち、出した版は組み直さないので、影響は次に組む版だけ。ただし lockfile はランナーと Node までは固定しない
- Astro の会社が Cloudflare に入り、Cloudflare は自社の Nimbus を使っている。Starlight に人手が回りにくくなるおそれ（4.1）。替える条件は 4.1、替えても新しい版だけ
- ページを分けるときの約束の取りこぼし（3.4 の棚卸しで防ぐ）
- 仕様のページと実装の食い違い。エラーの表のように機械で作れるものは生成し、手で書く部分はレビューを通す
- Release の添付が消えること（4.2 の 4）
- (c) は独自の形なので、集めて確かめる仕事を自分で保つ。小さく作り、段階 2 の試し（添付を外す、上限を下げる）で守る
- 組み上がった古い版の JS の不具合や外のリンクの切れは直さない（組み直さない代わり）

## 10. v1 からの違い（1 回目のレビュー、2026-12-12）

- 大きさ: 1 版 94 MB を `docs/1.15.0` で測り直し、1 GB に約 11 版、約 8 か月で届くと書いた。残す版の決まり（Q6）と 1 版を小さくすることを足した
- 版の出し方の約束: 添付の中身、目録と SHA-256、欠けたら出さない、添付を消さない、改訂の足し方を書いた（Q3・Q5 を直した）
- 1.15.0 の組み方を、文書用のタグと、コミット済みの `docs/1.15.0` の写しに決めた。D-1 の「タグから組む」の読み方を書いた
- DocC の置き場所の道は `.doccarchive` の変換で決まることを直した
- 分け方の棚卸し（3.4）と翻訳の照らし方（3.5）を足した
- 段階 0 を Actions の上の試作にし、作るものとワークフローを同じ段階で直す形にした。照合器の作業（前の段階 5）を外し、別のトピックにした（6 章）
- API リファレンスの URL を OS と言語で分けた 1 つの形にした
- 照合器が読むもの、影響を受けるファイル（README の 3 言語、skills、自己テスト、`common.md`）の漏れを直し、design-feature・implement-feature の誤りを消した
- 数の直し: 1 ページ 54〜264 KB、画像 42 MB、write-manual のステップ 2、コミットするのはワークフロー

## 11. v2 からの違い（Q1〜Q6 の決定と道具の見直し、2026-12-12）

- 8 章を「決まったこと」にした。Q1〜Q5 は推奨のとおり。Q6 は載せる版を数で決め、大きさは見張りにした（4.4）
- 道具: Codex に一から選んでもらい、同じ結論になった。表に Hugo と Docsy、Sphinx と MyST、mdBook、Nimbus を足し、Docusaurus に替える条件を書いた（4.1）
- 事実の直し: Cloudflare が Starlight に移ったのは 2024 年（記事は 2025-01-08）で、今は Nimbus。Docusaurus の注は部品の差し替えが「要る」のではなく、組む前にページを作る道もある。Docusaurus のふつうの Markdown の設定は試験扱い。Rspress を採らない理由を、訳の無い本文ページを英語で出せないことに直した
- ふつうの文書サイトに合わせて足した: 古い版の帯、canonical、外した版の案内（3.3）
- `/latest/` は写しでは動かないかもしれないので、作り方を段階 0 で決める（3.3）
- 注を「未翻訳」と「英語だけ」に分けること、ja・ko の検索で英語だけのページが消えないこと（3.5）
- 段階 0 の確かめを 5.1 の表にした（Codex の挙げた 9 つ）
- 道具の使い方を狭く保つ（3.2）
- SDK にサポートする版の決まりが無いことを書き、外すものに足した（4.4、6 章）
