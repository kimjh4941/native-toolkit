# 段階 3（API リファレンスとリリースの手順）の設計 v2

- 日付: 2026-12-13
- 状態: 決定（2026-12-13、利用者。R-1〜R-6 はすべて推奨のとおり）
- 出所: [企画 v3](2026-12-12-manual-website-plan-v3.md) の段階 3、[段階 2 の設計 v2](2026-12-13-stage2-design-v2.md)、[2b の記録](../results/2026-12-13-stage2b-tools.md) の「段階 3 への申し送り」
- レビュー: [v1 のレビュー](../reviews/2026-12-13-stage3-design-review-v1.md)。v1 は [2026-12-13-stage3-design.md](2026-12-13-stage3-design.md)
- 終わりの条件（企画）: 次の版を出すとき、`docs/` と `manual/` に何も足さずにサイトに載る

## 1. 段階 3 で行うこと

1. 7 つの API リファレンスを 1 つの道具で作り、GitHub Actions で組む。1 つでも欠けるか中身が足りなければ止める
2. `.doccarchive` を、サイトの一式と同じ Release に添付する
3. `release.json` を次の版へ進める道具と手順
4. release のワークフローを、文書の公開まで通した形にする
5. `docs/<版>/` と、ソースの隣にコミットしている生成物をやめる

行わないこと: 入口の README をサイトへ向ける（段階 5。順は R-5）、過去の 16 版の `docs/`・`manual/` を外す（J）、`dist/` の置き場所（J）、Windows の doc コメントを足す（R-6）、公開そのもの（1.16.0 のリリース）。

## 2. 確かめた事実（2026-12-13）

| 事実 | 設計への効き方 |
|---|---|
| 取り出したばかりの木で、Dokka（Gradle のキャッシュが空で 1 分 49 秒）も DocC（iOS 13 秒、macOS 20 秒、署名なし）も組める | Actions で組める見込み。キャッシュは使わない |
| Android の組み立てには NDK 30.0.16248370 が要り、無ければ Gradle が自分で取ってくる（取る分を含めて 2 分 21 秒）。`macos-26` のランナーには無い | 取るのに任せる。時間は 3d で測る |
| Gradle は、`settings.gradle.kts` に書いたモジュールのフォルダーが 1 つでも無いと始まらない | API の仕事は `android/` を丸ごと取り出す |
| Doxygen 4 つは合わせて 2 秒。C の 3 つは警告 0。Windows は、ソースの道の付いた警告が 96 | R-6 |
| `dot` が無くても Doxygen は成功で終わり、警告でもなく `error:` の行を出すだけ | `error:` の行でも止める |
| Windows の今の Doxygen 1.18.0 の出力は、コミット済み（1.14.0）より図が 202 枚多い。すべて関数の呼び出しの図で、自分を指すだけ | Windows の `CALL_GRAPH`・`CALLER_GRAPH` を切る |
| コミット済みの生成物は、組み直すと図のバイトが違う（Android 8、iOS 10、Windows 334 ファイル）。作った機械と道具の版で変わる | 正しさを照らせないものをコミットに置かない（R-1） |
| `docs/1.15.0` の Dokka は版を **1.15.0** と出す。Android のライブラリの版は 2.0.0。`publish_docs.sh` が製品の版を渡していた。Doxygen の版は `Doxyfile` の手書き | 版は `release.json` の `lib.<os>` から渡す |
| DocC の組み立ては、公開の記号の一覧（symbol graph）を残す。macOS の Swift の公開の記号 683 個は、型もメンバーもすべて DocC のデータに同じ識別子で入っていた | Swift は正規表現を使わず、コンパイラーの一覧と 1 対 1 で照らす（4.2） |
| Kotlin の最上位の型 125、C の名 195〜283 は、ソースから数えて生成物と照らせる（欠け 0） | 数の表を手で保たない |
| DocC のファイルの名には `:` が入る（iOS で 750）。`actions/upload-artifact` は `:` のある道を拒む | tar に固めて渡す |
| DocC は版の道を渡して変換すると、組んだ機械の道が残らない。`.doccarchive` 2 つは固めて 1.8 MB | 添付は軽い |
| ランナー `macos-26`: 既定の Xcode 26.6、JDK 21、Android SDK 36。Doxygen と graphviz は無い | 1 つの仕事で 7 つとも作れる。Xcode は配布物を組む版と同じ |
| `main` のルールは削除と強制 push の禁止だけ。必須の検査は無い | 検査の結果を見るのは手順の側（6.2） |
| 原稿 `index.md`（3 言語）が、API の場所を `docs/<version>/android/` などと案内している | サイトの中の API を指すように直す |

## 3. 全体の流れ

```
feature → develop の PR ─┐  site-build: API を組む → ページを組む → まとめて検査（公開しない）
develop → main の PR  ───┘  ここで失敗したらマージしない
        ↓ マージ
製品のタグ 1.16.0 と Release                        （ここまでが製品のリリース）
        ↓
リハーサル → タグ docs/1.16.0-1 → site-build が組んで Release に添付 → 目録の PR → 承認 → 公開
```

**API の誤りは、製品のタグを打つ前に見つける。** API リファレンスの元は製品のソースなので、タグを打った後に組めないと分かっても、製品の版を上げないと直せない。一度出した API リファレンスも、後の改訂では直せない。だから PR の段で、公開の手前まで（7 つの API、まとめ、検査）を行う。

## 4. API リファレンスを作る道具

### 4.1 `website/scripts/build_api.py`

`build_api.py --version <製品の版> --out <フォルダー> [--only <path> …]`

- `website/api-roots.json` の行に `make`（種類ごとの作り方: モジュール、Doxyfile の場所、公開の元のフォルダー `sources`、変わると出力が変わる道 `inputs`）を足し、これを読む。7 つの木の表は今までどおりこの 1 つだけ。`build-info.json` に写すのは、公開に要る項目だけにする（作り方は写さない）
- 出力は `<out>/api/<path>/`、`<out>/docc/<モジュール>.doccarchive`、`<out>/api-info.json`（元のコミット、道具の版、木ごとの公開の名の数）。出力のフォルダーが空でなければ止まる
- 版は `release.json` の `lib.<os>` を、Dokka の `-PlibraryVersion` と Doxygen の `PROJECT_NUMBER` に渡す
- Doxygen は、各 OS の `Doxyfile` に上書きの行（出力先、版、LaTeX なし、Windows の呼び出しの図なし）を足して流す。上書きは `build_api.py` に置く。`website/` の中なので、製品のタグの後でも直せる
- DocC は `native-toolkit/<版>/api/<path>` を `--hosting-base-path` に渡して変換する
- 道具: Xcode と Doxygen の版を `website/api-tools.json` で決める（Doxygen は公式の Mac 版の取り先と SHA-256 も）。違う版なら止まる。Dokka・Gradle・Kotlin の版は Gradle の設定が持つので、写さない。graphviz と JDK は版を決めず、使ったものを `api-info.json` に書く（図の見た目が変わるだけ）
- 手元で見るだけのときの `--any-tools` は、記録に書き、`assemble_version.py` はその出力を受け取らない

**飛ばさない。** コマンドの失敗、道具が無い（`dot` を含む）、版が違う、出力が無い、Doxygen の `error:` の行、のどれも止まる。

### 4.2 中身がそろっているかの検査

生成の道具は、入力が半分でも成功で終わる。レビューで本物の出力に故障を入れ、v1 の検査（型の名だけ）が通してしまったものを、次で止める。

| 見ること | 見つけるもの |
|---|---|
| `sources` の、git にある全ファイルが作業ツリーにある | 取り出しの漏れ（入力と集める名が一緒に減るので、名の検査では見つからない） |
| DocC: symbol graph の公開の記号が、すべて DocC のデータに識別子で入っている | 型・メンバーの欠け、空のデータ |
| Dokka: ソースの公開の最上位の型にページがある。検索の索引の指すページがすべてある | 型・メンバーのページの欠け |
| Doxygen: ヘッダーの `ntk_*`・`NTK_*` と C++ の型が、**ヘッダーの全文のページ（`*_source.html`）を除いた** HTML にある。`sources` のフォルダーごとに数える（Windows は C++ と C の 2 つ） | 説明だけが消えたもの、入力のフォルダーの抜け |
| Dokka と Doxygen: 中のリンクと画像の行き先がある | ページと図の欠け |
| 集めた名が、`sources` のフォルダーごとに 1 つ以上ある | 集め方が壊れたこと |
| 組んだ機械の道（リポジトリの場所、ホーム）が無い。大文字小文字だけが違う名が無い | 漏れ、Mac や Windows で広げたときの重なり |
| C の 3 つは Doxygen の警告 0。Windows は既知の抜けの一覧と同じ（R-6） | doc コメントの抜け |

限り: Kotlin のメンバーは、ソースの側の一覧とは照らしていない（Dokka の索引とページの照らしだけ）。Dokka は元のファイルがそろっていれば、型のページだけを作ってメンバーを落とすことは無いと見ている。

### 4.3 消すもの

`scripts/common/publish_docs.sh`、`ios/generate_docc.sh`、`mac/generate_docc.sh`。同じことをする道が 2 つあると、使われない方が腐る（`publish_docs.sh` の版の渡し方がその例）。手元で見るときは `build_api.py --only ios/swift` か、Xcode の Build Documentation を使う。

## 5. `site-build.yml` の作り替え

| 仕事 | ランナー | 動くとき | 中身 |
|---|---|---|---|
| `plan` | ubuntu | 常に | 今の Plan を分けたもの。API を組むか、前の改訂から取るかを出す |
| `api` | macos-26 | PR、最初の公開、そのリハーサル | Doxygen と graphviz を入れ、`build_api.py` で 7 つとも作り、`<out>` を 1 つの tar にして渡す |
| `build` | ubuntu | 常に | 今の検査、組み上げ、API とまとめて `check_site.py --assembled` |
| `release` | ubuntu | 文書用のタグとリハーサル | 今のまま。添付が 2 つになる |

- **PR ではいつも API を組む。** 変わったときだけ組む案（v1）は、判定の表、差分の取り方、「組まずに通った」の見分けを保ち続けることになる。PR はリリースの前後にしか作らず、公開リポジトリのランナーは無料なので、待ち時間（見込み 8〜10 分）の方が安い。目録だけの PR は `site-deploy` が見るので、`site-build` の対象から外す（`!website/versions.json`）
- `on.pull_request.paths` は、`android/**`・`ios/**`・`mac/**`・`windows/**`・`website/**`・`scripts/**`・このワークフローと、大きい単位で書く。`api` の取り出しも同じ単位にする（細かい一覧は書き漏れる）
- **飛ばされた仕事で、黙って何も出ないことを防ぐ。** GitHub は、前の仕事が飛ばされると後の仕事も飛ばす。`build` は `!cancelled() && needs.plan.result == 'success'` で動かし、中で「組むはずなら `api` が success、前の改訂から取るなら skipped」を確かめて、違えば止める。`release` は `!cancelled() && needs.build.result == 'success' && github.event_name != 'pull_request'`。自己テストで、この条件と、タグ・リハーサル・PR の 3 通りを固定する
- 成果物の名に `run_attempt` を入れ、仕事の出力で渡す（失敗した仕事だけの流し直しで、前の回の名のまま受け取れる）
- **最初の公開で、API の元が製品のタグと同じことを見る**: 製品のタグから文書用のタグまでに、`make.inputs`（API の元）の変更が無いこと。README などの変更は止めない。2 つ目からの改訂の決まり（`REVISION_MAY_CHANGE`）は今のまま
- 権限: `plan`・`api`・`build` は `contents: read` だけ。`release` は受け取ったものを**データとしてだけ**扱い、動かさない。公開の前に、一式の全ファイルを記録と照らす（今は記録だけを見ている）
- 取ってくるもの: Doxygen は SHA-256 で照らす。Gradle の本体は、`gradle-wrapper.properties` に `distributionSha256Sum` を足して照らす。graphviz は Homebrew、JDK（JetBrains Runtime 21）は Gradle、NDK は Android の道具が、それぞれの仕組みで取る。キャッシュは使わない

### 5.1 添付

API を組んだ公開（ふつうは `docs/<版>-1`。`-1` が欠番なら `-2`）の Release に、`site-<版>-<番号>.tar.gz` と `docc-<版>-<番号>.tar.gz`（`.doccarchive` 2 つ）を付ける。Dokka と Doxygen の HTML は、一式に同じものが入っているので別に付けない（企画 4.2 の 1 からの違い）。

- 付けるかは、番号ではなく「API を新しく組んだか」で決める
- `build-info.json` に `docc` の SHA-256 と、API を組んだ記録（`api-info.json` の中身と、組んだタグ）を書く。後の改訂は、この記録を前の改訂から写す（最初まで 1 回でたどれる）
- 公開する道具は、付いたファイルの集まりが渡したものとちょうど同じことを見る
- 目録は変えない（サイトに出すのは一式だけ）

## 6. リリースの手順

### 6.1 `release.json` を進める

`website/scripts/set_release.py <版>`: `dist/<版>/` の配布物の名から 4 つの OS の版を読み、`release.json` を書く。OS が欠ける、同じ OS の版が 2 つある、Kotlin・Swift・C++ と C ABI で版が違う、今の `release` より小さい、のときは書かずに止まる。

- 進めるのは、`dist/<版>/` の 4 つの OS がそろったとき（リリースの手順の初め）。原稿の版は `{{release}}` の印なので、ほかに書き換える所は無い
- `verify_manual.sh` に 2 つ足す（どちらも止める）
  - `index.md` の「Version」の一番上の見出しが、`release.json` の `release` 以上（作っている間に先の版を書いてもよい。進めたのに版の案内が無ければ止まる）
  - git にある `docs/` と `manual/` の版のフォルダーが、目録の `before_website` の版だけ（終わりの条件を機械で保つ。作業ツリーではなく git の木を見る。Actions は `docs/` を取り出さないため）
- `write-manual` に、版の案内を書くステップを足す（今は指示が無い）

### 6.2 release のワークフロー

| 所 | 変える中身 |
|---|---|
| 冒頭 | Mac で行う理由を、DocC から配布物の照合（iOS・macOS）に直す |
| ステップ 3 の頭 | `release.json` が `<版>` でなければ、`set_release.py` を流し、差分を見せ、版の案内（3 言語）を確かめ、コミットしてから続ける。`dist/<版>/` が無ければ止める |
| チェックリスト | `docs` の行を消す |
| ステップ 5・6 | PR を作ったら、**その head のコミット**の `site-build` が終わるのを待ち、仕事 `api` と `build` が両方 success でなければマージしない。検査がまだ現れていないことや、飛ばされたことを合格と取り違えない。直して push したら待ち直す |
| ステップ 7 の前 | 最初の 1 回だけ、変えられないリリースを有効にする（`publish-site` の「最初の 1 回だけ」）。製品の Release 1.16.0 から効く |
| ステップ 8（新） | `publish-site` の「版を足す」を行う。止まっても製品のリリースはそのまま |

### 6.3 ほかに直すもの

- `publish-site`（「API が無くて止まる」の記述、添付が 2 つになること、リハーサルの仕事 `release` が動いたことを見る）、`write-manual`（`publish_docs.sh` の注、「段階 3 まで出さない」の注）、`agent-rules/index.md`（`docs/` の説明）
- `scripts/README.md`、`docs/README.md`・`manual/README.md`（1.15.0 までの凍結した記録と書く）、ルートの README（3 言語）の API の作り方と `publish_docs.sh` の節。README の入口の節は段階 5
- 原稿 `index.md`（3 言語）の API の場所: サイトの左の一覧から開くと書く
- `.gitignore`: 生成物が置かれていた 4 か所
- OS・公開のモジュールを足すときに直す所の一覧を `website/api-roots.json` の `comment` に書く（この表に行を足せば、左の一覧・まとめ・検査・公開後の確かめは付いてくる。C のヘッダーを足すだけなら何も要らない）

## 7. テスト

- `build_api.py`: 偽の道具で、4.1 の止まる条件と 4.2 の行ごとに、誤りと近い正しい形の組で試す。レビューで通ってしまった 6 つの故障は、すべて入れる。変異も入れる
- `set_release.py`、`verify_manual.py` の 2 つの検査、`site_release.py`（2 つの添付、`-1` の欠番の後の `-2`、後の改訂、流し直し、API の元の変更）、`test_workflows.py`（仕事の名の式が `api` を含む形に合うこと、条件、権限）
- 手元の通し: 本物の 7 つを作り、まとめ、検査する。`docs/1.15.0` と公開の名を比べ、減ったものが無いことを見る
- 本物の Actions: 下の 3d

## 8. 段取り

| 段 | 中身 | 外への操作 | 見込み |
|---|---|---|---|
| 3a | この設計、レビュー、決めること | なし | 済み |
| 3b | 道具（4 章、6.1、`site_release.py`・`assemble_version.py`）とテスト | なし | 3〜4 時間 |
| 3c | ワークフロー（5 章）、手順（6 章）、消すもの、通し、レビュー、コミット | なし（作業ブランチへの push だけ） | 3 時間 |
| 3d | 本物の Actions で試す: `feature/NTKIT-20` → `develop` の**下書きの PR** を作り、`site-build` を通す。マージしない | **PR を作る**（そのときに許可を取る） | 1 時間 |

3d で確かめられること: ワークフローの書式、ランナーの道具、7 つの API、まとめ、検査、時間。確かめられないこと: タグからの公開、Release への添付、Pages（リリースのリハーサルと本番）。

## 9. 決まったこと（2026-12-13、利用者。すべて推奨のとおり）

| # | 決めたこと | 決まったこと | 理由と、ほかの案 |
|---|---|---|---|
| R-1 | ソースの隣の生成物（`android/android_library_capi/docs`、`ios/IosLibraryCApi/docs`、`mac/MacLibraryCApi/docs`、`windows/WindowsLibrary/docs`。1,212 ファイル、13 MB）をコミットから外す | **外す** | 公開はサイトが担う。残す案: ヘッダーを直すたびに手で作り直すことになる。android-c-abi と ios-c-abi の M-3（リポジトリに入れる）を変えることになる。履歴とタグには残る |
| R-2 | 作る道具を 1 つにし、`publish_docs.sh` と `generate_docc.sh` 2 つを消す | **消す** | 4.3。ほかの案: 新しい道具を呼ぶだけの薄いスクリプトを残す。使う人が自分たちだけなので、残す理由が無い |
| R-3 | PR の `site-build` が失敗したら、リリースの手順でマージしない | **マージしない** | 3 章。「続行しますか」で越えられる形にすると、製品のタグの後で直せなくなる |
| R-4 | リリースの前に、下書きの PR で本物の Actions を試す | **試す** | リリースの日に初めて動かすのを避ける。費用は無い。PR は公開の場所に見える |
| R-5 | 段階 5（README をサイトへ向ける）を、1.16.0 のリリースの前に行う | **前に行う** | 1.16.0 から `docs/latest/` が更新されないので、今の README のままだと、製品のタグ 1.16.0 が 1.15.0 の文書を案内し続ける。サイトの公開までリンクが開かない間は、リポジトリの中の原稿（`website/src/content/docs/`）へのリンクも並べて補う。後に行う案（段階 2 の設計のまま）: タグ 1.16.0 の README は直せない |
| R-6 | Windows の doc コメントの抜け（警告 96） | **今の抜けを一覧にし、新しい抜けは止める** | ヘッダーを直すと Windows の配布物の作り直しが要る。一覧は記号の名と種類で持ち、直した分は一覧から消さないと止まる（減る一方になる）。数だけを見る案（v1）: 1 つ直して 1 つ増やすと通ってしまう |

## 10. 危ないこと

| 起こりうること | 手当て |
|---|---|
| ランナーから Xcode 26.6 が外れる | 版の違いで止まり、理由が出る。`website/api-tools.json` を直す。`website/` なので、製品のタグの後でも直せる |
| Gradle・Maven・JDK・NDK・Homebrew の取り先が落ちている | 流し直す。製品のリリースは止まらない |
| 製品のタグの後に、`Doxyfile` や Gradle の設定が原因で組めないと分かる | PR で先に組むので起こりにくい。起きたら `build_api.py` の上書きで直す。だめなら製品の版を上げる |
| 1 つの仕事に 7 つを入れたので、1 つの失敗で全部が止まる | 1 つでも欠けたら出さない決まりなので、分けても結果は同じ |
| 下書きの PR がマージされる | 下書きはそのままではマージできない。試したら閉じる（リリースのときに作り直す） |

## 11. v1 からの違い

| 所 | v1 | v2 | 出所 |
|---|---|---|---|
| API の仕事 | Linux と macOS の 2 つに分けて集める | macOS の 1 つ | Codex C10。記録の合成が要らず（Codex B5）、手元の Mac と同じ環境になる |
| PR で組む条件 | API の元が変わったとき | いつも | Codex B2・B3、サブエージェント B-3・C8 |
| 中身の検査 | 最上位の名だけ | 4.2 の表 | Codex A1、サブエージェント B-4 |
| 飛ばされた仕事 | 書いていない | 条件を書き、テストで固定 | サブエージェント B-1 |
| 成果物の渡し方 | そのまま | tar | サブエージェント B-2 |
| 製品のタグからの変更 | 許しの一覧 | API の元に変更が無いこと | サブエージェント B-5 |
| Windows の図 | 「1 枚も無い」 | **誤り。88 枚ある**。増えた 202 枚は意味の無い呼び出しの図 | サブエージェント B-6 |
| 版の見出し | `release` と同じ | `release` 以上 | サブエージェント B-7 |
| `.doccarchive` を付ける条件 | 番号 1 | API を組んだとき | Codex B4、サブエージェント C2 |
| Windows の警告 | 数の上限 | 既知の一覧 | Codex B6 |
| README の先行 | リンクが開かない間を許す | 原稿へのリンクを並べる | Codex C9 |
