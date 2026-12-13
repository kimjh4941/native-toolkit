# 段階 3 の 3b・3c（API リファレンスを Actions で組む、リリースの手順）

- 日付: 2026-12-13
- 出所: [設計 v2](../plans/2026-12-13-stage3-design-v2.md) の 4〜7 章
- レビュー: [3b・3c のレビュー](../reviews/2026-12-13-stage3-implementation-review.md)
- 作業のブランチ: `feature/NTKIT-20`
- 外への操作は行っていない

## 作ったもの

| ファイル | 中身 |
|---|---|
| `website/scripts/build_api.py`・`api_checks.py` | 7 つの API リファレンスを作り、ソース・コンパイラの出力と照らす。1 つでも欠ければ止まる |
| `website/api-roots.json` の `make`、`website/api-tools.json`、`website/api-known-gaps-{android,mac,windows}.txt` | 作り方の表、道具の版（Xcode・Doxygen）、ヘッダーの説明の既知の抜け（Android 222、macOS 118、Windows 96。iOS は 0） |
| `website/scripts/set_release.py` | `release.json` を、配布物の名から進める |
| `website/scripts/assemble_version.py`・`site_archive.py`・`site_release.py`・`site_common.py` | API の出力を受け取る。添付を 2 つに。公開の前に全ファイルを照らす |
| `.github/workflows/site-build.yml` | `plan`・`api`（macos-26）・`build`・`release` の 4 つの仕事 |
| `scripts/common/verify_manual.py` | 検査 11（版の案内）、12（凍結した版のフォルダー） |
| `agent-rules/workflows/` の `release`・`publish-site`・`write-manual`・`verify-manual`、`agent-rules/index.md` | 設計の 6 章のとおり |

## 消したもの

- ソースの隣の生成物 1,212 ファイル（R-1）。置かれていた 4 か所は `.gitignore` に入れた
- `scripts/common/publish_docs.sh`、`ios/generate_docc.sh`、`mac/generate_docc.sh`（R-2）

`docs/`・`manual/` は 1.15.0 までの記録として残し、README にそう書いた。

## 確かめたこと

| 対象 | 結果 |
|---|---|
| 本物の 7 つ（この変更をコミットした写しの木） | 64 秒で作れた。公開の名: Kotlin 125、Android の C 285、iOS の Swift 700・C 350、macOS の Swift 683・C 346、Windows 280 |
| `docs/1.15.0` との比べ | 減ったページ・記号は無い |
| もう一度作ったときの違い | DocC の JSON の並び順（と索引のファイル）だけ |
| まとめ | `site-1.15.0-1.tar.gz` 25.6 MB、`docc-1.15.0-1.tar.gz` 1.7 MB。`check_site.py --assembled` の問題 0 |
| 未コミットの変更がある木から作ったもの | 「試し」と記録され、まとめる道具が断った |
| 自己テスト（`test_scripts.sh website common`） | 14 ファイルすべて合格 |
| 自己テストの強さ | 道具に変異を 87 個入れ、すべて見つかった |
| 1.16.0 の通し（レビュー。偽の `gh`、本物の生成） | 版を進める → 版の案内 → 製品のタグ → リハーサル → 公開 → 目録、改訂 2、次の版 1.17.0 まで通った |
| `verify_manual.sh`、`npm run check`、C の例の照合器 4 本 | 問題 0（Windows の compile だけは、この Mac に MSBuild が無いので SKIP） |

## 設計から変えたこと

| 所 | 設計 v2 | 変えた後 | 理由 |
|---|---|---|---|
| 4.2 の「C の 3 つは Doxygen の警告 0」 | 警告が出ないことを見る | 説明の無い名も載せる設定（`EXTRACT_ALL`）を切って、見るためだけにもう一度読ませる。Android と macOS の C にも、R-6 と同じ既知の抜けの一覧を置く | **設計の前提が誤っていた。** この設定だと Doxygen は説明の抜けを言わない。実際には Android に 222（関数 118 を含む）、macOS に 118 の抜けがあった。1.15.0 でも同じで、今回増えたものではない |
| 4.2 の Doxygen のリンク | 行き先のファイルがある | ページの中の場所（アンカー）も見る | 名の一覧だけが残り、下の説明が消えた形を見つける |
| 4.1 の「飛ばさない」 | 道具の失敗・版の違い・`error:` で止まる | Dokka が外の API の一覧を取れなかったときも止まる | 外のサイトが一瞬落ちるだけで、Kotlin・Android の API へのリンク 3,607 本が消えたまま成功する |
| 6.1 の `set_release.py` | 今の版より小さければ止まる | 同じ版をもう一度流せば、配布物に合わせ直す | 組み直した配布物の版が下がると、手で書くしかなくなっていた |
| 6.1 の版の案内 | 一番上の見出しが `release` 以上 | `release` と同じ版の見出しがある（上に先の版があってもよい） | 先の版だけがあって、出す版の案内が無いのを見つける |
| 6.2 のチェックリスト | ― | README が `docs/latest` を最新として案内していないことを足した | 段階 5 を忘れてタグを押すと、その版の README は直せない（R-5） |
| 5 章の `on.pull_request.paths` | 見る道を大きい単位で書く | 目録だけの PR を除く形（`paths-ignore`） | GitHub は差分の先頭 3,000 ファイルしか `paths` と照らさない。1.13.0〜1.15.0 のリリースの差分はどれも約 1 万ファイルで、ソースの変更が後ろに来ると仕事が黙って動かない。見る道の一覧を保つ必要も無くなる |

## 残ること

- **3d**: 下書きの PR で本物の Actions を試す（PR を作る許可が要る）。見るもの: ワークフローの書式、ランナーの道具（Homebrew の graphviz、Gradle が取る JDK）、時間。Android の NDK（30.0.16248370）がランナーに無く、道具が自動で取る見込み（手元で 2 分 20 秒）。時間が分かったら、release のワークフローの「10 分ほど」を直す
- 本物で確かめるのはリリースのとき: タグからの公開、2 つの添付、Pages
- ヘッダーの説明の抜け: [整備の項目](../../sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md) の N13。直すと配布物を作り直すことになるので、E と一緒に行う
- 段階 5（README をサイトへ向ける）は 1.16.0 のリリースの前
- `results/stage1-ledger/README.md` が 20 KB を超えていて、リリースのチェックリストの「artifact の README」で止まる。リリースの前に分ける
