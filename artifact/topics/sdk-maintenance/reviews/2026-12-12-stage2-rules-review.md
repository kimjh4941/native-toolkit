# 段階 2（規則を 1.15.0 の形に、L の運用）のレビュー

- 日付: 2026-12-12
- 対象: `agent-rules/`（common.md、ios.md・mac.md・windows.md、index.md、ワークフロー 9 本と実装結果の雛形）、`artifact/README.md` の「文書の残し方と畳み方」、`topics/repository-size/README.md`
- レビューした者と観点（観点が 2 つなので 2 本）:
  - サブエージェント: 規則に書いた事実が今のコード・スクリプトと合っているか（約 30 件を照合）
  - Codex（設定のモデル）: 規則どうしの食い違い、新しい機能が C ABI まで通るか、記録の運用で失われるものが無いか

## 指摘と扱い

| 出所 | 区分 | 指摘 | 扱い |
|---|---|---|---|
| Codex | A | 畳む前に、消す対象がコミット済みかを確かめていない | 直した: 手順 1・2（`git status --porcelain` が空、保存のコミットが共有のブランチにある）、消す変更は別のコミット |
| Codex | A | review-document の保存名に版が無く、write-manual は結果を上書きで直す | 直した: review-document・design-feature・research-feature に「同名があれば `-vN`」、write-manual は新しい版で直す |
| サブエージェント | A | `-o` と複数のモジュールは 4 つのビルドスクリプトすべてで拒まれる | 直した: C ABI のモジュールは別にもう 1 回組む |
| サブエージェント・Codex | A・B | Windows のビルドの例が静的ライブラリに `.dll` を期待し、NuGet の出力先も違う | 直した: `WindowsLibrary` は `.lib`、`WindowsLibraryCApi` は `.dll`、成功の行も分けた |
| サブエージェント | A | エラー番号の表は Android・iOS・macOS の 3 つ用。1 つの OS だけの機能や Windows の番号を足すと照合が落ちる | 直した: 表の範囲と、Windows・`Android.h` を足さないことを書いた。1 つの OS だけの機能の扱いは未決（K で決める、設計の段階で利用者に確かめる） |
| Codex・サブエージェント | B | 新しい機能は照合器への登録と、付録以外の章・表の更新が要る | 直した: 照合器の一覧（`HEADERS`・`FEATURE_OF` など）と「照合器の先頭の説明に挙がっているものをすべて更新する」、自己テスト |
| サブエージェント | B | 公開の仕組みの一覧が足りない（Android の C の関数・`ClassSpec`・CMake、iOS・macOS の module map と Public）、`.exp` はワイルドカード | 直した |
| サブエージェント | B | 「成功のとき NONE を返し、エラーの側の出力を残さない」は C ABI の約束と違う（NONE は受け付け） | 直した: ヘッダーの冒頭の約束（受け付け・ちょうど 1 回・拒否時の release・結果は NONE のときだけ）に替えた |
| サブエージェント | B | Windows の smoke の参照先が `windows.md`（記述が無い） | 直した: `test_windows.ps1` |
| サブエージェント | B | ios.md・mac.md の「E・N9」は違う項目 | 直した: 新しく N24 を立てた |
| サブエージェント | B | ios.md の通知の受け口の説明が事実と違う | 直した |
| サブエージェント | B | Android の C ABI の Gradle 名は `:ntk`、C ABI のテストの入口が書かれていない | 直した |
| Codex | B | 版を決めても、反映と一致を確かめる項目が無い | 直した: 実装タスク・実装結果（決定値と実測値）・レビュー |
| Codex | B | 参照を完全なパスだけで探すと取りこぼす。後で直す参照の記録が無い | 直した: ファイル名・相対リンク・省略の書き方でも探す。「後で直す参照」の表 |
| Codex | B | index と詳細の残すものが食い違う。最終版の単位が曖昧 | 直した: 優先順位つきの一覧、最後の回のレビューを残す |
| Codex | B | K を待つという前の決定と食い違う | 規則はそのまま（最終版が残るので K を待たない、と利用者と確かめた後の形）。前の決定の記録に見直しを書き足した |
| Codex | B | 課題が分からないと探せない | 直した: `artifact/README.md` に「畳んだ記録の一覧」、全コミットに `git grep` する手順 |
| Codex | B | repository-size に履歴の書き換えの案が残る | 直した: 撤回と書いた |
| Codex | B | implement-sample-app の Windows が WinAppDriver のまま | 直した: FlaUI + MSTest、`windows.md` に従う |
| サブエージェント | C | `<os>` が scripts では `mac`、テストの名前、Android の `ClipboardBridge` の名前、Swift の例は iOS、N1 の記述、MFC の残り | 直した |
| サブエージェント | C | smoke に device-testing.md の参照が無い | 直した |
| Codex | C | index のワークフローの一覧に design-feature が無い | 直した |

## 判断

残った A は無い。直した内容のうち事実に関わるもの（ファイル・関数・設定の名前）は、直したときに実物で確かめた。A が残っていないので、2 回目のレビューは回さずに閉じる。1 つの OS だけに機能を足すときの照合の扱いは未決として、K で決める。
