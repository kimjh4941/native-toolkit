# artifact

設計・検討文書の置き場。機能の文書は OS ごとに、それ以外はトピックごとに分ける。

| ディレクトリ | 対象 | 作り方 |
|---|---|---|
| `<os>/<feature>/` | OS 機能の追加（clipboard / notification / share など） | `agent-rules/workflows/` のワークフローで作成する |
| `topics/<topic>/` | 機能単位でない課題（移行・検証負債・構成変更など） | 手動で作成する。ワークフローは使わない |

## <os>/

`<os>` は `android` / `ios` / `macos` / `windows`（小文字）。`<os>/<feature>/{plans,designs,results,reviews}/` に、各ワークフローが保存先として指定する文書を置く。

- 文書は「機能 × OS × 版」で増え、作業は OS ごとに進むので、OS を最上位にする。コードの並び（`<Platform>/<Feature>`）とも揃う
- ファイル名は OS 名を含めたままにする（例: `2026-08-29-macos-clipboard-design-v7.md`）。ファイル名だけで引用されても、どの OS の文書か分かるようにするため
- OS を選ぶ前に候補を探すワークフローの手順は、`artifact/*/<feature>/<種類>/`（全 OS）を探す
- `unity-native-plugin` も同じ構成にしている

2026-09-29 に `features/<feature>/<種類>/` から今の形に移した。移動に伴うパスの書き換えは、版の付いた文書でも参照の機械的な更新として行い、中身は変えていない。記録として当時のパスを残した行が 3 つある（`git status` の出力をそのまま写した 2 行と、段階 2 の結果の記述 1 行）。

## topics/

- 各トピックは `topics/<topic>/README.md` を必ず持つ。課題の内容・状態・対応方針はここに書く
- `plans/` `designs/` `results/` `reviews/` は必要になったものだけ作る
- ディレクトリ名は kebab-case

### README に書くもの

README は agent も人も最初に一度で読む入口なので、小さく保つ（2026-12-12 に決めた。`topics/topic-document-size/README.md`）。

- 書くもの: 状態（1〜2 文）、要約、次にすること（残り）、文書の表（ほかのファイルへのリンク）、関連
- 書かないもの: 決定（D-x）、段階の表、検証、DoD、項目の一覧、作業の経過と記録。これらは `plans/`・`results/` のファイルに置き、README の文書の表から指す
- 経過は README の状態の行や表の行に書き足さず、`results/` の記録に足す
- 大きさは 20 KB 以下にする。リリースのチェックで機械で見る（`release/workflow.md`）。超えたら、上の書かないものを `plans/`・`results/` へ移す。移すときは章の番号と中身を変えず、README に「章の行き先」の表を置く

### トピック一覧

1 行 1 トピック。詳細は各 README に書き、ここには要約だけを置く。要約は 1〜2 文にし、段階の経過は書き足さない（経過は各 README か `results/` に書く。2026-12-06 に、1 行が 3,000 文字を超えていた要約を縮めた）。

| トピック | 分類 | 状態 | 最終更新 | 概要 |
|---|---|---|---|---|
| [manual-website](topics/manual-website/README.md) | ドキュメント | 進行中 | 2026-12-12 | 版ごとに丸写ししているマニュアルと生成物の `docs/` を、1 つの源から GitHub Actions で組む Web のサイト（GitHub Pages）に替え、仕様を API リファレンス・仕様のページ・ガイドの 3 つの層に分ける（sdk-maintenance の K） |
| [sdk-maintenance](topics/sdk-maintenance/README.md) | 整備 | 進行中 | 2026-12-06 | 機能を足す前に、規則・記録・テストの口・配布の形を整える。下の未完のトピックと C ABI の終わりの記録の残りを棚卸しし、順番を決めた |
| [2026-yearly-update](topics/2026-yearly-update/README.md) | 整備 | 進行中 | 2026-12-29 | 毎年の更新の 1 回目。iOS 27・macOS 27・Xcode 27・Android 17 で確かめる。iOS の分だけを 1.16.0 の前に始めた（sdk-maintenance の N47） |
| [release-1-17](topics/release-1-17/README.md) | 整備 | 未着手 | 2027-01-02 | 1.17.0 は機能を足さない保守のリリースにし、機能は 1.18.0 から足す。1.16.0 の後に行うことの順番と、2027 年 4 月の期限 |
| [migration](topics/migration/README.md) | 移行 | 一部対応 | 2026-12-06 | ツールチェーン・言語モードの移行。Android・iOS・macOS は各 C ABI の課題で済んだ。残りは Windows の Toolset・SDK の移行先 |
| [bridge-testing](topics/bridge-testing/README.md) | テスト債務 | 完了 | 2026-12-06 | Unity のブリッジ層を通るテストが無かった。ブリッジは 2.0.0 で全 OS から消え、C ABI のテストに置き換わった |
| [feature-scoped-testing](topics/feature-scoped-testing/README.md) | テスト基盤 | 完了 | 2026-12-14 | 変えた機能のテストだけを全 OS でまとめて流す口（`scripts/common/test_feature.py` と各 OS の `--feature`） |
| [feature-split-distribution](topics/feature-split-distribution/README.md) | アーキテクチャ | 完了 | 2026-12-29 | 必要な機能だけを入れられる配布物にするか。測ると減るのは多くて 1 MB ほどなので、分けないと決めた。見直す条件も README にある |
| [manual-integrity](topics/manual-integrity/README.md) | ドキュメント | 完了 | 2026-12-06 | マニュアルの画像・アンカーの切れ。1.15.0 で `verify_manual.sh` の 8 項目がすべて 0 になった |
| [android-c-abi](topics/android-c-abi/README.md) | アーキテクチャ | 完了 | 2026-10-18 | Android の汎用 C ABI（`android_library_capi`）を作り、`unity_android_plugin` を消した。1.13.0（Android 2.0.0）でリリース。小さな残りは README 5 章 |
| [ios-c-abi](topics/ios-c-abi/README.md) | アーキテクチャ | 完了 | 2026-11-22 | iOS の汎用 C ABI（`IosLibraryCApi`）を作り、`UnityIosPlugin` を消した。1.14.0（iOS 2.0.0）でリリース。残りは [終わりの記録](topics/ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) の 3 章 |
| [macos-c-abi](topics/macos-c-abi/README.md) | アーキテクチャ | 完了 | 2026-12-06 | macOS の汎用 C ABI（`MacLibraryCApi`）を作り、`UnityMacPlugin` を消した。1.15.0（macOS 2.0.0）でリリース。残りは [終わりの記録](topics/macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) の 3 章 |
| [memory-sanitizers](topics/memory-sanitizers/README.md) | テスト債務 | 完了 | 2026-12-15 | メモリのサニタイザーでテストを流す。全 OS で済んだ。Windows は `test_windows.ps1 -Asan` |
| [repository-size](topics/repository-size/README.md) | リポジトリ運用 | 一部対応 | 2026-12-29 | `dist/` はコミットし続け、GitHub の Release にも添付すると決めた。残りは、1.16.0 のサイトを公開した後に作業ツリーの古い版を消すこと |
| [package-registries](topics/package-registries/README.md) | 配布 | 未着手 | 2026-12-29 | Maven Central・SwiftPM・NuGet に出す。1.16.0 では出さず、間に合えば 1.17.0 から出す |
| [topic-document-size](topics/topic-document-size/README.md) | ドキュメント | 完了 | 2026-12-12 | 大きいトピックの README が一度に読めなかった。ios-c-abi・android-c-abi・windows-architecture・migration・sdk-maintenance の README を状態とリンクだけにし、章は番号を保ったまま `plans/`・`results/` へ移した（2026-12-12）。大きさはリリースのチェックで見る |
| [windows-architecture](topics/windows-architecture/README.md) | アーキテクチャ | 進行中 | 2026-12-08 | Windows の C++ API と C ABI への分離。1.12.0 でリリース。公開の入口は今の C++ API の形のままにすると決めた（2026-12-08）。残りは通知の活性化の自動テスト、CI、Doxygen の分割（README 5.3） |
| [agent-interface](topics/agent-interface/README.md) | アーキテクチャ | 企画中 | 2026-12-10 | AI の agent が利用者になる前提で、agent 向けの入口（CLI・MCP・`llms.txt` などの文書）をどう持つか。OS の公式の道具の導入の案と、組み込み用のスキルを配る案もある。決定はまだ無い |

状態の語彙: 未着手 / 企画中 / 設計済 / 進行中 / 一部対応 / 完了

### ここに書かないもの

| 書かないもの | 書く場所 |
|---|---|
| 機能開発のタスク | `<os>/<feature>/` の設計書とチケット |
| 作業ごとの進捗 | 各トピックの README、または `results/` |
| 件数・診断数などの実測値 | 各トピックの README（生成ファイルがあればそちら） |

## 文書の残し方と畳み方

artifact は経緯の記録の置き場で、すべての記録は git の履歴に残す。作業ツリーには、進行中の作業と、完了したものの最終版だけを置く（2026-12-12 に決めた。`topics/sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md` の L）。

### 作業中

- 改訂は今のとおり新しい版のファイル（`-v2`、`-v3` …）にし、上書きしない。レビューも回ごとに別のファイルにする。上書きにすると、コミットとコミットの間の改訂が残らないため
- 作業メモ・生のログは、判断の根拠になった行を results に引用する。それ以外の生のログはコミットしない
- コードはコミットのハッシュとパスで指し、写さない。写してよいのは、ほかに残らないもの（spike のコード）だけ

### 完了したら畳む

課題や機能の終わりの記録を書くとき（利用者の確認の後）に畳む。K の仕様のページを待たずに畳んでよい（各文書の最終版が残るため。2026-12-12 に利用者と確かめた）。

**残すもの**（上から順に優先する）

1. artifact の外のコード・テストのコメントから名指しされているファイル（`git grep -n 'artifact/' -- ':!artifact'` で分かる。ファイル名だけで指すこともあるので、手順の 3 でも探す）。照合器がデータとして読むものは無い（2026-12-28 から。`scripts/common/tests/test_no_artifact.py` が見張る）。ほかの規則で消すものに当たっても残す
2. README と終わりの記録
3. 各文書の最終版。同じ名前で `-vN` だけが違うものを 1 つの文書とみなし、一番大きい版を残す（`-vN` の無いものは v1）
4. 各文書のレビューの最後の回（レビューを止めた判断が書かれているため）
5. spike のコードのうち、終わりの記録か最終版から参照されているもの

**消すもの**: 上に当たらない古い版、途中の回のレビュー、作業メモ・生のログ、公開面の写し（swiftinterface とその diff）。消しても git の履歴に残る。消してもフォルダーは残す（課題のフォルダーごと消すのは、規則とソースのコメントが artifact を指さなくなってから。`topics/sdk-maintenance/plans/2026-12-06-sdk-maintenance-items.md` の L）

**手順**

1. 消す前に、消す対象がすべてコミット済みであることを確かめる: `git status --porcelain -- <対象のフォルダー>` が空であること。空でなければ、先に commit-msg のワークフローでコミットする（まだコミットしていない改訂は、畳むと履歴にも残らない）
2. そのコミット（保存のコミット）が消えないようにする: タグ `records/<対象>`（課題は `records/<topic>`、機能は `records/<os>-<feature>`）を保存のコミットに付け、origin にプッシュする（外に出す操作なので利用者の許可を得る）。タグがあれば、ブランチをマージする前でも、マージしないまま終わっても辿れる（2026-12-12 に決めた）
3. 参照を調べる。完全なパスだけでなく、ファイル名（`basename`）と、文書の中の相対リンク・省略した書き方（例: `review-v{1,2,3}`）でも `git grep` する
4. 残る文書・規則からの参照のうち、リンク（`](...)`）と、入口になる README・一覧（文書の表、probes の一覧）は、「畳んだ記録」の節を指すように直す。記録の文書の中で消したファイルを文字で指している文は書き換えない（記録として読むため。タグで引く）。ハッシュで固定しているソース（`ios/`・`mac/` の一部）の参照は、そのときは直さず、「畳んだ記録」の「後で直す参照」の表に、参照元のファイルと行・指していたパスを書いておき、次にそのファイルを変えるときに直す
5. 終わりの記録に「畳んだ記録」の節を作る: 保存のコミット、消したパスの一覧、後で直す参照の表。終わりの記録が無いもの（機能 `<os>/<feature>/`、`android-c-abi` のような古い課題）は README に書く（機能は畳むときに `<os>/<feature>/README.md` を作る）
6. 下の「畳んだ記録の一覧」に 1 行足す
7. 消す変更は、保存のコミットとは別のコミットにする

前提: マージは merge commit だけにし（GitHub の設定で squash と rebase を止めた。2026-12-12）、履歴を書き換えない（`topics/repository-size/README.md` の書き換えの案は撤回した）。

### 畳んだ記録の一覧

| 対象 | 「畳んだ記録」の場所 | 保存のコミット | 畳んだ日 |
|---|---|---|---|
| `topics/ios-c-abi` | [終わりの記録](topics/ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) の 6 章 | `7668e5fc`（`records/ios-c-abi`） | 2026-12-12 |
| `topics/android-c-abi` | [README](topics/android-c-abi/README.md) の「畳んだ記録」 | `7668e5fc`（`records/android-c-abi`） | 2026-12-12 |
| `topics/macos-c-abi` | [終わりの記録](topics/macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) の 7 章 | `7668e5fc`（`records/macos-c-abi`） | 2026-12-12 |

### 過去の記録の探し方

1. 作業ツリーを探す
2. 見つからなければ、上の「畳んだ記録の一覧」から対象を選び、その「畳んだ記録」の節でパスとコミットを見る
3. 中身を探すときは `git grep <語> <タグ> -- <パス>`、全文を読むときは `git show <タグ>:<パス>`（タグは `git tag -l 'records/*'` で一覧できる。保存のコミットでも同じ）
4. どの課題・機能か分からないときは、`git tag -l 'records/*'` のすべてのタグについて `git grep <語> <タグ> -- artifact/` を流す
