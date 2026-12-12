# iOS の汎用 C ABI

- 状態: **完了（2026-11-22）**。製品 1.14.0（iOS のライブラリ 2.0.0）でリリースした（タグ `1.14.0` = `eaa20819`）。リリースの後に残す項目は [終わりの記録](results/2026-11-22-ios-c-abi-closing.md) の 3 章
- 畳んだ: 2026-12-12。途中の版・回のレビュー、作業メモ、swiftinterface の写し、一部の probe を消した（タグ `records/ios-c-abi`。[終わりの記録](results/2026-11-22-ios-c-abi-closing.md) の 6 章）
- 記録日: 2026-10-18
- 分類: 横断課題（アーキテクチャ）。機能追加ではない
- 進め方: Windows（`windows-architecture`、1.12.0）と Android（`android-c-abi`、1.13.0）と同じ汎用 C ABI を、1 OS ずつ作る。このトピックは iOS の分（D-1）。macOS は iOS が終わってから別のトピックにする
- 対象: `ios/IosLibrary`、`ios/UnityIosPlugin`（新しい C ABI のモジュールに置き換える）、`ios/IosLibraryExample`、`scripts/ios/build_ios_library_xcframework.sh`、`ios/generate_docc.sh`、`scripts/common/publish_docs.sh`、配布物 `ios-native-toolkit-*.xcframework` / `unity-ios-native-toolkit-*.xcframework`
- チケット: NTKIT-18（ブランチ `feature/NTKIT-18` の名前から。中身は未確認）
- 手本: `artifact/topics/android-c-abi/`（直前に出荷した C ABI。段階の分け方、設計書、照合、Unity への申し送り）と `artifact/topics/windows-architecture/`（規約の出典）

## 要約

Windows・Android と同じ汎用 C ABI の iOS の分。`UnityIosPlugin` のロジックを `IosLibrary`（Swift 6、strict concurrency complete）へ移し、dynamic の `IosLibraryCApi`（`ntk_*` の 134 関数。Swift の `@c @implementation`）を足して、`UnityIosPlugin` を消した（iOS 2.0.0）。

## 次にすること

この課題に次の作業は無い。残す項目は [終わりの記録](results/2026-11-22-ios-c-abi-closing.md) の 3 章（`sdk-maintenance` の D で仕分ける）。

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) | 企画（もとの 0〜7 章）と、README の頭にあった改訂・状態・経過の記録 |
| [plans/2026-10-18-ios-c-abi-decisions.md](plans/2026-10-18-ios-c-abi-decisions.md) | 未決事項（もとの 8 章。D-x の決定） |
| [plans/2026-10-18-ios-c-abi-dod.md](plans/2026-10-18-ios-c-abi-dod.md) | DoD（もとの 9 章） |
| `designs/` | UI テスト、Swift の API、C ABI の第 1 部・第 2 部、更新のテストなどの設計書 |
| `results/` | 段階ごとの作業の記録と結果、`swiftinterface/`（照合器が読む） |
| `reviews/` | 企画・設計・実装・マニュアルのレビュー |
| [results/2026-11-22-ios-c-abi-closing.md](results/2026-11-22-ios-c-abi-closing.md) | 終わりの記録: 出来上がったもの、古くなった記述の対応、リリースの後に残す項目 |

## 章の行き先

2026-12-12 に、この README の章を `plans/` のファイルへ移した（`topic-document-size`）。章の番号と中身は変えていないので、ほかの文書の「README の 8.1」「README D-16」のような参照は、下の表の行き先の同じ番号で引ける。この README には状態・要約・次にすること・文書・関連だけを置き、段階の経過は書き足さない（`artifact/README.md`「README に書くもの」）。

| README の章 | 今の場所 |
|---|---|
| 0. 調べたこと | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 1. 何が問題か | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 2. なぜ今やるか | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 3. 目標の構成 | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 4. Swift の API の方針 | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 5. 段階 | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 6. 公開面の規模 | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 7. 検証方法 | [plans/2026-10-18-ios-c-abi-plan.md](plans/2026-10-18-ios-c-abi-plan.md) |
| 8. 未決事項 | [plans/2026-10-18-ios-c-abi-decisions.md](plans/2026-10-18-ios-c-abi-decisions.md) |
| 9. DoD | [plans/2026-10-18-ios-c-abi-dod.md](plans/2026-10-18-ios-c-abi-dod.md) |
| 10. 関連 | この README の「関連」 |

## 関連（もとの 10 章）

- `artifact/topics/android-c-abi/README.md`（手本。段階の分け方、D-n、5.2、7 章）と設計書 第 1 部・第 2 部（引き継ぐ規約と状態機械）、`results/2026-10-10-android-c-abi-stage2c-handoff.md`（Unity の包み）
- `artifact/topics/windows-architecture/designs/2026-09-21-windows-architecture-c-abi-design.md`（規約の出典）
- `results/2026-10-18-ios-c-abi-android-lessons.md`（Android から引き継ぐ知見）
- `reviews/2026-10-18-ios-c-abi-plan-review-v3.md`（この README のレビューの最後の回。v1・v2 は畳んだ。終わりの記録の 6 章）
- `artifact/topics/migration/README.md`（`swift6-migration` と Bridge callback actor-boundary の案 C。D-14）
- `artifact/topics/bridge-testing/README.md`（ブリッジの層のテストの穴。ブリッジを消すので、C ABI のテストで置き換える）
- `artifact/topics/memory-sanitizers/README.md`（iOS は ASan / TSan）
- `artifact/topics/feature-split-distribution/README.md`、`artifact/topics/feature-scoped-testing/README.md`（iOS は C ABI 化と合わせる）
- `agent-rules/coding-rules/ios.md`（ログの規則の例外を 1b の前に足す。段階 3 で、ブリッジの記述を `IosLibraryCApi` に書き換えた）
- `agent-rules/coding-rules/common.md`（UI 自動テストの「自動化しないもの」。7.2）
