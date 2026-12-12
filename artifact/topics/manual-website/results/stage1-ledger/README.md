# 段階 1 の台帳（1b: 単位、ja・ko の当て方、行き先の表）

設計 v2（`plans/2026-12-12-stage1-design-v2.md`）の 4 章の 1b の分。元は `manual/1.15.0/` の 15 ファイル（最後に変えたコミット `6bef53f8`）。

## 道具（`tools/`）

| ファイル | 中身 |
|---|---|
| `ledger_lib.py` | 単位に切る（`split`）、GitHub のアンカー（`github_slug`・`anchors`）、言語ごとにコメントを除く（`code_only`） |
| `align.py` | ja・ko を英語に当てる（4.4）。`alignment.tsv`・`names-warnings.tsv`・`code-diff.md` を出す |
| `resolve.py` | 行き先の表を英語の全単位に当て、ja・ko は当てた英語に従わせる（当て方は確かめ直す）。`plan.tsv`（全単位の行き先と前の空行の数。頭に 15 ファイルの SHA-256）、`anchors.tsv`（古いアンカー → 新しいページと id）、`links.tsv`（置く単位の全リンクの行き先）、`markers.tsv`（仕様の `spec-todo` の印）を出す |
| `remark_blocks.mjs` | 切り方の確かめ用。remark（GFM）の読み方で、塊の種類と行の範囲を出す |

```sh
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/align.py manual/1.15.0 <出力先>
python3 -I artifact/topics/manual-website/results/stage1-ledger/tools/resolve.py artifact/topics/manual-website/results/stage1-ledger/routes.toml <出力先>
```

出力は道具から作り直せるので、ここには置かない。台帳そのもの（どの単位を新しい原稿のどの行に置いたか）は 1c の移すスクリプトが作る。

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
- 落とす単位: 目次（`toc`）、言語の切り替え（`language-links`）、区切りの線（`hr`）、「Back to Manual Top」と index の「API usage」と index の頭の段落（`replaced`、置き換え先と残るものを表に書いた）、空行（構造の記号。移すスクリプトが書き直す）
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
