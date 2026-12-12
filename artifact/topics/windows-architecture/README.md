# Windows ライブラリの構成再編と C++ API / C ABI 分離

- 状態: **進行中**。段階 0〜6 と、その後に見つかった 4 件の対処は済み、製品 1.12.0（Windows のライブラリ 2.0.0）でリリースした（2026-10-03、タグ `1.12.0` = main の `dd327122`）。公開の入口は今の C++ API の形のままと決めた（2026-12-08）
- 記録日: 2026-09-19
- 分類: 横断課題（アーキテクチャ）。機能追加ではない
- 対象: `windows/WindowsLibrary`、`windows/UnityWindowsPlugin`（`windows/WindowsLibraryCApi` に置き換える）、`windows/WindowsLibraryTest`、`windows/WindowsLibraryExample`、`scripts/windows/build_windows_library_dll.ps1`、NuGet パッケージ `NativeToolkit`
- チケット: 未採番
- 関連: `artifact/topics/migration/README.md` の `windows-toolchain-migration`（重複あり。未決事項 D-1）

## 要約

Windows のライブラリの構成を直し、C++ API（`WindowsLibrary`）と汎用の C ABI（`WindowsLibraryCApi`）に分けた。Unity 専用だった `UnityWindowsPlugin` を `WindowsLibraryCApi` に置き換えた。

## 次にすること

残りは 3 つ（もとの 5.3 の 1・2・4。詳しくは [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) の 5.3）。どれも `sdk-maintenance` の項目 F・I で扱う。

1. パッケージ化しないアプリの通知の活性化を、自動テストにする（Windows の機械が要る）
2. 段階 7（CI）
3. API リファレンス（Doxygen）を C++ の API と C ABI に分け、LaTeX の出力を止める（Mac でできる）

## 文書

| 文書 | 中身 |
|---|---|
| [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) | 企画（もとの 1〜7 章） |
| [plans/2026-09-19-windows-architecture-decisions.md](plans/2026-09-19-windows-architecture-decisions.md) | 未決事項（もとの 8 章。D-x の決定） |
| [plans/2026-09-19-windows-architecture-dod.md](plans/2026-09-19-windows-architecture-dod.md) | DoD（もとの 9 章） |
| `designs/` | C++ API・C ABI・UI テストなどの設計書 |
| `results/` | 段階ごとの結果と、見つけたことの記録（`probes/` は確かめに使った小さなプログラム） |
| `reviews/` | 設計・実装のレビュー |

## 章の行き先

2026-12-12 に、この README の章を `plans/` のファイルへ移した（`topic-document-size`）。章の番号と中身は変えていないので、ほかの文書の「README の 8.1」「README D-16」のような参照は、下の表の行き先の同じ番号で引ける。この README には状態・要約・次にすること・文書・関連だけを置き、段階の経過は書き足さない（`artifact/README.md`「README に書くもの」）。

| README の章 | 今の場所 |
|---|---|
| 1. 何が問題か | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 2. なぜ今やるか | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 3. 目標の構成 | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 4. C++ API の方針 | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 5. 段階 | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 6. 段階ごとに壊れる場所 | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 7. 検証方法 | [plans/2026-09-19-windows-architecture-plan.md](plans/2026-09-19-windows-architecture-plan.md) |
| 8. 未決事項 | [plans/2026-09-19-windows-architecture-decisions.md](plans/2026-09-19-windows-architecture-decisions.md) |
| 9. DoD | [plans/2026-09-19-windows-architecture-dod.md](plans/2026-09-19-windows-architecture-dod.md) |
| 10. 関連 | この README の「関連」 |

## 関連（もとの 10 章）

- `artifact/topics/migration/README.md` §2・§7（Windows で決めること: C++ 標準、PlatformToolset、`WindowsTargetPlatformVersion`、サポートする OS）
- `agent-rules/coding-rules/windows.md`
- `artifact/topics/bridge-testing/README.md`（ブリッジ層のテストの穴。段階 5 で `WindowsLibraryCApi` のテストを作るときに参照する）
