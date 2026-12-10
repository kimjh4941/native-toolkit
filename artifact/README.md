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

### トピック一覧

1 行 1 トピック。詳細は各 README に書き、ここには要約だけを置く。

| トピック | 分類 | 状態 | 最終更新 | 概要 |
|---|---|---|---|---|
| [migration](topics/migration/README.md) | 移行 | 進行中 | 2026-12-06 | ツールチェーン・言語モード移行（Swift 6 / Android / Windows）の管理。iOS の Swift 6 は ios-c-abi の段階 0e・0f で済んだ（2026-11-22 の追記）。macOS も macos-c-abi の段階 0e・0f で済んだ（2026-12-06 の追記） |
| [bridge-testing](topics/bridge-testing/README.md) | テスト債務 | 完了 | 2026-12-06 | Unity ブリッジ層（Objective-C `.m`）を通るテストが iOS の全機能に無い（2026-08-15）。iOS のブリッジは iOS 2.0.0 で削除し、境界は C ABI のテスト（`IosLibraryCApiTests`、`test_ios.sh --capi` / `--capi-ui`）に置き換わった（2026-11-22）。macOS の `UnityMacPlugin` も macOS 2.0.0 で削除し、C ABI のテスト（`MacLibraryCApiTests`、`test_mac.sh --capi` / `--capi-ui`）に置き換わった（2026-12-06）。残りは無い |
| [feature-scoped-testing](topics/feature-scoped-testing/README.md) | テスト基盤 | 未着手 | 2026-12-06 | 全 OS で、機能の名前か変えたファイルから、その機能のテストだけをまとめて流せる口を足す。共通の部分を変えたら全機能、機能をまたぐテストはいつも入れ、DoD と基準の取り直しの全件の実行は残す。Android と Windows から着手し、iOS / macOS は C ABI 化と合わせる。iOS には `test_ios.sh --feature`（UI テストだけ）ができた（2026-11-22 の追記）。macOS にも `test_mac.sh --feature`（UI テストだけ）ができた（2026-12-06 の追記） |
| [feature-split-distribution](topics/feature-split-distribution/README.md) | アーキテクチャ | 未着手 | 2026-10-10 | 全 OS で、配布物が全機能を 1 つの成果物に入れている。利用者が必要な機能だけを入れられる形にする。案は「共通部分と機能ごとの成果物に分け、今の名前を全部入りの入口として残す」。2.0.0 は 1 つの成果物のまま出す。着手はほかの OS（iOS / macOS）の C ABI 化の後（利用者の決定）で、全 OS をまとめて設計し、測ってから決める |
| [manual-integrity](topics/manual-integrity/README.md) | ドキュメント | 一部対応 | 2026-09-06 | マニュアルの画像リンク切れ・アンカー切れ（index 機能一覧は修正済み） |
| [android-c-abi](topics/android-c-abi/README.md) | アーキテクチャ | 完了 | 2026-10-18 | Windows（windows-architecture）と同じ汎用 C ABI を 1 OS ずつ作る、その最初の Android の分。iOS / macOS は Android の後に別のトピックにする。Android には C のコードが無く、ネイティブ利用者に届かないロジックが Unity のブリッジに残っているので、先に `android_library` へ移してから NDK の C ABI（`android_library_capi`）を足し、`unity_android_plugin` を消す。未決事項 D-1〜D-18 のうち 13 個を決定済み（D-10 は ABI だけ）。残りは C ABI の設計で決める。ツールチェーンの移行（Kotlin 2.4.20、AGP 9.3.1、compileSdk 36）もこのトピックで行う。企画書は別モデルのレビューを 3 回通した（区分 A は 0）。段階 0（Gradle のルートを `android/` に移す）は完了。段階 0a（UI テストのスパイク）も完了し、試した項目はすべて自動化できた。UI テストの設計書はレビューを通して決定済み。段階 0b（testTag）も完了。段階 0c（UI テスト）も完了し、設計書の全ケースが実機（API 36）とエミュレータ（API 35）の両方で通る。Dialog を層に分けることと、notification の依存の向きを直すことを 1b に足した。段階 0d（テストのスクリプトの全体と基準）も完了し、両方の環境で全 317 件の基準を記録した。段階 0e（パッケージ名を `com.jonghyunkim.nativetoolkit` に変更）も完了。全体の実行は、0h の後と 1b の後の区切りで行う。段階 0f（AGP 9.3.1、Gradle 9.7.0、Kotlin 2.4.20、Dokka 2.2.0、JVM 17）も完了。段階 0g（compileSdk 36 と androidx の依存）も完了。段階 0h（サンプルの targetSdk 36）も完了し、0e〜0h の後の全体の実行は両方の環境とも 317 件すべて成功で、0d の基準と同じだった。段階 0 はすべて完了。段階 1a のスパイクも完了し、前提 3 つ（Prefab と libc++、`JNI_OnLoad` の 2 回目、利用者に伝わる Kotlin の stdlib）の直し方を実物で確かめた。C ABI の設計書の第 1 部（スレッド・寿命・Context）も、別モデル 2 者のレビューを 5 回通して決定した。段階 1b（Kotlin の API の補完）、2a（照合を OS ごとに）、2b（C ABI の実装。155 関数、テスト、smoke、配布物の照合。実装のレビュー 3 回、両方の環境の全件の実行で基準を取り直した。2026-10-10）も完了。2c の申し送り（対応表と移行の手引き）も作成済み。段階 3（`unity_android_plugin` の削除。利用者の決定で 2c より先に行った）と段階 4（マニュアルの 1.13.0、C ABI の Doxygen、配布物とマニュアルの依存の照合）も完了（2026-10-10）。2c（`unity-native-plugin` の移行）も完了し、1.13.0（Android 2.0.0）でリリースした（2026-10-18。README 5.3）。小さな残りは、エミュレータの基準の取り直しと、エミュレータで時々失敗する `ShareUiTest` の s14（段階 4 の結果 8 章） |
| [ios-c-abi](topics/ios-c-abi/README.md) | アーキテクチャ | 完了 | 2026-11-22 | Windows・Android と同じ汎用 C ABI の iOS の分。`UnityIosPlugin` のロジックを `IosLibrary`（Swift 6、strict concurrency complete）へ移し、dynamic の `IosLibraryCApi`（`ntk_*` の 134 関数。Swift の `@c @implementation`）を足して、`UnityIosPlugin` を消した（iOS 2.0.0）。すべての段階と 9 章の DoD が済み、製品 1.14.0 でリリースした（2026-11-22。README 5.3）。リリースの後に残す項目は締めの記録の 3 章。詳細は [README](topics/ios-c-abi/README.md) と [締めの記録](topics/ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) |
| [macos-c-abi](topics/macos-c-abi/README.md) | アーキテクチャ | 完了 | 2026-12-06 | Windows・Android・iOS と同じ汎用 C ABI の macOS の分（最後の OS）。`UnityMacPlugin`（Unity 専用の 44 関数）のロジックを `MacLibrary`（Swift 6）へ移し、`@c @implementation` の `MacLibraryCApi`（`ntk_*` の 104 関数）を足して、`UnityMacPlugin` を消した（macOS 2.0.0）。すべての段階と DoD が済み、製品 1.15.0 でリリースした（2026-12-06、タグ `1.15.0` = `4eca7e3f`）。15 も 26 も tart の VM で確かめ（D-21 の見直し: この Mac では UI テストを流さない）、27 は対応予定。リリースの後に残す項目は [終わりの記録](topics/macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) の 3 章。文書は `topic-document-size` の案の形（README は状態とリンクだけ） |
| [memory-sanitizers](topics/memory-sanitizers/README.md) | テスト債務 | 未着手 | 2026-12-06 | Windows・iOS・macOS でメモリのサニタイザー（MSVC / Xcode の AddressSanitizer）を使ったテストをしたことが無い（2026-10-10）。Android の C ABI は TB-9 で HWASan を入れた。iOS は ios-c-abi で C ABI のテストをシミュレーターの ASan・TSan と実機の ASan で流した（2026-11-22 の追記）。macOS も macos-c-abi で C ABI のテストを VM の ASan・TSan で流した（2026-12-06 の追記）。残りは Windows（C ABI、優先度 高） |
| [repository-size](topics/repository-size/README.md) | リポジトリ運用 | 未着手 | 2026-10-25 | リリースのたびに `dist/`・`docs/`・`manual/` を版ごとに丸ごとコミットしていて、リポジトリが増え続ける。今は約 126 MB（上限 10 GB）で急がないが、長く運用すると clone と作業ツリーが重くなる。案は、配布物を GitHub Releases の添付にする、ドキュメントを別のブランチかリポジトリにする、など。過去の履歴の書き換えは最後の手段。着手は ios-c-abi の後 |
| [topic-document-size](topics/topic-document-size/README.md) | ドキュメント | 未着手 | 2026-10-31 | 大きいトピックの README（ios-c-abi 119 KB、android-c-abi 108 KB）が一度に読めず、agent が決定の 1 行を確かめるにも長い範囲を読む。README には状態・要約・リンクだけを置き、決定・段階・検証・DoD を別のファイルに分ける案。進行中のトピックの途中では参照が崩れるので、ios-c-abi のリリースの後か、新しいトピックから行う |
| [windows-architecture](topics/windows-architecture/README.md) | アーキテクチャ | 進行中 | 2026-12-08 | Windows ライブラリの構成再編と、C++ API（`WindowsLibrary`）/ 汎用 C ABI（`WindowsLibraryCApi`）への分離。段階 0〜6 と、その後に見つかった 4 件の対処は完了し、1.12.0 でリリースした（2026-10-03）。活性化の自動テストと段階 7（CI）が残り、ほかに API リファレンス（Doxygen）を C++ の API と C ABI に分ける小さな作業がある（README 5.3）。公開の入口は今の C++ API の形のままにすると決めた（2026-12-08） |
| [agent-interface](topics/agent-interface/README.md) | アーキテクチャ | 企画中 | 2026-12-10 | AI の agent が native-toolkit の利用者になる前提で、agent 向けの入口（CLI・MCP・文書）をどう持つか。案: CLI と agent が読みやすい文書（`llms.txt`）を本体にし、MCP は CLI の上に薄く載せる。組み込むとき（開発時）から始めるのを推奨。2026-12-10 に OS の公式の道具（Android CLI、Xcode の MCP、winapp CLI）を調べ、native-toolkit の開発での導入の案（Android と Xcode は導入、winapp は GA まで待つ）と、組み込み用のスキルを配る案を足した。決定はまだ無い |

状態の語彙: 未着手 / 企画中 / 設計済 / 進行中 / 一部対応 / 完了

### ここに書かないもの

| 書かないもの | 書く場所 |
|---|---|
| 機能開発のタスク | `<os>/<feature>/` の設計書とチケット |
| 作業ごとの進捗 | 各トピックの README、または `results/` |
| 件数・診断数などの実測値 | 各トピックの README（生成ファイルがあればそちら） |
