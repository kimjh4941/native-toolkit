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

1 行 1 トピック。詳細は各 README に書き、ここには要約だけを置く。要約は 1〜2 文にし、段階の経過は書き足さない（経過は各 README か `results/` に書く。2026-12-06 に、1 行が 3,000 文字を超えていた要約を縮めた）。

| トピック | 分類 | 状態 | 最終更新 | 概要 |
|---|---|---|---|---|
| [sdk-maintenance](topics/sdk-maintenance/README.md) | 整備 | 進行中 | 2026-12-06 | 機能を足す前に、規則・記録・テストの口・配布の形を整える。下の未完のトピックと C ABI の終わりの記録の残りを棚卸しし、順番を決めた |
| [migration](topics/migration/README.md) | 移行 | 一部対応 | 2026-12-06 | ツールチェーン・言語モードの移行。Android・iOS・macOS は各 C ABI の課題で済んだ。残りは Windows の Toolset・SDK の移行先 |
| [bridge-testing](topics/bridge-testing/README.md) | テスト債務 | 完了 | 2026-12-06 | Unity のブリッジ層を通るテストが無かった。ブリッジは 2.0.0 で全 OS から消え、C ABI のテストに置き換わった |
| [feature-scoped-testing](topics/feature-scoped-testing/README.md) | テスト基盤 | 未着手 | 2026-12-06 | 変えた機能のテストだけを全 OS でまとめて流す口。iOS・macOS は UI テストの `--feature` だけある |
| [feature-split-distribution](topics/feature-split-distribution/README.md) | アーキテクチャ | 未着手 | 2026-10-10 | 必要な機能だけを入れられる配布物にする。全 OS の C ABI がそろったので着手できる。測ってから決める |
| [manual-integrity](topics/manual-integrity/README.md) | ドキュメント | 完了 | 2026-12-06 | マニュアルの画像・アンカーの切れ。1.15.0 で `verify_manual.sh` の 8 項目がすべて 0 になった |
| [android-c-abi](topics/android-c-abi/README.md) | アーキテクチャ | 完了 | 2026-10-18 | Android の汎用 C ABI（`android_library_capi`）を作り、`unity_android_plugin` を消した。1.13.0（Android 2.0.0）でリリース。小さな残りは README 5 章 |
| [ios-c-abi](topics/ios-c-abi/README.md) | アーキテクチャ | 完了 | 2026-11-22 | iOS の汎用 C ABI（`IosLibraryCApi`）を作り、`UnityIosPlugin` を消した。1.14.0（iOS 2.0.0）でリリース。残りは [終わりの記録](topics/ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) の 3 章 |
| [macos-c-abi](topics/macos-c-abi/README.md) | アーキテクチャ | 完了 | 2026-12-06 | macOS の汎用 C ABI（`MacLibraryCApi`）を作り、`UnityMacPlugin` を消した。1.15.0（macOS 2.0.0）でリリース。残りは [終わりの記録](topics/macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) の 3 章 |
| [memory-sanitizers](topics/memory-sanitizers/README.md) | テスト債務 | 一部対応 | 2026-12-06 | メモリのサニタイザーでテストを流す。Android・iOS・macOS は済んだ。残りは Windows の C ABI（優先度 高） |
| [repository-size](topics/repository-size/README.md) | リポジトリ運用 | 未着手 | 2026-10-25 | `dist/`・`docs/`・`manual/` を版ごとにコミットしていて、リポジトリが増え続ける。急がない |
| [topic-document-size](topics/topic-document-size/README.md) | ドキュメント | 未着手 | 2026-10-31 | 大きいトピックの README が一度に読めない。README を状態とリンクだけにし、決定・段階・DoD を分ける |
| [windows-architecture](topics/windows-architecture/README.md) | アーキテクチャ | 進行中 | 2026-12-08 | Windows の C++ API と C ABI への分離。1.12.0 でリリース。公開の入口は今の C++ API の形のままにすると決めた（2026-12-08）。残りは通知の活性化の自動テスト、CI、Doxygen の分割（README 5.3） |
| [agent-interface](topics/agent-interface/README.md) | アーキテクチャ | 企画中 | 2026-12-10 | AI の agent が利用者になる前提で、agent 向けの入口（CLI・MCP・`llms.txt` などの文書）をどう持つか。OS の公式の道具の導入の案と、組み込み用のスキルを配る案もある。決定はまだ無い |

状態の語彙: 未着手 / 企画中 / 設計済 / 進行中 / 一部対応 / 完了

### ここに書かないもの

| 書かないもの | 書く場所 |
|---|---|
| 機能開発のタスク | `<os>/<feature>/` の設計書とチケット |
| 作業ごとの進捗 | 各トピックの README、または `results/` |
| 件数・診断数などの実測値 | 各トピックの README（生成ファイルがあればそちら） |
