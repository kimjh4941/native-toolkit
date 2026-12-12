# ツールチェーン移行管理

最終更新: 2026-12-06

> **2026-12-06 の今の状態（この節が正。下の本文は当時の記録）:**
>
> | 対象 | 状態 | どこで済んだか |
> |---|---|---|
> | Android（Kotlin 2.4.20、AGP 9.3.1、compileSdk 36） | 完了 | `android-c-abi` の段階 0f〜0h |
> | iOS（Swift 6、strict concurrency complete、警告 0） | 完了 | `ios-c-abi` の段階 0e・0f |
> | macOS（同上。UI テストのターゲットだけ Swift 5） | 完了 | `macos-c-abi` の段階 0e・0f |
> | Bridge callback actor-boundary（6 章） | 対象が無くなった | Unity の Bridge は 2.0.0 で全 OS から消えた |
> | Windows の C++ 標準 | 完了（C++20。2 章の表の「C++17」は古い） | `windows-architecture` の D-2・段階 1 |
> | Windows の Toolset・SDK の移行先（今は v143、`WindowsTargetPlatformVersion` 10.0） | **未決定** | 7 章。`sdk-maintenance` の項目 I で決める |
> | baseline の仕組み（`artifact/baselines/`、`scripts/check_baseline.sh`、8 章の 7〜10） | **作っていない**。Apple の 2 OS は警告 0 にしたので固定する診断が無い | Windows の移行先を決めるときに、要るかを決め直す |
>
> 残りは Windows の 2 行だけ。8 章の 1・2・8〜11（Swift 6 の手順）は、上の C ABI の課題で別の形で済んだので行わない。

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) | 管理の文書（もとの 1〜9 章: 目的、トピック一覧、管理方針、baseline の運用、ディレクトリ、DoD、Android / Windows の扱い、着手順、企画書に書くこと）と、README の頭にあった 2026-11-22・12-06 の追記 |

## 章の行き先

2026-12-12 に、この README の章を `plans/` のファイルへ移した（`topic-document-size`）。章の番号と中身は変えていないので、ほかの文書の「migration の README 7 章」のような参照は、下の表の行き先の同じ番号で引ける。この README には今の状態と文書の一覧だけを置く。

| README の章 | 今の場所 |
|---|---|
| 1. 目的 | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 2. トピック一覧 | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 3. 管理方針 | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 4. baseline 運用 | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 5. ディレクトリと命名 | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 6. 移行タスクの DoD | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 7. Android / Windows の扱い | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 8. 推奨する着手順 | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 9. 企画書に書くべき内容（各トピック共通） | [plans/2026-09-19-migration-management.md](plans/2026-09-19-migration-management.md) |
| 10. 関連 | この README の「関連」 |

## 関連（もとの 10 章）

- Clipboard 設計 v4: `artifact/ios/clipboard/designs/2026-08-02-ios-clipboard-design-v4.md`（I-10 が現行定義のまま）
- Clipboard 実装結果 v4: `artifact/ios/clipboard/results/2026-08-08-ios-clipboard-implementation-feature-result-v4.md`（**「Clipboard 由来 0 件」の記載は誤り。4.2 参照**）
- Clipboard レビュー v4: `artifact/ios/clipboard/reviews/2026-08-08-ios-clipboard-implementation-feature-review-v4.md`（分離方針の合意）
- [Swift 6 Migration Guide](https://www.swift.org/migration/documentation/migrationguide/)
