# 段階 1 の台帳（1b: 単位、ja・ko の当て方、行き先の表。1c: 移すスクリプト、照合、台帳）

設計 v2（`plans/2026-12-12-stage1-design-v2.md`）の 4 章の 1b と 1c の分。元は `manual/1.15.0/` の 15 ファイル（最後に変えたコミット `6bef53f8`）。

## 道具（`tools/`）

| ファイル | 中身 |
|---|---|
| `ledger_lib.py` | 単位に切る（`split`）、GitHub のアンカー（`github_slug`・`anchors`）、言語ごとにコメントを除く（`code_only`） |
| `align.py` | ja・ko を英語に当てる（4.4）。`alignment.tsv`・`names-warnings.tsv`・`code-diff.md` を出す |
| `resolve.py` | 行き先の表を英語の全単位に当て、ja・ko は当てた英語に従わせる（当て方は確かめ直す）。`plan.tsv`（全単位の行き先と前の空行の数。頭に 15 ファイルの SHA-256）、`anchors.tsv`（古いアンカー → 新しいページと id）、`links.tsv`（置く単位の全リンクの行き先）、`markers.tsv`（仕様の `spec-todo` の印）を出す |
| `remark_blocks.mjs` | 切り方の確かめ用。remark（GFM）の読み方で、塊の種類と行の範囲を出す |
| `move.py`（1c） | 移すスクリプト。`resolve.py` で表を確かめてから、3 言語の新しい原稿（`website/src/content/docs/`）と `ledger/` を書く |
| `check_move.py`（1c） | 照合のスクリプト。`move.py`・`resolve.py` を読まずに、元・`ledger/ledger.tsv`・新しい原稿から確かめる（下の「照合」） |
| `test_check_move.py`（1c） | 照合の自己テスト。誤りを 1 つずつ入れ、台帳の新しい行のハッシュを見ない設定で、すべて見つかることを確かめる |
| `convert_images.py`（1c） | PNG を可逆の WebP にし、戻した画素を元と比べる。`ledger/images.tsv` を書く |

```sh
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/align.py manual/1.15.0 <出力先>
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/resolve.py artifact/topics/manual-website/results/stage1-ledger/routes.toml <出力先>
```

`align.py` の出力は作り直せるので置かない。`ledger/` は移したときの記録として置く（`move.py` が `resolve.py` の表と一緒に書く）。

```sh
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/convert_images.py
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/move.py
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/check_move.py
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/test_check_move.py
```

| `ledger/` | 中身 |
|---|---|
| `ledger.tsv` | 元の 15 ファイルの全単位（17,294）の行方: 置いた（新しいページと行の範囲、両方の SHA-256、加えた直しの種類）、落とした（理由）、title にした。頭に元のファイルの SHA-256 |
| `plan.tsv`・`anchors.tsv`・`links.tsv`・`markers.tsv` | `resolve.py` の出力（上の表） |
| `images.tsv` | 画像ごとの元と WebP、寸法、ビットの深さ、大きさ、SHA-256。頭に cwebp の版とオプション |

## 単位に切る

- 15 ファイルのすべての行が、どれか 1 つの単位に属する（`split` が確かめる）。先頭の BOM は外す（`index.md` など 6 ファイルにある）
- HTML のコメント（`<!-- … -->`）の塊は `-->` の行で閉じる。設計 3.1 の id のコメントのすぐ後の見出しを、新しい原稿でも見出しとして読むため
- **切り方の確かめ**: 試作の node_modules の remark（`mdast-util-from-markdown` と GFM）で同じ 15 ファイルを読み、空行以外の単位の種類・始まりの行・終わりの行を比べた。15 ファイルすべてで一致した
- **アンカーの確かめ**: `anchors` で作ったアンカーに、原稿の中の `](#…)` と `](<file>.md#…)` のリンクがすべて当たった（3 言語）。レビューで github-slugger と mdast でも全見出しを比べ、違った 1 つ（`` `dist/<version>/` `` の `<version>` を消していた）を直した

英語の 5 文書の単位:

| 種類 | 数 |
|---|---|
| 見出し | 582 |
| 段落 | 623 |
| 箇条書きの項目（入れ子は親に含める） | 616 |
| 表の行（見出しの行を含む） | 956 |
| 表の区切りの行 | 111 |
| コードの塊 | 423 |
| HTML の塊 | 144 |
| 区切りの線 | 128 |
| 引用 | 4 |

設計 v2 の 2.1 の数との違い: HTML の塊は 148 ではなく 144（中央寄せの画像の段落 143 と、index の目印のコメント 1）。画像 147 枚のうち 4 枚は index の箇条書きの中にあり、HTML の塊ではない。段落は 624 ではなく 623。どちらも 2.1 を数えたときの数え方の誤りで、上の表が remark と一致した数。

## ja・ko の当て方（4.4）

- 見出しの数と段は 3 言語の 15 ファイルで同じ。節の中で、空行と区切りの線を除いた単位の種類の並びも、すべての節で同じだった（止まる節 0、手で書く対応の表は要らない）
- 区切りの線: `dialog.md` だけ「## macOS」の前に `---` があり、ja・ko には無い。区切りの線はサイトで落とすので害は無い
- 当てた 6,918 組を確かめた: 見出しの段、画像の道、コードの塊の言語は、すべて同じ

### コメントを除いても英語と違うコードの塊（3.3）

**0 塊**。ja・ko のコードの塊 846 のうち、そのまま同じが 391、コメントだけ違うのが 455 で、コメントを除いて違うものは無かった。例外の表は要らない。

- コメントの除き方: 塊の言語で決める。`c`・`cpp`・`kotlin`・`swift` などは `//` と `/* */`、`cmake` などは `#`、`xml` は `<!-- -->`。文字列の中の `//` は除かない。言語の書いていない塊はそのまま比べる
- 2.1 で「134 組は主に C の `/* */`」と数えた塊も、行の途中の `/* */` と `//` を除くと英語と同じになった
- 除き方が本物の違いを隠さないことを確かめた: 写しの ja・ko の 3 つの塊にわざと違いを入れ（コードの行に文字を足す、文字列を変える）、3 つとも違いとして出た。コメントを除くと空になる塊は 0

### API の名の集まり（警告だけ）

13 組で、`` ` `` で囲んだ名の集まりが英語と違う。どれも害は無い。

- index の 4 組: ja はサンプルの道を `` ` `` ではなく「」で書いている（名は同じ）
- 9 組: 訳が名を 1 つ多く書いている（`changes`・`options`・`runCatching`・`switch` など。英語の文がその名を指している所）

## 行き先の表（4.2）

`routes.toml`。設計 v2 は `routes.yaml` だが、Python の標準ライブラリで読める TOML にした（リポジトリのスクリプトは標準ライブラリだけを使う。PyYAML は入っていない）。

- ページは 28: 概要 1、OS ごとに導入・2.0.0 への移行・機能のページ（Windows は Share が無い）で 23、仕様の下書き 4
- 機能のページは、OS の章（`## Android`）を 1 ページにし、章の見出しは落とし（ページの title とサイドバーの組が OS を示す）、`###` を `##` に上げる
- title は新しく訳さず、元の見出しの文を使う（機能のページは各ファイルの H1、OS の導入は index の `### Android` など、移行は `##### Migrating the Android library to 2.0.0` など）。仕様の下書きの title だけ新しい英語
- 落とす単位: 目次（`toc`）、言語の切り替え（`language-links`）、区切りの線（`hr`）、「Back to Manual Top」と index の「API usage」と index の頭の段落と index の「What you can learn on this page」（リンクの無い見出しの一覧で、目次ではないので `toc` にしない。サイドバーと各ページの目次に替わる）（`replaced`、置き換え先と残るものを表に書いた）、空行（構造の記号。移すスクリプトが書き直す）
- index の「Artifact locations」は概要にまとめて残す（設計 v2 の 2.3 は OS の導入に配布物を置くが、元は全 OS で 1 つの一覧。OS の導入にも置き場所の文がある）
- 使われない画像 5 枚は移さない（`unused-image`。表の `[images] unused` に書き、`resolve.py` が元と照らす）: `android/share/Example_ShareSampleScreen_ChooserActionCallback.png`、`ios/dialog/Example_IosDialogManager.png`、`mac/dialog/Example_MacDialogManager.png`、`mac/notification/Example_MacNotificationManager.png`、`windows/dialog/Example_WindowsDialogManager.png`

### id

- 規則（3.1）で作った id は、1 ページの中で 2 か所だけ重なった。どちらも `guide/windows/clipboard` で、表に手で書いた（`[[id]]`）: Setup の下の「Write options」→ `setup-write-options`、C ABI の下の「Deferred rendering」→ `c-abi-deferred-rendering`
- 仕様に移す節は、同じ名の節が OS ごとにあるので `<os>-` を頭に付ける（`ios-threading` など）
- 古いアンカーの対応（`anchors.tsv`）: 3 言語の見出し 1,746
- 新しい原稿に置く単位の中のリンク（3 言語の合計）: `move` で節へ 401、ページの頭へ 69、外のサイトへ 12。`todo` では節へ 423（仕様に移さない節の分が増える）。分からない形のリンク（参照形式、`<…>` で囲んだもの、`../` の道など）は止める作りで、今の原稿には無い
- 落とした見出しに向くリンクは、index の「Library integration」への 3 本（ja・ko も同じ）だけだった。3 本とも Android の章から Android の導入を指しているので、表に `anchor = "guide/android/index"` と書いた
- アンカーの無い、ファイルだけを指すリンクは 2 本（ja・ko も同じ）。元の 1 ファイルが OS ごとのページに分かれるので、リンクを置いたページと同じ OS の機能のページに向ける（`index.md` 490 行の `notification.md` は iOS の導入の中 → `guide/ios/notification`、`share.md` 2084 行の `dialog.md` は macOS の章 → `guide/macos/dialog`）

### 仕様へ移す節（決めること）

決まり（4.2）を「自分の分にコードの塊も画像も無く、手順ではなく約束を書いた節で、前後の文に頼らずに読めるもの」に絞って当てると、30 節になった（clipboard 15、notification 7、share 8、dialog 0）。英語の 490 単位（多くは C ABI のエラー値の表）。

- コードのある約束の節（各 OS の Error Handling、One request one result、Canceling a dialog など）と、前後の文を指す節（macOS の「Append keeps the privacy …」）はガイドに残し、仕様には `[[marker]]` で `spec-todo` の印を置く（16）
- 残す節の子の注（macOS の Error Handling の下の「About 1514 and 1515」など）は親と一緒に残し、表と注を分けない
- 移す節の中でも、ガイドの例を紹介する段落（share の「The examples below use …」2 つ）はガイドに残す

設計 v2 のとおり移すと、**ja・ko のページから各 490 単位の訳が消え**、英語の仕様へのリンクの行に替わる（`merged-into-english-spec`）。表の `[spec] mode` で、移す（`move`）か、ガイドに残して仕様には `spec-todo` の印だけ置く（`todo`。印は 30 + 16 = 46）かを切り替えられる。

**決まったこと（2026-12-12、利用者）: `todo`**。段階 1 では仕様に何も移さない。

- ja・ko の読み手が訳を失わない。段階 4 は仕様を「目的と用語、操作 × OS の表、OS ごとの約束」の形に組み直すので、いま断片を移しても書き直しになる。1c から `merged-into-english-spec` の扱いと、ガイドに足す仕様へのリンクの行が無くなる
- 仕様の 4 ページは、枠（`[spec] frame`）と 46 の `spec-todo` の印だけの下書きにし、段階 4 まで公開しない（Starlight の `draft: true`）。1.15.0 のサイトに仕様のページは出ない
- 設計 v2 の 2.4（ガイドに残す仕様へのリンクの行）、4.3 の「仕様へのリンクの行」の直し、4.4 の 4（`merged-into-english-spec`）は、段階 1 では使わない

## 1c への申し送り

- title: 1 つの H1 から OS ごとの複数のページの title を作る。台帳には front matter の派生として書き、照合器は文と行き先のページを比べる（設計 4.5 の一対一の外）
- 空行: `plan.tsv` の `gap` を使い、表の行と詰まった箇条書きの間に空行を入れない
- ja・ko は位置で当てるので、同じ種類どうしの並べ替えは種類の確かめでは捕まらない。`align.py` の画像・コード・API の名の確かめを、移す前に必ず流す
- `#` の言語（今は cmake だけ）で、文字列の外の `'a#b'`・`${x#y}`・URL の `#frag` をコメントとして除く。cmake 以外の `#` の言語が来たら除き方を見直す

## 1c: 移したもの

- 新しい原稿: 英語 28 ページ（概要 1、OS ごとの導入・2.0.0 への移行・機能のページで 23、仕様の下書き 4）、ja・ko 各 24 ページ。計 76
- 移行のページの名は `migrate-2-0`（設計 v2 の 2.3 の `migrate-2.0` は、Astro が URL を作るときに `.` を落として `migrate-20` になり、原稿のリンクと合わなくなるため）
- 仕様の 4 ページは `draft: true` の下書き（枠と 46 の `spec-todo` の印）。本番の組み上がりには出ない
- 機能のページの title は「H1（OS）」（例: `Clipboard Feature (iOS)`）、サイドバーの名は H1 のまま（`sidebar.label`）。元の H1 は 1 つだが OS ごとに 4 ページになり、検索や開いたタブで同じ title が 4 つ並ばないようにした
- front matter に書くのは `title`、`sidebar`（`label`・`order`）、訳の `translation.intro`、仕様の下書きの `draft: true` だけ。値は JSON の形で書く。ほかの鍵や形は `docs_source.py` が誤りにする
- 機械で行った直しは `ledger.tsv` の `changes` の欄に単位ごとに書いた: `level`（見出しの段）、`id`（id のコメント。訳は英語の節のハッシュを `src` に）、`link`、`image`、`release`（版の印）。title にした見出しは `title`
- 版の印に替えたのは、`dist/1.15.0/`、配布物の名（`…-2.0.0.aar`・`.xcframework`・`.nupkg`）、Maven の座標（`…:2.0.0`）だけ。それ以外の「2.0.0」（「Migrating … to 2.0.0」「2.0.0 では返さない」など）は、その版のことを書いた文なので残した
- 空行: 元で隣り合っていた単位の間は元の空行の数（表の行と詰まった箇条書きは 0 のまま）、間に落とした単位があれば 1 つ

## 1c: 照合（`check_move.py`）

- 元の全単位（3 言語）に行方がちょうど 1 つあり（title は使ったページの数だけ）、落としの理由が決まった種類で、元のファイルが台帳を作ったときと同じ。台帳に書いたページはすべてあり、英語の公開するページごとに ja・ko のページがある
- 置いた範囲を新しい原稿から読み、元の単位と一対一で比べる。比べる前に、版の印を 1.15.0 の値に戻し、リンクの行き先と画像の道を外す。見出しは段と文を比べる
- 置き場所は元の見出しで決める（行き先の表は見ない）: 機能のページには、同じファイルの、ページの OS の章（`## iOS` など）の単位だけ。OS の導入には index の `### <OS>` の下の単位だけで、移行のページとはそれを「2.0.0」「1.x」の見出しの下かで分ける。概要には OS の見出しの下でない index の単位だけ。単位の言語はページの言語と同じ
- 1 ページの中では元の順（同じファイルで前から後へ）。空行は、元で隣り合っていた単位の間は元の数（表の中は 0、表の後は 1 など）、間に落とした単位があれば 1 つ
- 落とした形: `toc` は `#` へのリンクの一覧かその見出しだけ、`language-links` は言語の切り替えの行だけ。ja・ko の行方（置いたページ、落としの理由）は当てた英語の単位と同じ
- 版の印は決まった形の所にだけあり（OS も合う）、印に替えるべき数字が残っていない
- リンクは、元のリンクが指していた見出しと同じ文の見出しで、かつ元の見出しを置いた所に届く（別の OS の同じ名の節では通らない）。ページの頭に向くリンクは、元の節の中身か title を持つページに届く。ファイルだけを指すリンクは、同じ OS の同じ機能のページに届く
- 新しい原稿のすべての行が、front matter、見出しの前の id のコメント、空行、置いた範囲、（仕様のページだけ）枠と印のどれか。front matter は台帳から決まる中身とちょうど同じ（余計な鍵も誤り）。仕様のページは見出しが表の枠と同じで、`spec-todo` の印が `markers.tsv` と同じ
- 見出しの段は 2〜6 で 1 段より多く飛ばず、ページの中で段の上げ下げが 1 通り。ja・ko のページは英語のページと同じ id を同じ順に持ち、`src` と `translation.intro` が英語のハッシュと合い、置いた単位の種類の並びが英語と同じ
- 単位に切るのは `move.py` と同じ `ledger_lib.split` を使う。切り方の誤りを両方が同じに見逃すおそれは、remark と 15 ファイルすべてで比べたこと（上の「切り方の確かめ」）で除いた。それ以外（行き先、リンク、空行、front matter、置き場所）は `move.py` と `resolve.py` を読まずに確かめる
- 結果: 問題 0。自己テストで 29 種の誤りを入れ、台帳の新しい行のハッシュを見なくても 29 種とも見つかった。初めの 18 種（段落の 1 行を消す、ja の語を変える、リンクを別の id に、`src` の誤り、余計な行、見出しの段、文の「2.0.0」に印、印に替えずに残った数字、別の OS の印、台帳の行の欠けと重なり、ja の段落の入れ替え、title、id の名、id のコメントの離れ、ページの頭へのリンクの誤り、画像の道、仕様のページの draft、intro のハッシュ）に、レビューの後で 11 種を足した: ページを消す、ja と ko のページの入れ替え、iOS と Android のページの入れ替え（title と台帳も合わせる）、2 行の並べ替え（台帳も合わせる）、別の OS の同じ名の節へのリンク、表の後の空行を消す・表の中に空行を足す（台帳の行も合わせる）、front matter の余計な鍵、仕様の印を消す、仕様の枠の文を変える、本文の段落を `toc` として落とす（台帳も合わせる）。行を動かす誤りは台帳の行の番号も動かし、試したい決まりだけが捕まえるようにした

## 1c: 画像

- 使われる 147 枚を `cwebp 1.6.0 -lossless -exact -z 9 -metadata none` で WebP にした: 41.5 MiB → 16.4 MiB（設計 v2 の 5.1 は 152 枚で 17.5 MiB と見積もった。使われない 5 枚は移さず、`-z 9` で小さくなった）。リポジトリのディスク上（`du`）では 23 MB
- 置き場所は `website/public/images/<os>/<feature>/`（`mac` は `macos`。`images/<os>/Example_Top.png` の 4 枚は `<os>/overview/`）
- 可逆の確かめ: 出力を dwebp で戻し、画素を元の PNG（Python の zlib で読んだもの）と比べた。8 ビットの 145 枚は全画素が同じ
- **例外 2 枚**: `ios/clipboard/Example_IosClipboardManager_PasteControl.png` と `ios/dialog/Example_IosDialogManager_ShowActionSheet.png` は 16 ビットの PNG で、8 ビットに収まらない値を持っていた。WebP は 8 ビットなので、cwebp は各値の上位 8 ビットを取る。2 枚とも全画素が上位 8 ビットと同じことを確かめ、`images.tsv` の `depth` に `16->8` と書いた。8 ビットで見た差は 1 段より小さい（最大 0.93）。2 枚だけ PNG で残すと形式が混ざり照合も 2 通りになるので、WebP にそろえた

## 1c: サイトの土台（`website/`）

- 試作から持ってきて直した: `astro.config.mjs`（`markdown.processor: unified(...)`、OS ごとのサイドバーの組、版の値は `release.json`）、`site-links.mjs`（サイトの根からの画像の道に版の base を足す。`.md` でない相対リンクは止める）
- 新しく書いた: `heading-ids.mjs`（id のコメントを次の見出しに付ける。id の無い見出しや離れたコメントは組むのを止める）、`release-marks.mjs`（版の印を置き換える。知らない印は止める）、`stale-notes.mjs`（古い訳の節の見出しの下に、英語の節へのリンク付きの注）、`PageTitle.astro`（古い訳のページの頭の注）、`content.config.ts`（`translation.intro` を front matter に足す）
- `scripts/common/docs_source.py`（節の読み方、ハッシュ、版の印。照合と訳の道具が共通で使う）と `scripts/common/translation_status.py`（訳の状態。`npm run build` の前に `translation-status.json` を毎回作る。差分を見せる機能は 1d）
- 試作の `Banner.astro` と `routeData.ts` は持ち込まない（設計 v2 の 7 章。段階 2）
- 原稿の決まり（`docs_source.py` と組み立ての両方が止める）: 見出しは文書の一番上の段だけ（引用や箇条書きの中の見出しは止める。id を付けられないため）、`{{…}}` の形は知っている版の印だけ（綴りの誤りを止める）、`release.json` は `release` と `lib.<os>` が x.y.z
- 節のハッシュ（`HASH_VERSION = 1`、`docs_source.py` の頭に約束を書いた）: 見出しの行から次の id のコメントの前までのバイト列（後ろの空行を除く）の SHA-256 の頭 8 桁。空白の変化でも古いと見る（誤って「同じ」と見るより安全なため）。決まりを変えるときは版を上げ、全訳の `src` を一度に付け直す
- リンクと画像: Markdown のものに加え、生の HTML の `<a href>`・`<img src>` も、引用符の種類や大文字にかかわらず直す。`//` で始まるものは外のサイトとして扱う
- 訳の知らせ: 古い節の下の注に加え、英語にあって訳に無い節を、ページの頭の知らせに一覧で出す。訳の無いページは警告（組むのは止めない）。`.mdx` は誤り
- 1d に回すこと: 訳が「同じ」（`ok`）の節の中身の形（表の行の数、コードの塊の数など）を英語と比べる確かめ。組み上がりの見出しの id が原稿の id のコメントとちょうど同じことの確かめ（空行の無い HTML の塊の中の見出しを、`docs_source.py` は見出しと読み、remark は読まない。今の原稿には無い）
- 1e に書くこと: `npm run dev` の間は `translation-status.json` を作り直さないので、訳を直したら dev を起動し直す
- 確かめたこと（Node 26.15.0）: 73 ページを約 10 秒で組めた。組み上がりのサイトの中のリンクとアンカーはすべて届き、版の印は残らず、英語の表 111・コードの塊 423 は元と同じ数。id の無い見出しと綴りの誤った版の印で組むのが止まる。ja の節の `src` を変えると、その節に注、ページの頭に知らせが出る

