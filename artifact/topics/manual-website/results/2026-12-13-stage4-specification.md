# 段階 4 の結果 — 仕様のページ

- 日付: 2026-12-13
- 設計: [stage4-design-v2](../plans/2026-12-13-stage4-design-v2.md)（V-1〜V-3 は利用者が推奨のとおりに決めた）
- レビュー: [stage4-implementation-review](../reviews/2026-12-13-stage4-implementation-review.md)
- 終わりの条件: 4 機能の仕様のページがあり、レビューを通っている → **満たした**。公開は 1.16.0 のリリースのとき

## 1. できたもの

| もの | 中身 |
|---|---|
| `website/spec/<feature>.json` | 手で直すただ 1 つの記録。Clipboard（操作 44・比べる点 31）、Share（18・20）、Dialog（19・14）、Notification（46・27） |
| `website/src/content/docs/spec/` の 4 ページ | 頭の数行だけが手書き。OS を横に比べる操作の表、振る舞いの表、1 つの OS だけの操作、C の関数、エラーの値は道具が作る。下書きと `spec-todo` の印は無くなった |
| `scripts/common/spec_pages.py` | `write`・`check`・`diff`・`accept` |
| 検査 10「specification」 | `verify_manual.sh` から `spec_pages.py check` を呼ぶ |
| サイトの部品 | 仕様のページの英語だけの注、日本語・韓国語の仕様からその言語のガイドへのリンク、ガイドの頭から仕様へのリンク、表の長い名を語の切れ目だけで折り返すこと |
| `check_site.py` | 上のリンクの言語と、ガイドの頭のリンクを照らす |
| 手順 | `write-manual`（記録の直し方）、`verify-manual`（検査の表）、`design-feature`（ほかの OS との対応を設計書に書く） |
| CI | `site-build` が `common` の自己テスト 3 つも流す |

## 2. ガイドの直し（3 言語とも）

- ほかの OS と比べる文を消した（仕様の表にある）
- 「番号はどの OS でも同じ」の誤りを直した（Windows は同じ名でも 9 個の番号が違う）
- 「確かめていないこと」の節を、iOS と macOS の Dialog・Share・Notification に足した
- 実装と合っていなかった所を直した。主なもの: macOS の貼り付けボタン（貼り付け板が空のときに作ると無効のまま）、macOS のだれも作っていない名前の貼り付け板（誤りにならず空として読める）、Windows の通知の予約（過ぎた時刻は断られる。PC が切れていて 5 分を超えると捨てられる）

訳は 1106 節すべてが今の英語と合っている。

## 3. 何で確かめたか

| 事実 | 照らしたもの |
|---|---|
| C の関数とエラーの値 | 各 OS の C のヘッダー（`<os>/…CApi/…/NativeToolkitC/*.h`）。機械が毎回照らす |
| ネイティブの API の名 | 指しているガイドの節に名があることを、機械が照らす |
| 振る舞いの表の語 | ガイドの節と、サブエージェントが開いたソース（下の表） |
| Windows の予約の 5 分と、過ぎた時刻 | Microsoft の文書。Windows では測っていない |

| OS | 開いたソース |
|---|---|
| Android | 4 機能の `Android<機能>Manager.kt`、Clipboard・Notification・Share の `RepositoryImpl`、`DialogError`・`DialogPresenter`・`FragmentDialogPresenter`、`ClipContent`、`NotificationEvents` |
| iOS | Clipboard・Dialog・Notification の管理クラス、Clipboard・Notification の `RepositoryImpl`、`PasteboardResolver`、`ShareContent`、通知の模型（内容・時刻・出来事） |
| macOS | iOS と同じもの、Clipboard の `ClipboardSystemCoordinator`・`ClipboardChangeHub`・`ClipboardChangeMonitor`・`PasteButtonFactory` |
| Windows | 公開ヘッダー `Clipboard.h`・`Dialog.h`・`Notification.h`、Clipboard と Notification の実装 |

Windows の Dialog の実装（`.cpp`）は開いていない。公開ヘッダーとガイドで見た。

## 4. 検査の確かめ

| 確かめ | 結果 |
|---|---|
| `verify_manual.sh` | 13 検査とも OK、警告 0 |
| `npm run check` | 85 ページ、リンク 13,876 本、問題 0 |
| 自己テスト（`website` と `common` の 3 つ） | 13 ファイルとも合格 |
| 本物の木の写しに入れた故障 11 種（設計 6 章の合格の条件を含む） | すべて止まる |
| 言語の違うリンク（組んだサイトに入れる） | 止まる |
| `spec_pages.py` への変異 | 当てられた 72 個のうち 71 個を見つける。残り 1 個は出す文が変わるだけ |
| C の例 | iOS 18・macOS 17・Android 17 がコンパイルできる。Windows は名と訳の一致だけ（この Mac に MSBuild が無い） |
| CI の `build` と同じ範囲だけの写し | 上の検査が全部通る。**Linux ではまだ流していない** |

## 5. 設計 v2 から変えたこと

| 設計 | 今の形 | 理由 |
|---|---|---|
| 下書きの仕様は警告だけ | 止める | 4 つとも書き終えたので、下書きに戻る理由が無い |
| `os_only` の欄 | 無くした。1 つの OS にだけある操作を、道具が別の表に分ける | 同じことを 2 か所に書かない |
| — | `group` の欄を足した | 操作の表を組に分けるため |
| ハッシュで見張るのは `behaviors` が指す節だけ | 表が指す節は全部、コードの例も含めて | 操作だけが指す C の節にも約束がある（レビューの A）。例の中のコメントにも約束がある |
| `accept` が新しい関数を `other_functions` に入れる | 断る。操作に入れるか、`--other` で名指しする | 見ずに通せてしまう（レビューの B） |
| — | `NTK_<機能>_ERROR_*` や関数が、読めない書き方で宣言されていれば止める | 読み飛ばすと、値の抜けた表が正しく見える（レビューの A） |

## 6. 機械で見えないこと

- 振る舞いの表の語が正しいか（節が変われば見直しを求めるだけ）
- `—` が今も正しいか
- C ABI に出さないネイティブだけの API を足したとき。`design-feature` の手順で受ける

## 7. 残ること

- 1.16.0 のリリースの PR で、`site-build` が Linux の上で通ることを見る
- 配布物のコメントの誤りは直さず、[sdk-maintenance の項目](../../sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md) の N32〜N35 に足した
