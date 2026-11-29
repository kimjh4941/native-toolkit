# 段階 0g の作業の記録（framework の bundle id とログの subsystem）

- 記録日: 2026-11-29
- 段階: 0g（企画 `plans/2026-11-22-macos-c-abi-plan.md` の 5 章の 0g の行。決定 D-12）
- ブランチ: `feature/NTKIT-19`。0f を閉じたコミット `1d2025c4` の上の未コミットの変更
- 環境: この Mac で**ビルドだけ**（Xcode 26.6 と 26.3）。テストは流していない（VM で別の作業が流す。6 章）
- 手本: iOS の 0g（コミット `7919721a`。`IosLibrary.xcodeproj` の framework の 2 構成の `PRODUCT_BUNDLE_IDENTIFIER` だけを変え、サンプルとテストのターゲットは変えなかった）

## 1. 変えたもの

| 所 | 前 | 後 | 理由 |
|---|---|---|---|
| `mac/MacLibrary/MacLibrary.xcodeproj` の `MacLibrary` ターゲット（Debug / Release）の `PRODUCT_BUNDLE_IDENTIFIER` | `mac.library.MacLibrary.MacLibrary` | `com.jonghyunkim.nativetoolkit.MacLibrary` | D-12 の C（持っていない名前空間をやめる。iOS の `com.jonghyunkim.nativetoolkit.IosLibrary` と同じ形） |
| `mac/MacLibrary/MacLibrary/Common/Log.swift` の `Logger` の subsystem | `com.unity.native.toolkit` | `com.jonghyunkim.nativetoolkit.MacLibrary` | D-12（ログの subsystem も同じ名前空間に）。category は `NativeToolkit` のまま。DocC に subsystem、前の名前、`log stream` の絞り方を書いた |

**変えなかったもの**: サンプルのアプリ（`com.jonghyunkim.mac.nativetoolkit.example`）、`MacLibraryTests`（`mac.library.MacLibrary.MacLibraryTests`）、`MacLibraryExampleTests`・`MacLibraryExampleUITests`（`mac.library.example.*`）の bundle id（企画 7 章の更新のテストで、2.0.0 のサンプルが 1.x のサンプルを上書きするため。D-12）。`UnityMacPlugin` のプロジェクト（ビルドの外。D-22）。`MacLibraryCApi` の bundle id は 2b で作るときに付ける。

ログの形（`Log.d` / `Log.e`、すべて `.public`、1 つの category）は変えていない。iOS の 1b の形（ファイルごとの `os.Logger`、補間ごとの `privacy:`、category は型の名前）にするのは 1b（企画 4 章の「ログの規則」の行）。`agent-rules/coding-rules/mac.md` のログの規則は subsystem を書いていない（`Log.d(TAG, ...)` の形だけ）ので、0g では変えない。1b で iOS の `ios.md` と同じ形の規則（subsystem `com.jonghyunkim.nativetoolkit.MacLibrary`）を書く。

## 2. 合わせる所を探した結果

| 探した所 | 結果 |
|---|---|
| ソース・テスト・ランナー（`mac/`、`scripts/`、`agent-rules/`。`rg` で `com.unity.native.toolkit`、`mac.library.MacLibrary`、`subsystem`、`log stream`、`predicate`、`Bundle(identifier`、`bundleIdentifier`、`UserDefaults`） | 変える所は無かった。subsystem や framework の bundle id を照らすテストは無い（`ClipboardLogAuditTests` は Clipboard のソースのログの補間を見るだけで、subsystem を見ない）。ライブラリのコードは自分の bundle id を使わず、`UserDefaults` も持たない（1.x が保存したものへの影響は無い見込み）。ランナーの `RUNNER_BUNDLE_ID`（`mac.library.example.MacLibraryExampleUITests.xctrunner`）は UI テストのターゲットのもので変わらない |
| マニュアル（`manual/`） | `com.unity.native.toolkit` も framework の bundle id も書かれていない |
| `mac/UnityMacPlugin/.../UnityMacPlugin.md`（DocC） | 「subsystem で絞る」とだけあり、名前は書いていない。ブリッジは段階 3 で消すので変えない |
| `artifact/` の過去の記録（Clipboard の手での確かめの記録、UI テストの設計書の 0b の経過、企画・決定・調査） | 当時の値の記録なので書き換えない。これから `log stream` で絞るときは新しい subsystem を使う |

## 3. 確かめたこと（この Mac ではビルドだけ）

| 確かめ | 結果 |
|---|---|
| 2 つの scheme を clean・whole-module で、Xcode 26.6 と 26.3 | 4 回ともエラー 0、警告 0 |
| `-showBuildSettings`（7 ターゲット × 2 構成） | 差は `MacLibrary` の 2 構成の `PRODUCT_BUNDLE_IDENTIFIER` だけ |
| 生成物 | サンプルの中の `MacLibrary.framework` の `Info.plist` の `CFBundleIdentifier` は `com.jonghyunkim.nativetoolkit.MacLibrary`、サンプルのアプリは `com.jonghyunkim.mac.nativetoolkit.example` のまま。framework のバイナリの文字列に新しい subsystem があり、`com.unity.native.toolkit` は無い |
| swiftinterface | `MacLibrary-after-0f.swiftinterface` と同じ（bundle id と subsystem は interface に出ない）。0g の版は保存していない（差が無いため） |
| 単体テストの監査表（U-29） | 載せた 22 の suite と helper の本文は変わらず、私物への届き方も変わらない（変わったのは `Log.swift` の subsystem と pbxproj の bundle id）。照らす語は表と一致（仮のレビューで 22 が選ばれ問題 0）。`treeHash` を取り直し、`auditedBy` を `Claude (stage 0g re-audit)` に、**`review` は null**（別のモデルのレビューは親が頼む）。ランナーの自己テスト 213 件、成功（skip 8） |

## 4. 2.0.0 の移行ガイドに書くこと（0g の分）

| 変更 | 利用者がすること |
|---|---|
| `MacLibrary.framework` の bundle id が `mac.library.MacLibrary.MacLibrary` から `com.jonghyunkim.nativetoolkit.MacLibrary` に変わる（モジュール名 `MacLibrary` と `import MacLibrary` は変わらない） | framework を bundle id で探すコード（`Bundle(identifier:)` など）、署名・公証・配布の設定で bundle id を書いた所を直す。1.x の `MacLibrary.framework` と 2.0.0 は同じアプリに入れられない（同じ名前の framework。D-12） |
| ライブラリのログの subsystem が `com.unity.native.toolkit` から `com.jonghyunkim.nativetoolkit.MacLibrary` に変わる（category は `NativeToolkit` のまま） | `log stream` / `log show` の `--predicate`、Console.app の絞り込み、ログの設定（`log config`、構成プロファイル）で前の subsystem を使っていたら新しい名前にする |

## 5. 公開 API

宣言の差分は無い（3 章）。利用者に見える変化は 4 章の 2 つ（bundle id とログの subsystem）。

## 6. VM で確かめてほしいこと（15 の VM と 26 の VM）

企画の 0g の行の区切り: **0e〜0g の後に全件を流し、0d の基準と同じ結果になることを確かめる**（7 章の区切り）。

1. 全件（`MacLibraryTests` 335 件、`MacLibraryExampleTests`、UI テスト全件）を流し、0d の基準と比べる。差は 0e・0f で足した単体テスト（`@Test` 308 → 335、引数付きを数えて +32 ケース）だけになる見込み。そろったら基準を取り直す（iOS の 0g と同じ）
2. framework の bundle id が変わったので、サンプルの中で `MacLibrary.framework` が読み込まれ、署名（VM の ad-hoc）と起動が通ること（UI テストが動けば確かめられる）
3. ログの subsystem が変わったことは、テストの合否に効かない（ログを読むテストは無い）。必要なら VM の中で `log stream --predicate 'subsystem == "com.jonghyunkim.nativetoolkit.MacLibrary"'` で出ることを見る

## 7. 残っていること

- 6 章の全件と基準の取り直し
- 単体テストの監査表の別のモデルのレビュー
- 1b のログの規則（`mac.md` に subsystem を含む規則を書く）
- 企画 8.3 の表の bundle id の行と README の状態の行は、0g を閉じるときに親がまとめて行う
