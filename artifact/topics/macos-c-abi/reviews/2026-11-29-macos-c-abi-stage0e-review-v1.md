# 段階 0e のレビュー v1

- 日付: 2026-11-29
- 対象: `git diff eaad0ddd 91cca1be`（0e のコミット `91cca1be`）。`MacLibrary` の Dialog・Notification・Share、pbxproj、ワークスペース、ビルドのスクリプトとランナー、テスト、swiftinterface（`results/swiftinterface/`）、作業の記録 `results/2026-11-29-macos-c-abi-stage0e-working-notes.md`
- 基準: 企画の 0e の行（と 4.1、0f の行）、決定の文書の D-8・D-14・D-22
- レビュアー: Claude と Codex（設定のモデル）の 2 者。どちらも読むだけで、テストもビルドも流していない
- 区分: A = 致命的になりうるもの（完了が届かない・2 回届く・main 以外で届く、データの消失、秘密の漏れ、基準や比べの誤り） / B = 確かめの不足 / C = 記述

## 件数

| レビュアー | A | B | C |
|---|---|---|---|
| Claude | 0 | 2 | 5 |
| Codex | 0 | 1 | 3 |

**A が 0 なので、0e のレビューは v1 で閉じる**（2026-11-29、親の判断。「A が致命的でなければレビューを閉じる」の決まり）。

両者が確かめた観点: `runModal` に入る道は変わっていない（main キューの block から同期の private helper に入り、そこで `runModal()`。D-8 の A のまま）。完了は main で 1 回（ヘルプのボタンの前からの複数回を除く）。`MainActor.assumeIsolated` の 3 か所は、AppKit が main で呼ぶ前提に立つ（外れれば止まる側に倒れる。picker の delegate は SDK に注釈が無い）。公開 API の差分は 0e の範囲に収まる。ランナーの監査の木からブリッジを外したのと、2 つの Clipboard の suite がブリッジを読まなくなったのは対応が取れている。

## 指摘と扱い

| # | 区分 | 要旨 | 扱い |
|---|---|---|---|
| Claude B-1 | B | 0e の後のコードを、どこでも一度も動かしていない（`assumeIsolated` の 3 か所、表示した後の Dialog とパネルの完了、Swift 5 では `@MainActor` の完了が main 以外で呼ばれても止まらない） | VM で比べを流している（親）。作業の記録 7.2 |
| Claude B-2 | B | `NotificationRepositoryImpl` の `[weak self]` で、一時の repository から完了が届かない（0e の前からの形） | **1b で扱う**。作業の記録 6 章に書いた |
| Claude C-1 | C | `alertShowHelp(_:)` の前のコメントが interface の事実（main actor と推論される）と合わない | **0f の始めに回したが、0e で入れた**（監査表のレビュー v3 の直しと同じ回。作業の記録 6.1）（作業の記録 6.1 の 1）。ソースを変えるので、単体テストの監査表のレビューの後に崩さないため |
| Claude C-2 | C | 企画 4.1 の「段階ごとに書き足す」と作業の記録の「設計書にまとめる」が食い違う。0e の行の利用者に見える変化に protocol の `Sendable` と `final` が無い | **直した**: 企画 4.1 の文を「設計書にまとめる」に、0e の行に protocol の `Sendable` と `MacDialogManager` の `final` を足した |
| Claude C-3 | C | `NotificationCategoryUseCases` が lock の中で `setCategories` を呼ぶ（再入できない） | **直した**: 移行ガイドの一覧（作業の記録 5.1）の `NotificationRepository` の行に「`setCategories` の中から use case を呼ばない」 |
| Claude C-4 | C | `MacDialogManager` の型のコメントが、D-8 で見込みとされた前提を言い切っている | **0f の始めに回したが、0e で入れた**（監査表のレビュー v3 の直しと同じ回。作業の記録 6.1）（6.1 の 2。1a-6 の記録を指す） |
| Claude C-5 | C | ビルドのスクリプトがブリッジを作らなくなったことが 5.1 に無い | **直した**: 5.1 に「2.0.0 の途中の版では Unity のブリッジを作らない」を足した |
| Codex B-1 | B | 不正なアイコンの設定の失敗が main で 1 回届くことを確かめるケースが無い | **0f の始めに回したが、0e で入れた**（監査表のレビュー v3 の直しと同じ回。作業の記録 6.1）（6.1 の 3） |
| Codex C-1 | C | DocC の「全経路で 1 回」がヘルプのボタンの例外と矛盾する | **0f の始めに回したが、0e で入れた**（監査表のレビュー v3 の直しと同じ回。作業の記録 6.1）（6.1 の 4） |
| Codex C-2 | C | 5.1 に、公開の実装クラス `NotificationRepositoryImpl` の 6 つの完了の変更と、プラグインのビルドの除外が無い | **直した**: 5.1 の `NotificationRepository` の行に `NotificationRepositoryImpl` を、新しい行にプラグインの除外を足した。5 章の表も同じに |
| Codex C-3 | C | 作業の記録の古い記述と数の誤り（use case の完了は 7 でなく 8、残りの欄の 75 件と `scripts/` の記述が古い） | **直した**: 8 に、6 章の 75 件の行を済んだ形に、7 章の表を「`scripts/` は 3.7 で変えた」に |

## 直したファイル

- `plans/2026-11-22-macos-c-abi-plan.md`（4.1 の文、0e の行の利用者に見える変化）
- `results/2026-11-29-macos-c-abi-stage0e-working-notes.md`（5 章の表、5.1、6 章、6.1、7 章）

このレビューの回ではソースとテストは変えなかった（単体テストの監査表をレビューに出していたため）。その後、監査表のレビュー v3 の B-1 でソースを直すことになり、回した 4 件（Claude C-1・C-4、Codex B-1・C-1）も同じ回に入れた（作業の記録 6.1、3.8.1）。
