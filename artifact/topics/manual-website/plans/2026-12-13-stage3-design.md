# 段階 3（API リファレンスとリリースの手順）の設計

- 日付: 2026-12-13
- 状態: v1。[v2](2026-12-13-stage3-design-v2.md) に置き換えた
- 出所: [企画 v3](2026-12-12-manual-website-plan-v3.md) の段階 3、[段階 2 の設計 v2](2026-12-13-stage2-design-v2.md)、[2b の記録](../results/2026-12-13-stage2b-tools.md) の「段階 3 への申し送り」
- 終わりの条件（企画）: 次の版を出すとき、`docs/` と `manual/` に何も足さずにサイトに載る

## 1. 段階 3 で行うこと

1. 7 つの API リファレンスを 1 つの道具で作り、GitHub Actions で組む。1 つでも欠けるか中身が足りなければ止める
2. `.doccarchive` を、サイトの一式と同じ Release に添付する
3. `release.json` を次の版へ進める道具と手順
4. release のワークフローを、文書の公開まで通した形にする
5. `docs/<版>/` と、ソースの隣にコミットしている生成物をやめる

行わないこと: 入口の README をサイトへ向ける（段階 5。順は R-5）、過去の 16 版の `docs/`・`manual/` を外す（J）、`dist/` の置き場所（J）、Windows の doc コメントを足す（R-6）、公開そのもの（1.16.0 のリリース）。

## 2. 確かめた事実（2026-12-13）

| 事実 | 確かめ方 | 設計への効き方 |
|---|---|---|
| 取り出したばかりの木で、Dokka も DocC も組める。Dokka は Gradle のキャッシュが空で 1 分 49 秒、DocC は iOS 13 秒・macOS 20 秒（署名なし `CODE_SIGNING_ALLOWED=NO`） | 手元の sparse の clone | Actions で組める見込み。キャッシュは使わない |
| Doxygen 4 つは合わせて 2 秒。C の 3 つは警告 0、Windows は 97（91 が「書いていない」、設定の警告 5 は別） | 手元 1.18.0 | C の 3 つは警告 1 つで止める。Windows は R-6 |
| **コミット済みの Windows の API には図が 1 枚も無い**。今組むと 202 枚の図が出る。作った機械に `dot` が無く、黙って飛ばされていた | `docs/1.15.0/windows` と比べた | 道具が無いときに飛ばさず止める。図の道具も確かめる |
| コミット済みの Android・iOS の C の生成物は、組み直すと図のバイトが違う（8 と 10 ファイル）。Windows は 334 ファイルが違う | 同上 | 生成物をソースの隣に置くと、作った機械で変わり、正しさも照らせない（R-1） |
| `docs/1.15.0` の Dokka は版を **1.15.0** と出す。Android のライブラリの版は 2.0.0。`publish_docs.sh` が製品の版をライブラリの版として渡していた。Doxygen は 2.0.0 で、手で書いた値 | `library-version`、`PROJECT_NUMBER` | 版は `release.json` の `lib.<os>` から渡す |
| 公開の型と C の名は、ソースから数えて生成物と照らせる。Swift は iOS 113・macOS 102、Kotlin 125、C++ 47、C は 195〜283 の名。欠け 0 | 試しの照らし（正規表現） | 欠けの検査をソースから導く（4.2）。数の表を手で保たない |
| DocC は、版の道を渡して変換すると、組んだ機械の道が出力に残らない。大文字小文字だけが違う名も無い。`.doccarchive` 2 つは固めて 1.8 MB | 手元 | 添付は軽い |
| ランナー: `macos-26` の既定の Xcode は 26.6（26.3 も入っている）。`ubuntu-24.04` に JDK 21、Android SDK 36、NDK 30.0.16248370 がある。Doxygen と graphviz は無い | `actions/runner-images` の一覧（2026-11-29・30 の版） | Xcode 26.6（配布物を組む版と同じ）。Doxygen は公式の 1.18.0 を SHA-256 で固定して取る |
| `main` のルールは削除と強制 push の禁止だけ。必須の検査は無い | `gh api …/rulesets` | 検査の結果を見るのは手順の側（6 章） |
| `website/src/content/docs/index.md`（3 言語）が、API の場所を `docs/<version>/android/` などと案内している | grep | サイトの中の API を指すように直す |

## 3. 全体の流れ

```
feature → develop の PR ─┐  site-build: API を組む → ページを組む → まとめて検査（公開しない）
develop → main の PR  ───┘  ここで失敗したらマージしない
        ↓ マージ
製品のタグ 1.16.0 と Release                        （ここまでが製品のリリース）
        ↓
リハーサル → タグ docs/1.16.0-1 → site-build が組んで Release に添付 → 目録の PR → 承認 → 公開
```

**API の誤りは、製品のタグを打つ前に見つける。** API リファレンスの元は製品のソースなので、タグを打った後に doc コメントの誤りで組めないと分かっても、製品の版を上げないと直せない。だから PR の段で、公開の手前まで（7 つの API、まとめ、検査）を行う。

## 4. API リファレンスを作る道具

### 4.1 `website/scripts/build_api.py`

`build_api.py --version <製品の版> --out <フォルダー> [--only <path> …] [--archives <フォルダー>]`

- `website/api-roots.json` の行に `make`（作り方: 種類ごとの、モジュールやフォルダーの場所と、公開の面の元）を足し、これを読む。7 つの木の表は今までどおりこの 1 つだけ
- 出力は `<out>/<path>/`。出力のフォルダーが空でなければ止まる（前の残りを混ぜない）
- `release.json` の `lib.<os>` を、Dokka の `-PlibraryVersion` と Doxygen の `PROJECT_NUMBER` に渡す。Doxyfile の手書きの値は使わない
- Doxygen は、今の `Doxyfile` に上書きの行を足して流す（出力先、版、`GENERATE_LATEX=NO`）。`Doxyfile` は各 OS のソースの隣のまま
- DocC は `native-toolkit/<版>/api/<path>` を `--hosting-base-path` に渡す。`--archives` があれば `.doccarchive` を写す
- 道具の版は `website/api-tools.json`（Xcode・Doxygen とその取り先と SHA-256）で固定する。違う版なら止まる。手元で見るだけのときの `--any-tools` は、記録に書き、まとめる道具（`assemble_version.py`）はそれを受け取らない
- 終わりに `<out>/api-info.json`（元のコミット、道具の版、木ごとのファイルと公開の名の数）を書く。`assemble_version.py` が `build-info.json` に入れる

**飛ばさない。** コマンドの失敗、道具が無い（`dot` を含む）、版が違う、出力が無い、のどれも止まる。

### 4.2 中身がそろっているかの検査

生成の道具は、入力が半分でも成功で終わる。ソースから公開の名を集め、生成物にあるかを見る。

| 種類 | ソースから集める名 | 生成物で見る所 |
|---|---|---|
| Dokka | `internal`・`private` の付かない最上位の class・interface・object | 型のページ |
| DocC | `public`・`open` の最上位の型 | `data/documentation/<モジュール>/<名>.json` |
| Doxygen（C） | ヘッダーの `ntk_*` と `NTK_*` | HTML の中の名 |
| Doxygen（C++） | ヘッダーの class・struct・enum | HTML の中の名 |

- 集めた名が 0 なら止まる（集め方が壊れたことを、欠け 0 と取り違えない）
- 出力に、組んだ機械の道（リポジトリの場所、ホーム）があれば止まる
- 大文字小文字だけが違う名があれば止まる（Mac や Windows で広げると重なる）
- Doxygen の警告は、C の 3 つは 1 つでも止まる。Windows は `make` に書いた数を超えたら止まる（R-6）

### 4.3 消すもの

`scripts/common/publish_docs.sh`、`ios/generate_docc.sh`、`mac/generate_docc.sh`。同じことをする道が 2 つあると、使われない方が腐る（`publish_docs.sh` の版の渡し方と、図の抜けがその例）。手元で見るときは `build_api.py --only ios/swift` か Xcode の Build Documentation を使う。

## 5. `site-build.yml` の作り替え

| 仕事 | ランナー | 中身 |
|---|---|---|
| `plan` | ubuntu | 今の Plan。API を組むか（`api=build`）、前の改訂から取るか（`earlier`）、要らないか（`none`）を決める |
| `api-linux` | ubuntu | `api=build` のとき。Doxygen と graphviz を入れ、Android の 2 つと、iOS・macOS・Windows の Doxygen を作る |
| `api-docc` | macos-26 | `api=build` のとき。DocC の 2 つと `.doccarchive` |
| `build` | ubuntu | 今の検査に続けて、成果物を `$RUNNER_TEMP/api/` に集め、まとめる。`api=build` なのに API の仕事が成功していなければ止める |
| `release` | ubuntu | 今のまま。添付が 2 つになる |

- **PR では、API の元か道具が変わったときだけ API を組む**。元の一覧は `api-roots.json` の `make.inputs`（道の頭）。PR の差分（`HEAD^1` との差）と照らして `plan` が決める。組んだときは、まとめと `check_site.py --assembled` まで行い、添付はしない。組まないときは今と同じ（ページの検査だけ）
- `on.pull_request.paths` と sparse の一覧に、`make.inputs` を足す。書き漏れは自己テスト（`test_workflows.py`）が、表とワークフローを照らして止める
- 製品のタグと文書用のタグの間: 最初の改訂でも、製品のタグから文書用のタグまでに変わったのが `REVISION_MAY_CHANGE`（`website/`・`scripts/` など）だけであることを `plan` が確かめる。これで API の元が製品のタグと同じになる。今は 2 つ目の改訂からだけ見ている
- API の仕事の権限は `contents: read` だけ。キャッシュは使わない（出す物に、ほかの仕事の残りを混ぜない）
- 取ってくる Doxygen は SHA-256 で照らす。Gradle の本体も、`gradle-wrapper.properties` に `distributionSha256Sum` を足して照らす

### 5.1 添付

`docs/<版>-1` の Release に、`site-<版>-1.tar.gz` と `docc-<版>-1.tar.gz`（`.doccarchive` 2 つ）を付ける。Dokka と Doxygen の HTML は、サイトの一式に同じものが入っているので別に付けない（企画 4.2 の 1 からの違い）。

- `build-info.json` に `docc` の SHA-256 を書く。公開する道具は、付けたファイルの集まりが「渡したものとちょうど同じ」ことを見る
- 2 つ目からの改訂には付けない。API は最初の改訂のものなので、`build-info.json` の `api_source` をたどれば着く
- 目録は変えない（サイトに出すのは一式だけ）

## 6. リリースの手順

### 6.1 `release.json` を進める

`website/scripts/set_release.py <版>`: `dist/<版>/` の配布物の名から 4 つの OS の版を読み、`release.json` を書く。次のときは書かずに止まる: OS が欠ける、同じ OS の版が 2 つある、Kotlin・Swift・C++ と C ABI で版が違う、今の `release` より小さい。

- 進めるのは、`dist/<版>/` の 4 つの OS がそろったとき（リリースの手順の初め）。機能を作っている間は前の版のままでよい。原稿の版は `{{release}}` の印なので、書き換える所は無い
- `verify_manual.sh` に 2 つ足す（どちらも止める）
  - `index.md` の「Version」の最初の見出しが `release.json` の `release` と同じ（版の案内の書き忘れを見つける。今は 1.15.0 で合っている）
  - `docs/` と `manual/` の版のフォルダーが、目録の `before_website` の版だけ（新しく足したら止まる。終わりの条件を機械で保つ）

### 6.2 release のワークフロー

| 所 | 変える中身 |
|---|---|
| 冒頭 | Mac で行う理由を、DocC から配布物の照合（iOS・macOS）に直す。`publish_docs.sh` の話を消す |
| ステップ 3 の頭 | `release.json` が `<版>` でなければ、`set_release.py` を流し、差分を見せ、`index.md` の版の案内（3 言語）を確かめ、コミットしてから続ける。`dist/<版>/` が無ければ止める |
| チェックリスト | `docs` の行を消す |
| ステップ 5・6 | PR を作ったら、検査（`site-build`）が終わるのを待ち、失敗なら**マージしない**。API を組んだことも見る（組まずに通ったものを合格と取り違えない） |
| ステップ 7 の前 | 最初の 1 回だけ、変えられないリリースを有効にする（`publish-site` の「最初の 1 回だけ」）。製品の Release 1.16.0 から効く |
| ステップ 8（新） | `publish-site` の「版を足す」を行う。止まっても製品のリリースはそのまま |

### 6.3 ほかに直すもの

- `publish-site` のワークフロー: 「API が無くて止まる」の記述、添付が 2 つになること
- `write-manual` のワークフロー（`publish_docs.sh` の注）、`scripts/README.md`、`docs/README.md`・`manual/README.md`（1.15.0 までの凍結した記録と書く）、ルートの README（3 言語）の API の作り方と `publish_docs.sh` の節。README の入口の節は段階 5
- 原稿 `index.md`（3 言語）の API の場所: サイトの左の一覧から開くと書く
- `.gitignore`: `android_library_capi/docs/` など、生成物が置かれていた所

## 7. テスト

- `build_api.py`: 偽の `xcodebuild`・`docc`・`gradlew`・`doxygen`・`dot` で、失敗・道具の欠け・版の違い・空の出力・名の欠け・名が 0・機械の道・大文字小文字の重なり・警告の数を、誤りと近い正しい形の組で試す。変異も入れる
- `set_release.py`、`verify_manual.py` の 2 つの検査、`site_release.py`（2 つの添付、製品のタグからの変更）、`test_workflows.py`（表とワークフローの照らし）
- 手元の通し: 本物の 7 つを作り、まとめ、検査する。1.15.0 の `docs/` と名の集まりを比べ、減ったものが無いことを見る
- 本物の Actions: 下の 3d

## 8. 段取り

| 段 | 中身 | 外への操作 | 見込み |
|---|---|---|---|
| 3a | この設計、レビュー、決めること | なし | 2 時間 |
| 3b | 道具（4 章、6.1、`site_release.py`）とテスト | なし | 3〜4 時間 |
| 3c | ワークフロー（5 章）、手順（6 章）、消すもの、通し、レビュー | なし（作業ブランチへの push だけ） | 3 時間 |
| 3d | 本物の Actions で試す: `feature/NTKIT-20` → `develop` の**下書きの PR** を作り、`site-build` を通す。マージしない | **PR を作る**（許可を取る） | 1 時間 |

3d で確かめられること: ワークフローの書式、ランナーの道具、7 つの API、まとめ、検査、時間。確かめられないこと: タグからの公開、Release への添付、Pages（リリースのリハーサルと本番）。

## 9. 決めること

| # | 決めること | 推奨 | 理由と、ほかの案 |
|---|---|---|---|
| R-1 | ソースの隣の生成物（`android/android_library_capi/docs`、`ios/IosLibraryCApi/docs`、`mac/MacLibraryCApi/docs`、`windows/WindowsLibrary/docs`。1,212 ファイル、13 MB）をコミットから外す | **外す** | 公開はサイトが担う。作った機械で中身が変わり、もう古いものがある。残す案: ヘッダーを直すたびに手で作り直すことになる。android-c-abi と ios-c-abi の M-3（リポジトリに入れる）を変える。履歴とタグには残る |
| R-2 | 作る道具を 1 つにし、`publish_docs.sh` と `generate_docc.sh` 2 つを消す | **消す** | 4.3。残す案: 手元で見る道として残すと、サイトと違うものを見ることになる |
| R-3 | PR の `site-build` が失敗したら、リリースの手順でマージしない | **マージしない** | 3 章。「続行しますか」で越えられる形にすると、製品のタグの後で直せなくなる |
| R-4 | リリースの前に、下書きの PR で本物の Actions を試す | **試す** | リリースの日に初めて動かすのを避ける。公開リポジトリなので費用は無い。PR は公開の場所に見える |
| R-5 | 段階 5（README をサイトへ向ける）を、1.16.0 のリリースの前に行う | **前に行う** | 1.16.0 から `docs/latest/` が更新されないので、今の README のままだと 1.16.0 の製品のタグが 1.15.0 の文書を案内し続ける。欠点: マージからサイトの公開までの数時間、リンクが開かない。後に行う案（段階 2 の設計のまま）: タグ 1.16.0 の README は直せない |
| R-6 | Windows の doc コメントの抜け（警告 97） | **今の数で止め、増やさない** | ヘッダーを直すと Windows の配布物の作り直しが要る。次に Windows のヘッダーを直すときに減らし、数も下げる |

## 10. 危ないこと

| 起こりうること | 手当て |
|---|---|
| ランナーから Xcode 26.6 が外れる | 版の違いで止まり、理由が出る。`website/api-tools.json` を直す。`website/` なので、製品のタグの後でも直せる |
| Gradle・Maven の取り先が落ちている | 流し直す。製品のリリースは止まらない |
| 公開の名を集める正規表現が、新しい書き方を読めない | 集め漏れは検査が甘くなるだけで、誤って止めない。0 件なら止まる |
| `site-build` の時間 | PR とタグで 5〜10 分の見込み。3d で測る |
| 下書きの PR がマージされる | 下書きはそのままではマージできない。試したら閉じる（リリースのときに作り直す） |
