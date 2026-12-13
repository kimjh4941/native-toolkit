# 段階 2 の 2b（出す仕組みを作る）

- 日付: 2026-12-13
- 出所: [設計 v2](../plans/2026-12-13-stage2-design-v2.md) の 3〜6 章・8 章
- レビュー: [2b のレビュー](../reviews/2026-12-13-stage2b-review.md)
- 作業のブランチ: `feature/NTKIT-20`
- 外への操作は行っていない（GitHub は読んだだけ）

これで段階 2 は「作り終えた、公開待ち」になる。終わりの条件の 1〜3 は、1.16.0 のリリースのときに本物で確かめて閉じる。

## 作ったもの

| ファイル | 中身 |
|---|---|
| `website/api-roots.json` | API の 7 つの置き場所の、ただ 1 つの表 |
| `website/versions.json` | 目録。今は空（`before_website` は 1.15.0 まで） |
| `website/scripts/site_common.py`・`site_archive.py`・`site_gh.py` | 共通の部品: 住所、約束 1、固める・広げる・照らす、GitHub への聞き方 |
| `website/scripts/site_manifest.py`・`assemble_version.py`・`site_release.py`・`deploy_site.py`・`check_live.py` | 設計の 3 章のとおり。`site_release.py` はタグの確かめと Release への添付（設計では `site-build` の中身として書いた所） |
| `website/scripts/check_site.py` | `--assembled`、版の一覧へのリンク、作者のドメインの付いたリンクを止める、約束 1 の形 |
| `website/src/components/Banner.astro`・`src/routeData.ts`・`astro.config.mjs` | 帯の空の場所、根からの道のリンク、題の版、「版の一覧」 |
| `.github/workflows/site-build.yml`・`site-deploy.yml` | 設計の 5 章 |
| `agent-rules/workflows/publish-site/workflow.md`、`.claude/skills/publish-site` | 足す・直す・戻す手順と規則 |
| `website/scripts/tests/` | 自己テスト 6 ファイル・89 件。偽の `gh`、作り直さない約束 1 の見本（ページと、記録入りの固めた一式） |

## 確かめたこと

| 対象 | 結果 |
|---|---|
| 手元の通し（本物の原稿、API は `docs/1.15.0` と、手元の `.doccarchive` を版の道で変換し直したもの） | 1.15.0 の改訂 1・2 と 1.16.0（試し）を組み、偽の GitHub に公開し、目録に足し、集めて配った。`check_live.py` は 66 か所を読んで問題 0 |
| ブラウザ（画面なしの Chrome） | 1.15.0 に帯が出る（日本語）。DocC の画面、版の一覧、`/latest/` と `/latest/api/…` の転送、載せていない版から一覧への案内、404 |
| 検索 | 3 言語、両方の版で動く。帯の文は索引に入っていない |
| 固めた一式だけ | 広げて `python3 -m http.server` で配り、ページ・API・検索の索引が開く |
| 大きさ | 1 版 72 MB（添付 25 MB）、2 版で 145 MB。上限 700 MB |
| 自己テストの強さ | 道具に変異を 76 個入れ、すべて見つかった（75 個は自己テスト、1 個は `test_check_site.py`） |
| Actions の取り出し | 同じ sparse の一覧だけの clone で、`verify_manual.sh` と C の例の照合器 4 本が通る（compile は SKIP） |

## 設計から変えたこと

| 所 | 設計 v2 | 変えた後 | 理由 |
|---|---|---|---|
| 5.1 の 4 | DocC の根の `index.html` の直しは 1.15.0 の例外（P-8 で外した） | まとめる道具が、どの版でも DocC の根を入口への転送ページに替える | `--hosting-base-path` を付けて変換し直しても、根の `index.html` は `/js/…` を指したままだった |
| 5.1 の 1 | 2 段の取り出しと、製品のタグの木だけの取得 | 履歴ごと（中身なし）取り、`dist/<版>` だけ後から足す | タグのつながりを手元の git だけで確かめられる |
| 5.1 の 5 | `build-files.json` は `build-info.json` を除く | 同じ。加えて、`build-info.json` が `build-files.json` の SHA-256 を持つ | 一覧そのものの差し替えも見つける |
| 5.1 の 2 | 改訂の番号で、最初か改訂かを分ける | 公開済みの改訂があるかで分ける | 最初の番号が公開の前に失敗すると、次の番号が「前の改訂が無い」と拒まれ、何も出せなくなる |
| 5.1 | リハーサルは添付と取り直しを試す | 次のタグと同じ確かめ（つながり、変えた所、前の API を使う道）も受け、通ったコミットにタグを押す | 本番と違う道を試しても、戻せない操作の前の確かめにならない |
| 5.1 の 6 | タグのコミットの道具で添付・公開する | 添付・公開する道具だけは `main` のものを使う | タグを押した後でも、公開する道具の誤りを直して流し直せる |
| 5.2 の 1 | Release が公開済みで、digest が合うことを見る | 加えて、載せる行の Release の題が `[withdrawn]` なら止める | 取り下げた改訂が、手で書いた目録から出るのを防ぐ |
| 5.2 の 6 | 今のサイトと比べる | 今のサイトが読めないときは、そう書いて進む | サイトが壊れたときの直しを、比べられないという理由で止めないため |
| 5.3 | `api-roots.json` の入口を見る | 各版の `build-info.json` に入れた一覧で見る | 古い版は、後から足した API を持っていない |

## 段階 3 への申し送り

- `site-build` の `build` が、API の木を `$RUNNER_TEMP/api/<api-roots.json の path>/` に待っている（`api/` の段は重ねない）。別の仕事で作るなら、成果物で渡して、ここに広げる。無ければ理由を出して止まる
- DocC は、版の入った道（`native-toolkit/<版>/api/ios/swift`）を `--hosting-base-path` に渡して変換する。違えば `check_site.py --assembled` が止める
- **Actions の `GITHUB_TOKEN` で押したタグは、ほかのワークフローを動かさない。** release のワークフローを Actions に移すなら、`site-build` を別の方法で呼ぶ（今の release は手元から `git push` するので当たらない）
- `.doccarchive` などの組む前の出力も、同じ Release に添付する（企画 4.2 の 1）。`site_release.py` の `fill_draft` は、添付が 1 つだけのことを確かめているので、ここを広げる

## 確かめていないこと（1.16.0 のリリースのときに確かめる）

- 本物の Actions・Pages・Release での動き。ワークフローは、書式（YAML として読めること）と形のテストだけで、`actionlint` も流していない
- `site-build` の改訂 1 は、段階 3 が API の木（`$RUNNER_TEMP/api`）を作るまで、理由を出して止まる
- 変えられないリリースを有効にした本物の GitHub での、添付と公開

公開の前に、`site-build` の検査だけの仕事を PR で動かせば、書式と環境の誤りは先に見つかる（PR を作る許可が要る）。
