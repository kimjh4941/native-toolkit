# Windows ライブラリの構成再編と C++ API / C ABI 分離 — DoD（9 章）

- 2026-12-12 に README から移した（`topic-document-size`、`sdk-maintenance` の段階 3）。中身と章の番号は変えていない。今の状態は [README](../README.md)
- 本文の `results/…`・`reviews/…` などの相対のパスは、トピックのフォルダー（`artifact/topics/<topic>/`）から見たもの

## 9. DoD

- [ ] D-1 〜 D-10 を決める
- [ ] チケットを割り当てる
- [x] 段階 0a のスパイクで、FlaUI と computer use の分担を確定する（`results/2026-09-19-windows-architecture-stage0a-spike-result.md`）
- [x] UI テストと C++ API の設計書を書いた（C ABI の設計書は段階 5 の前に書く）
- [x] C++ API の設計書が別のモデルのレビューを通っている（`reviews/` に 2 ラウンド分を記録。C ABI の設計書は段階 5）
- [x] Clipboard / Notification / Dialog のすべてに UI テストがある（`results/2026-09-19-windows-architecture-stage0c-result.md`）
- [x] 段階 0d で、今のコードで全件通ることを確かめ、結果を記録する（`results/2026-09-19-windows-architecture-stage0d-result.md`、`scripts/windows/baselines/test_windows.baseline.json`）
- [ ] 段階 1 〜 6 を終え、段階ごとに 3 つの層（ユニットテスト、UI テスト、computer use）の結果が記録と変わらないことを確認する
- [x] `WindowsLibrary` に MFC / COM への依存が無い（`results/2026-09-19-windows-architecture-stage1-result.md`）
- [x] `WindowsLibrary` の公開ヘッダーに C ABI（`extern "C"`）が無い（段階 5 T-12）
- [x] 47 関数すべてを `WindowsLibraryCApi` から公開している（47 操作を含む 105 関数。機械照合）
- [x] `UnityWindowsPlugin` がリポジトリに残っていない（プロジェクト、ソリューション、スクリプト、README、ルール）
- [x] NuGet パッケージに全機能の公開ヘッダーが入っている（`NativeToolkit` に C++ API の 6 つ、`NativeToolkit.CApi` に C ABI の 4 つ。段階 6）
- [x] `WindowsLibraryExample` が C++ API だけを使っている（段階 4）
- [ ] 段階 7 の CI が develop で動いている
