# Android の汎用 C ABI

- 状態: **完了（2026-10-18）**。製品 1.13.0（Android のライブラリ 2.0.0）でリリースした（タグ `1.13.0` = main の `b507c42c`。もとの 5.3）
- 畳んだ: 2026-12-12。途中の版・回のレビュー、作業メモ、古い版の設計書を消した（タグ `records/android-c-abi`。下の「畳んだ記録」）
- 記録日: 2026-10-03
- 分類: 横断課題（アーキテクチャ）。機能追加ではない
- 進め方: Windows（`windows-architecture`）と同じ汎用 C ABI を、1 OS ずつ作る。このトピックは Android の分で、最初に行う（D-1）。iOS / macOS は Android が終わってから別のトピックにする
- 対象: `android/android_library`、`android/unity_android_plugin`（新しい C ABI のモジュールに置き換える）、`android/AndroidLibraryExample`、`scripts/android/build_android_library_aar.sh`、`scripts/common/publish_docs.sh`、配布物 `android-native-toolkit-*.aar` / `unity-android-native-toolkit-*.aar`
- チケット: NTKIT-17（ブランチ `feature/NTKIT-17` の名前から。中身は未確認）
- 手本: `artifact/topics/windows-architecture/`（1.12.0 で出荷した Windows の C ABI）

## 要約

Windows と同じ汎用 C ABI の Android の分（最初の OS）。ネイティブの利用者に届かないロジックを `unity_android_plugin` から `android_library` へ移し、NDK の C ABI（`android_library_capi`、Gradle では `:ntk`）を足して、`unity_android_plugin` を消した（Android 2.0.0）。ツールチェーンの移行（Kotlin 2.4.20、AGP 9.3.1、compileSdk 36）もこの課題で行った。

## 次にすること

小さな残りが 2 つある（もとの 5.3、段階 4 の結果 8 章）。

1. エミュレータ（API 35）の基準は段階 3 のまま。次に全件を流すときに `--baseline` で取り直す
2. エミュレータで時々、`ShareUiTest` の s14 が「the Sharesheet did not open」で失敗する（遅いときに 10 秒で開かない）。直していない

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) | 企画（もとの 0〜7 章）と、README の頭にあった改訂の記録 |
| [plans/2026-10-03-android-c-abi-decisions.md](plans/2026-10-03-android-c-abi-decisions.md) | 未決事項（もとの 8 章。D-x の決定） |
| [plans/2026-10-03-android-c-abi-dod.md](plans/2026-10-03-android-c-abi-dod.md) | DoD（もとの 9 章） |
| `designs/` | UI テスト、サンプル、C ABI の第 1 部・第 2 部などの設計書 |
| `results/` | 段階ごとの作業の記録と結果（`2026-10-10-android-c-abi-stage2c-handoff.md` は Unity への申し送り） |
| `reviews/` | 企画・設計・実装のレビュー |

## 章の行き先

2026-12-12 に、この README の章を `plans/` のファイルへ移した（`topic-document-size`）。章の番号と中身は変えていないので、ほかの文書の「README の 8.1」「README D-16」のような参照は、下の表の行き先の同じ番号で引ける。この README には状態・要約・次にすること・文書・関連だけを置き、段階の経過は書き足さない（`artifact/README.md`「README に書くもの」）。

| README の章 | 今の場所 |
|---|---|
| 0. 調べたこと | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 1. 何が問題か | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 2. なぜ今やるか | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 3. 目標の構成 | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 4. Kotlin の API の方針 | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 5. 段階 | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 6. 公開面の規模 | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 7. 検証方法 | [plans/2026-10-03-android-c-abi-plan.md](plans/2026-10-03-android-c-abi-plan.md) |
| 8. 未決事項 | [plans/2026-10-03-android-c-abi-decisions.md](plans/2026-10-03-android-c-abi-decisions.md) |
| 9. DoD | [plans/2026-10-03-android-c-abi-dod.md](plans/2026-10-03-android-c-abi-dod.md) |
| 10. 関連 | この README の「関連」 |

## 関連（もとの 10 章）

- `artifact/topics/windows-architecture/README.md`（手本。特に 5 章の段階の分け方、6 章の壊れる場所、8 章の D-4〜D-10）
- `artifact/topics/windows-architecture/designs/2026-09-21-windows-architecture-c-abi-design.md`（引き継ぐ規約の出典）
- `artifact/topics/migration/README.md` 7 章（`android-toolchain-migration`。D-14）
- `artifact/topics/bridge-testing/README.md`（ブリッジの層のテストの穴。C ABI のテストを作るときに参照する）
- `agent-rules/coding-rules/android.md`（ログの規則の例外を 1b の前に足す。段階 3 で、モジュールの配置の表を `android_library_capi` に書き換える）
- `reviews/2026-10-03-android-c-abi-plan-review-v3.md`（この README のレビューの最後の回。v1・v2 は畳んだ。下の「畳んだ記録」）

## 畳んだ記録（2026-12-12）

sdk-maintenance の段階 4b で、完了した課題の文書を畳んだ。この課題には終わりの記録が無いので、ここに書く。

- 保存のコミット: `7668e5fc`（タグ `records/android-c-abi`）。消したファイルはこのタグから取り出せる: `git show records/android-c-abi:artifact/topics/android-c-abi/<パス>`。語で探すときは `git grep <語> records/android-c-abi -- artifact/topics/android-c-abi/`
- 残したもの: README、終わりの記録、各文書の最終版、レビューの最後の回、照合器と課題の外のコードが名指しするファイル、残る文書から指されている spike のコード（[artifact/README.md](../../README.md) の「文書の残し方と畳み方」）
- 残した文書の中で、消したファイルを文字で指している所（パスを書いた文。リンクは無かった）は書き換えていない。記録として読むためで、上のタグで引く
- 課題の外から名指しされていて残したものは無い
- 後で直す参照: 無し

消したパス（20 件。`artifact/topics/android-c-abi/` から）:

- 作業メモ（2）: `results/2026-10-05-android-c-abi-stage1b-working-notes.md`、`results/2026-10-05-android-c-abi-stage2b-working-notes.md`
- レビューの途中の版・回（16）: `reviews/2026-10-03-android-c-abi-plan-review-v1.md`、`reviews/2026-10-03-android-c-abi-plan-review-v2.md`、`reviews/2026-10-04-android-c-abi-c-abi-design-review-v1.md`、`reviews/2026-10-04-android-c-abi-c-abi-design-review-v2.md`、`reviews/2026-10-04-android-c-abi-c-abi-design-review-v3.md`、`reviews/2026-10-04-android-c-abi-c-abi-design-review-v4.md`、`reviews/2026-10-04-android-c-abi-kotlin-api-design-review-v1.md`、`reviews/2026-10-04-android-c-abi-kotlin-api-design-review-v2.md`、`reviews/2026-10-04-android-c-abi-kotlin-api-design-review-v3.md`、`reviews/2026-10-04-android-c-abi-kotlin-api-design-review-v4.md`、`reviews/2026-10-04-android-c-abi-kotlin-api-design-review-v5.md`、`reviews/2026-10-04-android-c-abi-sample-app-design-review-v1.md`、`reviews/2026-10-04-android-c-abi-sample-app-design-review-v2.md`、`reviews/2026-10-05-android-c-abi-c-abi-design-part2-review-v1.md`、`reviews/2026-10-10-android-c-abi-stage2b-review-v1.md`、`reviews/2026-10-10-android-c-abi-stage2b-review-v2.md`
- 文書の途中の版・回（2）: `designs/2026-10-04-android-c-abi-sample-app-design-v1.md`、`designs/2026-10-04-android-c-abi-sample-app-design-v2.md`
