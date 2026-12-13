# 段階 1 の 1b（台帳の道具と行き先の表）— レビュー

- 日付: 2026-12-12
- 対象: [results/stage1-ledger/](../results/stage1-ledger/ledger-record.md) の `tools/`（`ledger_lib.py`・`align.py`・`resolve.py`）と `routes.toml`
- レビューした者: サブエージェント（道具のコードの正しさ。github-slugger と mdast で全見出しのアンカーを作って比べ、全コードの塊で引用符の閉じを確かめた）と Codex（設定のモデル。行き先の表が設計に合うか、仕様に移す節の扱い）。観点が違うので 2 本にした
- 結果: A 3 件、B 9 件、C 8 件（サブエージェントの C のうち、拾わないリンクの形は A-3 に、`unused-image` は B-9 に入れた）。A と B はすべて直した。C は 5 件を直し、3 件は 1c への申し送り

## A（直した）

| # | 出した者 | 指摘 | 直し |
|---|---|---|---|
| A-1 | Codex | `[spec] mode` を `resolve.py` が読んでいない。`todo` にしても ja・ko の訳が落とし扱いのまま | `mode` を読み、`todo` では仕様に移す節をガイドに残して `markers.tsv` に印を出す。2 つの mode で流してエラー 0 |
| A-2 | Codex | 仕様に移す「macOS / Append / Append keeps the privacy …」は「same pairing as above」とガイドに残る測定の条件を指していて、仕様の側では意味が切れる | 仕様に移す候補から外し、ガイドに残して `[[marker]]` を置いた（31 → 30 節） |
| A-3 | サブエージェント・Codex | ファイルだけを指すリンク（`](notification.md)`）を拾っていない。元の 1 ファイルが 4 ページに分かれるので行き先が 1 つに決まらず、1c で切れたまま残る | すべてのリンクの形を分けて扱い、分からない形は止める。機能のファイルだけを指すリンクは、リンクを置いたページと同じ OS の機能のページに向ける（`index.md` 490 行 → `guide/ios/notification`、`share.md` 2084 行 → `guide/macos/dialog`。ja・ko も同じ）。`links.tsv` に全リンクの行き先を出す |

## B（直した）

| # | 出した者 | 指摘 | 直し |
|---|---|---|---|
| B-1 | サブエージェント | `github_slug` が `` `dist/<version>/` `` の `<version>` を HTML として消し、アンカーを誤る（`artifact-locations-distversion` が正） | HTML を外すのはコードの外だけにした |
| B-2 | サブエージェント | `<!-- id: … -->` の次の行の見出しが HTML の塊に飲まれる。設計 3.1 の形の新しい原稿を `split()` で読むと見出しを見失う | `<!--` で始まる塊は `-->` の行で閉じる（CommonMark の HTML の塊の 2 番）。見本を remark と比べて一致 |
| B-3 | サブエージェント・Codex | `resolve.py` が ja・ko を確かめずに `zip` で組にする | 節ごとに種類と見出しの段の並びを比べ直し、違えば止める。15 ファイルの SHA-256 を `plan.tsv` の頭に書く |
| B-4 | サブエージェント | `[[unit]]` で見出しを残すと id と段が付かず、そこへのリンクを「届いた」と数える | `[[unit]]` の見出しは title か落としだけにし、ほかは止める |
| B-5 | サブエージェント | 空行がすべて落としで、どの単位の間に空行があったかが残らない。1c で表や詰まった箇条書きが壊れる | `plan.tsv` に `gap`（単位の前の空行の数）を出す |
| B-6 | Codex | share の iOS・macOS の「Threads and presenting」の頭の段落（「以下の例は async の形を使う」）はガイドの例の説明で、仕様に移すと意味が切れる | `share.md#466`・`#786` を `[[unit]]` でガイドに残す |
| B-7 | Codex | 候補の決まりを当てると、Windows の clipboard の「Setup / Write options」と dialog の「Windows / NativeToolkit::Dialog」も検討に入る | どちらもガイドに残し `[[marker]]` を置いた。コードのある約束の節（各 OS の Error Handling、One request one result、Canceling a dialog など）にも `[[marker]]` を置いた（16） |
| B-8 | Codex | 1 つの H1 から複数のページの title を作るのは、設計 4.5 の一対一の条件に合わない | 1c への申し送り: title は front matter の派生として台帳に書き、照合器は文と行き先のページを比べる（README） |
| B-9 | サブエージェント | 使われない画像 5 枚が `routes.toml` に無く、1c が機械で読めない | `[images] unused` に書き、`resolve.py` が元と照らす |

## C

- 直した:
  - ` / ` を含む見出し（`Read / Inspect` など 7 つ）の道を、文字列の前方一致ではなく祖先の道の一覧で照らす
  - 仕様のページの枠の id を、重なりの確かめに入れる
  - `## C#` の title が `C` になる（閉じの `#` の前に空白が要る）
  - xml の `'` を引用符として扱わない
  - 落とした目次の見出しの欄を `drop` にした
- 1c への申し送り（今の原稿には当たらない）:
  - `#` の言語で `'a#b'`・`${x#y}`・URL の `#frag` を除いてしまう（今の `#` の言語は cmake だけで、当たり 0）
  - 位置で当てるので、同じ種類どうしの並べ替えは種類の確かめでは捕まらない（言語の切り替えの項目はどれも落とすので害は無い）
  - 項目の中の空行を含む fence は `split` が止まる（今の原稿に無い）
