# マニュアルの Web 化と仕様のページ — 企画（v2）

- 日付: 2026-12-12
- 状態: v2（1 回目のレビューの指摘を直した。v1 との違いは 9 章）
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
| D-1 | 版: 源は 1 つ（版の無い形。main が最新）にし、過去の版はタグから組む。Web は 1.15.0 から出す（全 OS が 2.0.0 の形になった最初の版）。それより前はタグの中の Markdown へ案内する。今の 16 版のフォルダーは消さない（外すかは J） |
| D-2 | 言語: 英語が正本。日本語・韓国語は使い方のガイドだけの翻訳で、見出し・コード・アンカーの対応を機械で照らす。仕様のページと API リファレンスは英語だけ |
| D-3 | 置き場所と公開先: 同じリポジトリに源を置き、GitHub Actions で組んで GitHub Pages に出す。API リファレンスも Actions で組んで同じサイトに載せ、サイトができたら `docs/<版>/` のコミットをやめる |

D-1 の「タグから組む」は、この企画では「各版を、その版のタグ（と文書用のタグ）から 1 回だけ組み、組んだものを保存して使い回す」と読む（4.2）。1.15.0 だけは例外で、タグ `1.15.0` に新しい源が無いので、移した源を指す文書用のタグから組む（4.3）。

## 3. 目標の形

### 3.1 3 つの層

| 層 | 中身 | 正本 | 言語 |
|---|---|---|---|
| API リファレンス | 型・関数・引数・戻り値・エラーの列挙 | Kotlin・Swift・C++ の doc コメントと C ABI のヘッダー（生成） | 英語 |
| 仕様のページ | 機能ごとの振る舞い: OS ごとの対応の表、権限、制限、エラーの意味（OS の差）、スレッドと寿命、確かめていない組み合わせ | 仕様のページの Markdown。エラーの表は `scripts/common/c_abi_error_numbers.json` から生成する | 英語 |
| ガイド | 導入（配布物の置き方、ビルドの設定）、使い方の手順とコード例、サンプル、移行の手引き | ガイドの Markdown | 英語が正本、日本語・韓国語は翻訳 |

- 仕様のページの元: 今のマニュアルの約束（3.4 の棚卸しで全部を拾う）、各 C ABI の設計書の最終版、決定の文書、終わりの記録、段階 4 の仕分け（MS-S5・MM-1・N28 の「確かめていない」）
- 照合器が artifact を読まなくなる作業（宣言の正本をヘッダーへ、前の版との比べ）は、このトピックから外し、N3 と合わせた別のトピックにする（6 章）。サイトを出すことの前提ではなく、L のフォルダーごと消す目標の前提

### 3.2 源の形（案。道具で変わる）

```text
website/                 サイトの設定と源（Starlight の形）
  guide/<feature>.md     英語。ja・ko は道具の多言語の形で置く
  spec/<feature>.md      英語だけ
  images/<os>/<feature>/
  versions.json          出した版の一覧（4.2 の目録）
manual/<版>/             今の 16 版。凍結（D-1。外すかは J）
```

- 源の場所を `manual/` の直下にしない案を推す（8 章の Q2）。凍結した 16 版と新しい源が同じ階層に並ぶと、agent も人も取り違える

### 3.3 公開の形（案）

- URL: `https://kimjh4941.github.io/native-toolkit/<版>/…` と `/latest/…`（既定のドメイン。独自のドメインは 8 章の Q4）
- 版の切り替え: 1.15.0 から。サイトに残さない版と 1.14.0 以前は、版の一覧のページから、Release の添付（組んだもの一式）とタグの中の Markdown へ案内する
- API リファレンス: OS と言語で分ける。`/<版>/api/android/kotlin/`（Dokka）、`/api/android/c/`、`/api/ios/swift/`（DocC）、`/api/ios/c/`、`/api/mac/swift/`、`/api/mac/c/`、`/api/windows/cpp/`（Doxygen）。今の `publish_docs.sh` の出力（`android_library`・`android_library_capi`・`IosLibrary`・`IosLibraryCApi`・`MacLibrary`・`MacLibraryCApi`・`WindowsLibrary`）と 1 対 1。段階 2 で、この形の深いリンクが開けることを確かめる

### 3.4 中身を落とさない分け方

ガイドと仕様に分けるとき、見出し・コード・表の行を比べるだけでは、文の中の約束（例: `manual/1.15.0/share.md` 202 行の listener のイベントの取りこぼしと例外の扱い、1873 行の確かめていないサービスの題）を落としても分からない。

- 段階 1 で、今の英語のページを段落・箇条書き・表の行・コードの単位で棚卸しし、1 つずつ行き先（ガイドのどこ、仕様のどこ）か、消す理由を付けた表を作る。理由の無い落としが 0 であることを機械で確かめ、消す理由はレビューを通す
- サイトを出す前に、今のマニュアルの約束をすべて仕様かガイドに置く。仕様の中身を足すのは段階 4

### 3.5 翻訳の照らし方

- ガイドのページと節に、変わらない id を付ける（見出しの文に頼らない）
- 機械で止めるもの: 節の並びと id が英語と同じ、コード例が英語と同じ（または共通の部品から入れる）、アンカーが組んだ後に辿れる、訳のページに元の英語の版（ハッシュ）が書いてある
- 訳が無いか古い（元のハッシュが今の英語と違う）ページは、その旨を出して英語を見せる（Starlight の未翻訳の注を使う）。言い回しが正しいかは機械では分からないので、訳を直したときにレビューする

## 4. 道具と版の出し方（2026-12-12 に調べた）

別のエージェントが公式の文書・リリース・保守者の告知で調べ、もう 1 つのエージェントが出典で照らした（出典は 4.5）。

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
| (a) 出すたびに全部のタグを組み直す | 簡単。ただし古いタグには古い Xcode・Node が要る。GitHub のランナーは古い Xcode を外すので、いずれ古い版が組めなくなる | 採らない |
| (b) `gh-pages` ブランチに版ごとの組み上がりを積む（`mike` の形） | 版ごとに 1 回だけ組む。ただし生成物がリポジトリの履歴に積もる（D-3 で `docs/` のコミットをやめるのと同じ問題がブランチに移る） | 採らない |
| (c) 各版を 1 回だけ組んで GitHub Release に添付し、出すときは目録にある添付を集めて Pages に上げる | 道具は版の機能を使わない。Release の添付は 1 ファイル 2 GiB 未満・1 リリースに 1000 個まで・合計と帯域の上限は無い | **推す**（8 章の Q5） |

(c) の約束（どれも段階 2 で作り、段階 0 で試す）:

1. **添付の中身**: 組み上がったサイト一式（その版の分）、組む前の出力（`.doccarchive`、Dokka と Doxygen の HTML）、組んだ記録（元のコミット、文書用のタグ、道具と Xcode の版、各ファイルの SHA-256）。DocC の置き場所の道は `.doccarchive` を変換するときに決まる（`ios/generate_docc.sh`・`mac/generate_docc.sh` の `docc process-archive transform-for-static-hosting`）ので、`.doccarchive` を残せば古い Xcode なしに置き場所を変えられる
2. **目録**: `website/versions.json` に、出した版、添付の名前と SHA-256、改訂の番号、サイトに残すかを持つ。目録はリポジトリの中にあり、変更はコミットとレビューを通る
3. **出す仕事**: 目録の添付をすべて取り、SHA-256 を照らしてから 1 つのサイトにまとめて Pages に上げる。1 つでも無いか合わないときは失敗にして出さない（今のサイトはそのまま残る）。同時に 2 つ走らない（`concurrency`）
4. **添付を消さない**: Release とその添付は消さない（規則に書く。GitHub の変えられないリリースの設定が使えるかを段階 0 で確かめる）。消えたときは、文書の部分は文書用のタグから、API リファレンスは同じ添付の `.doccarchive` などから組み直せる。両方消えたときは製品のタグから組み直す（古い Xcode が要り、組めないことがある）
5. **改訂**: 出した版の文書の直しは、新しい改訂の添付（`<版>-docs.<n>`）を足し、確かめてから目録を進める。前の改訂は消さない（8 章の Q3）

### 4.3 1.15.0 の組み方（移すときの例外）

- 文書: 段階 1 で 1.15.0 の中身を移した源のコミットに、文書用のタグ `docs/1.15.0-1` を付け、そこから組む
- API リファレンス: 1.15.0 を出したときにコミットした `docs/1.15.0/{android,ios,mac,windows}` を写す（組み直さない）。元はタグ `1.15.0` の木
- 組んだ記録に、両方の元（文書用のタグ、製品のタグ `1.15.0` の SHA）と道具の版を書く

### 4.4 GitHub Pages の大きさと残す版

- Pages: 公開するサイトは 1 GB まで、出す処理は 10 分まで、帯域は月 100 GB（目安）。上げる成果物に symlink を入れられない
- 今の 1 版は 94 MB（API リファレンス 49 MB、manual 45 MB のうち画像 42 MB）。このままだと 1 GB に約 11 版しか入らない。2026-02-23 からの 16 版の速さでは、約 8 か月で届く。版を外すことは「かもしれない」ではなく、すぐ要る
- 推す決まり（8 章の Q6）: サイトに置く版の合計に上限（例: 700 MB。3 割を残す）を決め、新しい版から順に上限に収まるだけ置く。外れた版は版の一覧に残し、Release の添付（一式）とタグの Markdown へ案内する。出す仕事が機械で決めるので、手で選ばない
- 1 版を小さくする: 画像を圧縮した形（WebP など）にし、3 言語で同じ画像を 1 つにする。段階 0 で、1 版の大きさと、まとめて上げる時間を測る

### 4.5 出典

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
- GitHub Release の添付: https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases （1 ファイル 2 GiB 未満、1 リリースに 1000 個まで、合計の大きさと帯域の上限は無い）

## 5. 段階（案）

| 段階 | 中身 | 終わりの条件 |
|---|---|---|
| 0 | 試作を GitHub Actions の上で通す: 1.15.0 の manual の一部を Starlight で組み、多言語の注、版の道（`base`）、7 つの API リファレンスを版の下に置くこと、Release への添付と目録からの取り出し、Pages に上げて深いリンクが開けること、1 版の大きさと上げる時間、変えられないリリースの設定を確かめる | 試作が Actions で通り、測った値と決めたことが記録にある。Q1 の道具をここで確定する |
| 1 | 源を 1 つにする: 1.15.0 の manual を棚卸しして（3.4）、ガイド（3 言語。3.5 の id と元のハッシュを付ける）と仕様の下書き（英語）に移す。write-manual・verify-manual・`verify_manual.sh`・C の例の照合器とその自己テストを、同じ段階で新しい源に合わせる | 棚卸しの表で理由の無い落としが 0。照合器が新しい源で通る。`manual/<版>/` を新しく作らない |
| 2 | 出す仕組み: 版を 1 回組んで Release に添付する仕事、目録から集めて Pages に上げる仕事（4.2 の約束）、版の一覧と `/latest/`、残す版の決まり（4.4）。1.15.0 を 4.3 のとおり組んで出す | Pages で 1.15.0 と latest が見られる。添付を 1 つ外した試しで、出す仕事が失敗し今のサイトが残る |
| 3 | API リファレンスを Actions で組む（Dokka、DocC は macOS のランナー、Doxygen）。7 つの出力がそろわないときは添付も出しもしない（今の `publish_docs.sh` は無い出力を飛ばして成功で終わる）。release のワークフロー（`manual/<版>/`・`docs/<版>/` の確認）と `publish_docs.sh` を同じ段階で直し、`docs/<版>/` のコミットをやめる | 次の版を出すとき、`docs/` と `manual/` に何も足さずにサイトに載る |
| 4 | 仕様のページを書く（機能ごと。エラーの表は生成） | 4 機能の仕様のページがあり、レビューを通っている |
| 5 | 入口と規則: ルートの README（英・日・韓）、`docs/README.md`、`manual/README.md`、`scripts/README.md`、`agent-rules`（`index.md`、`coding-rules/common.md` のマニュアルの記述、write-manual・verify-manual・release のワークフロー）、`.claude/skills` と `.codex/skills` の write-manual・verify-manual | 古い入口と古い手順を指す所が無い |

段階 1〜3 は、作るもの（源、出す仕組み、API リファレンス）と、それを使うワークフローを同じ段階で直す。途中で手順と中身が食い違う期間を作らない。

## 6. このトピックから外すもの

- **照合器が artifact を読まなくなる作業**: 宣言の正本をヘッダーへ移し、前の版のヘッダーと比べる（N3）。今の照合器は宣言だけでなく、振る舞いと操作の対応（`check_c_abi_contract_android.py` 312 行）や受け口の対応も見ているので、今の検査を 1 つずつ置き換え先（ヘッダーと書き出しの記号・受け口、目標ごとの前の版の ABI の基準、保守するテストかデータ）に対応させてから外す。大きいので、N3 と合わせた別のトピックにする（sdk-maintenance に足す）。L のフォルダーごと消す目標は、そのトピックの後
- **今の 16 版のフォルダーを外すこと**: J で決める

## 7. 影響を受けるもの

- ワークフロー: write-manual（版のフォルダーを写す手順）、verify-manual（docs との同期の確認）、release（`manual/<版>/`・`docs/<版>/` の確認、46〜49 行）。design-feature・implement-feature にはマニュアルの工程は無い。`agent-rules/coding-rules/common.md` 20 行のマニュアルの記述と `agent-rules/index.md` 25・26・35 行
- スクリプト: `scripts/common/publish_docs.sh`、`scripts/common/verify_manual.sh`（版を引数に取り、`dist/<版>/` と照らす）、`scripts/<os>/check_manual_c_examples_<os>.py`、`scripts/common/manual_c_examples_common.py`、`scripts/{android,ios,mac}/tests/test_check_manual_c_examples_*.py`、`scripts/android/check_android_dist.py`（manual のパスを持つ）、`scripts/README.md`
- 入口: `README.md`・`README.ja.md`・`README.ko.md`、`docs/README.md`、`manual/README.md`
- skills: `.claude/skills/write-manual`・`verify-manual`、`.codex/skills/write-manual`
- 隣のリポジトリ: `unity-native-plugin` は native-toolkit の manual・docs のパスを指していない（dist とタグだけ。2026-12-12 に確かめた）

## 8. 決めること（利用者に尋ねる）

| # | 決めること | 推奨 |
|---|---|---|
| Q1 | 道具 | Astro Starlight（4.1。D-2 の「ガイドだけ翻訳」に組み込みの未翻訳の注で合う。0.x の危うさは、出した版を組み直さない 4.2 の (c) で、次に組む版に限られる）。段階 0 の試作が Actions で通ったら確定する。次点は Docusaurus |
| Q2 | 新しい源の場所 | `website/`（凍結した `manual/<版>/` と分ける）。K の決定の「版の無い `manual/`」の言い換え |
| Q3 | 出した版の文書の直し | 仕様のページとガイドの誤り（約束を違えて書いたもの）だけ直す。新しい改訂の添付を足して目録を進め、前の改訂は消さない。API リファレンスはその版のまま |
| Q4 | 独自のドメイン | 使わない（DNS と証明書の手入れが増える。後から足せる） |
| Q5 | 組み上がりの保存場所 | GitHub Release の添付（4.2 の (c)）と、リポジトリの中の目録。添付は消さない規則にする |
| Q6 | サイトに残す版 | 合計の上限（例: 700 MB）に収まるだけ、新しい版から置く。外れた版は Release の添付とタグの Markdown へ案内する |

## 9. 危ないこと

- 初めての CI になる（文書を組むだけ。テストは流さない）。macOS のランナーの時間と、DocC を組む Xcode の版
- Starlight は 0.x で、小さな版でも壊れる変更がありうる。版ごとに lockfile を持ち、出した版は組み直さないので、影響は次に組む版だけ
- Pages の 1 GB（4.4）。残す版の決まりで機械で収める
- ページを分けるときの約束の取りこぼし（3.4 の棚卸しで防ぐ）
- 仕様のページと実装の食い違い。エラーの表のように機械で作れるものは生成し、手で書く部分はレビューを通す
- Release の添付が消えること（4.2 の 4）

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
