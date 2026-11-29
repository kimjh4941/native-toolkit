# 段階 0f のレビュー v1

- 日付: 2026-11-29
- 対象: `git diff a2c52944 1a38052b`（0f のコミット `1a38052b`）。4 つのターゲットの `SWIFT_VERSION` 6.0、`ClipboardPasteContainerView` の取り消しを `PasteCancellation` の `isolated deinit` へ移したこと、テスト 3 件、swiftinterface の差、作業の記録 `results/2026-11-29-macos-c-abi-stage0f-working-notes.md`、単体テストの監査表
- 基準: 企画の 0f の行、決定の文書の D-8・D-14、iOS の知見 8
- レビュアー: Claude と Codex（設定のモデル）の 2 者。どちらも読むだけで、テストもビルドも流していない
- 区分: A = 致命的になりうるもの（完了が届かない・2 回届く・main 以外で届く、公開の契約を破る、基準や比べの誤り） / B = 確かめの不足 / C = 記述

## 件数

| レビュアー | A | B | C |
|---|---|---|---|
| Claude | 0 | 2 | 2 |
| Codex | 2（どちらも致命的と判定） | 0 | 0 |

両者が確かめた観点: `runModal` に入る道は変わっていない（Dialog のソースは 0f で変わらず、main キューの block → 同期の `execute...` → `runModal()`）。`PasteCancellation` を `NSObject` でない Swift のクラスにしたので、iOS の知見 8（`isolated deinit` を持つ `NSObject` の部分クラスは `dealloc` の入口で止まる）に当たらない。`SharePickerPresenter` は `isolated deinit` を持たないので `dealloc` に検査が入らない（SIL）。公開 API の差は `-swift-version 6` と Clipboard の 4 つの宣言の `@Sendable` だけで、移行ガイドの一覧にある。監査表の分類は変わらず、Codex が独立に計算した `treeHash` は表と一致した。

## 指摘と扱い

| # | 区分 | 要旨 | 扱い |
|---|---|---|---|
| Codex A-1 | A（致命的） | main 以外で view の最後の参照が消えると、`isolated deinit` の取り消しが main actor に積まれて走るまでの間に、先に main に積まれていた provider の完了が `onPaste` を呼びうる。公開の契約「返した view の解放後は `onPaste` を呼ばない」を破る | **直した**（作業の記録 4.4）: view の寿命の終わりに、手放したスレッドの上で同期に閉じる `Sendable` なゲート（`PasteLifetimeGate`、`Atomic<Bool>`）を足し、view が持つ `PasteViewLifetime` の nonisolated の `deinit` で閉じてから取り消しを手放す。loader の `deliver` と `load` はゲートも確かめる。main を待つ同期の dispatch は使わない。main での解放は前と同じく戻る前に取り消す。本物の loader・coordinator と合成の provider で「取り消しの main への配送の前に provider の結果を積んでも `onPaste` は 0 回」のテスト（前の版では落ちる形）と、main で手放したときのテストを足した（6 章） |
| Codex A-2 | A（致命的。比べの誤り） | `isolated deinit` の back-deploy の境界は macOS 26 でなく 15.4。15.8.3 の VM も OS の道を通るので、「15 は back-deploy、26 は OS」の比べにならない | **直した**（作業の記録 4.3、8 章）: 境界を 15.4 に、15 の VM と 26 の VM はどちらも OS の道と書き直し、15.0〜15.3 の fallback は静的にだけ確かめた（実行していない）と書いた。15.0〜15.8.2 は確かめない範囲という企画と D-21 の方針のまま |
| Claude B-1 | B | 0f のコードはどこでもまだ動いていない（Swift 6 の `@objc` の入口の検査、`isolated deinit`） | VM で流す（親）。作業の記録 8 章 |
| Claude B-2 | B | 移行ガイドの「view を main 以外で手放してもよい」は言い過ぎ（`NSView` を main 以外で解放してよいことは確かめていない） | **直した**（5.1）: 「view は main で手放す。main 以外で手放してもライブラリの中で止まらず、`onPaste` も届かない」に |
| Claude C-1 | C | `ClipboardSystemCoordinator.cancelPaste` のコメントが「container view の `deinit` から呼ばれる」のまま | **直した**: `PasteCancellation` の `isolated deinit` から、main 以外ではその場でなく少し後に呼ばれ、その間はゲートで何も届かない、に |
| Claude C-2 | C | main 以外で手放したとき、取り消しが遅れる間に `onPaste` が届きうることが書かれていない | **直した**: A-1 の直しで届かなくなったので、`PasteCancellation` のコメントと作業の記録 4.3 の表に「遅れる間に届いた結果はゲートで止まる」と書いた |

Codex の A は 2 件とも直したので、このレビューは v1 で閉じる。直した後の形（4.4 のゲートと足したテスト、4.3 の記述）を Codex に短く確かめてもらった（v2。下の節）。

## 直した後の確かめ v2（Codex。A 1・B 1）

| # | 区分 | 要旨 | 扱い |
|---|---|---|---|
| A-1（残り） | A（Codex は致命的と判定） | loader がゲートを「開」と読んでから `onPaste` を呼ぶまでの間（結果を組み立てる間）に、別のスレッドで view が手放されると、手放した後に `onPaste` が届きうる。公開の契約「返した view の解放後は呼ばない」と合わない | **親の判断で致命的でないとし、狭めて契約を正しく書いた**（作業の記録 4.5）。ゲートの確かめを、結果を組み立てた後・`onPaste` の直前にも行う。残る窓はこの確かめと呼び出しの間だけ。完全に閉じるには確かめと `onPaste` を 1 つの lock の中で行う必要があり、利用者の callback を lock の中で呼ぶと止まる危険があるので採らない。窓が開くのは、view を main 以外で手放す（AppKit が支えない使い方）と、main がちょうど結果を届けている最中が重なったときだけ。公開の DocC と移行ガイドを「view を main で手放せば、その後 `onPaste` は呼ばれない。main 以外で手放したときは、手放すのと同時に届けている最中の 1 回が届きうる」に直した |
| B-1 | B | 競合のテストが固定の待ちに頼り、「結果の処理が取り消しより先」を確定していない | **直した**: loader に、結果を組み立てた後・最後の確かめの前に呼ぶテスト用の口（`beforeFinalGateCheckForTesting`、普段は `nil`）を足し、その中で別のスレッドで view の寿命を手放して待つ形にした。口の中でゲートが閉じたことと取り消しがまだ走っていないことを記録し、`onPaste` 0 回とその後の取り消しを確かめる。固定の待ちに頼らない |

v2 の直しの後の確かめ（この Mac ではビルドだけ）: 2 つの scheme を Xcode 26.6 と 26.3 で組み、エラー・警告 0。単体テストの監査表を読み直し、`treeHash` を取り直した（`review` は null）。ランナーの自己テスト 213 件、成功。

## 直した後の確かめ（この Mac ではビルドだけ）

- 2 つの scheme を Xcode 26.6 と 26.3 で clean・whole-module で組み、エラー・警告 0
- swiftinterface は `MacLibrary-after-0f.swiftinterface` と同じ（足した型は internal）
- SIL の実行時の検査の数は 58 のまま
- 単体テストの監査表を読み直し、`treeHash` を取り直した。`review` は null（ランナーの自己テスト 213 件、成功）
- テストは流していない（VM で流す）
