引数: $ARGUMENTS

## 対応 OS バージョン

- Android 12 以降
- iOS 18 以降
- Windows 11 以降
- macOS 15 以降

以下の手順を実行してください。

1. `$ARGUMENTS` を解析する（最小限）
   - `lang=ja` または指定なしは出力言語を日本語として扱う
   - `lang=en` が明示的にあれば英語

2. インタラクティブ入力でパラメータを確定する（必須）
   - ダイアログで「実装対象の設計書ファイルを指定してください」と促す
   - 入力がない場合は `artifact/*/<feature>/designs/` 配下の `*-design*.md` を探索し、同一ドキュメントの改訂版（`-v2`, `-v3` など）がある場合は最も大きいバージョンのみを候補として提示する
   - バージョンサフィックスがないファイルは `v1` とみなし、`vN` が存在する場合は `vN` を優先する
   - ダイアログで「対象OSを選択してください」と促す（ラジオボタン: Android / iOS / macOS / Windows）

3. 設計書を読み込み、実装前提を固定する（必須）
   - 設計書から次を抽出する:
     - スコープ（in / out）
     - サブ機能別詳細設計
     - API 設計（公開 / 内部）
     - 同期・非同期レイヤー対応表
     - ドメインエラー一覧（全ケース）
     - エラーの対応表（型付きエラーと C ABI のエラー番号）
     - テスト設計
     - 実装タスク分解（依存関係付き）
     - Definition of Done
   - 設計書に不足がある場合は「不足前提」を明記し、勝手に要件追加しない

4. 実装制約を固定する（必須）
   - `agent-rules/coding-rules/common.md` を読み込み、共通実装方針を固定する
   - 対象OSの個別ルールファイル（`agent-rules/coding-rules/<os>.md`）を読み込み、実装制約を固定する
   - ドメインエラーの全ケース一覧とネイティブ API の型付きエラーと C ABI のエラー番号（`NTK_<機能>_ERROR_*`）の対応表を、実装・C ABI の受け口・テストへ反映する
   - `common.md`「システム API に合わせた同期・非同期設計」と設計書の対応表を固定し、Repository / UseCase / private helper を不必要に非同期化しない
   - Manager の公開 API 規約による薄い async wrapper と、実際のシステム API / 下位層の実行方式を区別する

5. 変更対象を確定する（必須）
   - 設計書にある変更対象ファイル群を実在パスで確認する
   - 新規作成 / 既存変更 / 非変更を分類する
   - 依存関係の順で実装順序を確定する（基盤 -> 機能 -> C ABI -> テスト -> ドキュメント）

6. 実装を行う（必須）
   - 設計書に沿ってファイルを作成・更新する
   - サブ機能単位で段階的に実装する
   - 公開APIのスレッド契約、メモリ契約、エラー契約をコードへ反映する
   - 設計書の同期・非同期レイヤー対応表どおりにシグネチャと actor isolation を実装する
   - システム API と異なる方式へ変換する箇所は薄い adapter に限定し、変換理由をコードコメントまたは実装結果へ記録する
   - 既存API互換性を維持し、破壊的変更は明示承認なしで行わない

7. テストを実装・更新する（必須）
   - 設計書のテスト設計に従い、単体・統合・手動確認項目を反映する
   - ドメインエラー全ケースについて、ネイティブ API が型付きのエラーで返すことと、C ABI がそのエラーを対応表どおりの番号で返すことを検証する
   - C ABI の関数がヘッダーの冒頭の約束どおりに振る舞うこと（completion を取る関数の `NONE` は受け付けで callback はちょうど 1 回、`NONE` 以外は拒否で callback は来ず release は呼び出しの中で済む、結果の値は `NONE` のときだけ NULL でない）を検証する
   - 同期 API は同期完了と不要な callback / task 化がないことを確認する
   - 非同期 API は完了 thread / actor、exactly-once、キャンセル、キャンセルと完了の競合、リソース解放を検証する

8. ビルド・テストを実行する（必須）
   - 対象OSモジュールのビルドを実行する
   - **Android / iOS / macOS / Windows の場合は、通常ビルドに加え成果物生成スクリプト（`scripts/`）を必ず実行し、成果物が問題なく生成できることを確認する**
     - Android: `./scripts/android/build_android_library_aar.sh -b release -m <module> -v <version> -o /tmp/<module>-verify.aar`
       - 成功確認: `[done] Created /tmp/<module>-verify.aar`
     - iOS: `./scripts/ios/build_ios_library_xcframework.sh -c release -m <module> -v <version> -o /tmp/<module>-verify.xcframework`
       - 成功確認: `** ARCHIVE SUCCEEDED **` と `[done] ... Created ...xcframework`
     - macOS: `./scripts/mac/build_mac_library_xcframework.sh -c release -m <module> -v <version> -o /tmp/<module>-verify.xcframework --minimum-macos 15.0`
       - 成功確認: `** ARCHIVE SUCCEEDED **` と `[done] ... Created ...xcframework`
     - Windows: `powershell -File scripts\windows\build_windows_library_dll.ps1 -c release -m <module> -v <version> -o "$env:TEMP\<module>-verify.<ext>"`（`<ext>` は C++ API の `WindowsLibrary` が `.lib`、C ABI の `WindowsLibraryCApi` が `.dll`）
       - 成功確認: 終了コード 0 と `[done] [<module>] Created ...` の行（C ABI は `.dll` と import library の `.lib` の両方）
       - NuGet パッケージまで検証する場合は `-Package` を付ける（`nuget` が PATH 必須）
     - `-o` は 1 つのモジュールのときだけ使える。C ABI に触れた場合は、C ABI のモジュール（`android_library_capi`・`IosLibraryCApi`・`MacLibraryCApi`・`WindowsLibraryCApi`）も同じ形でもう 1 回組む
     - 失敗した場合はビルドログの `error:` / `[ERROR]` 行を特定し、原因を修正してから再実行する
   - C ABI に触れた場合は、照合器 `python3 scripts/<os>/check_c_abi_contract_<os>.py` と smoke（`common.md`「機能を足すときに C ABI で要るもの」の smoke。`<os>` は `android`・`ios`・`mac`・`windows`）を通す
   - **`dist/<toolkit-version>/` に配置するファイルのファイル名は、そのOSライブラリの実際のバージョンと一致させる**
     - OS ごとにライブラリバージョンは異なってよい（例: `dist/1.3.0/android/android-native-toolkit-1.1.0.aar`）
     - ビルドスクリプトの `-v <version>` には OS ライブラリの実際のバージョンを指定する
   - ほかの人のコードが新しくバイナリに入るときは、`THIRD-PARTY-NOTICES.txt` にその名前・出どころ・ライセンスを足す（名前で指すだけの依存は、POM と nuspec に出るので要らない）
   - 追加・更新したテストを実行し、失敗時は原因を修正する
     - **入口は `scripts/common/test_feature.py`**。`plan --changed` で、変えたファイルから流すもの（OS・機能・配布の確かめ）を見て、`run` に端末を渡して流す。単体・C ABI・UI を、その機能と共通のものだけまとめて流す（決まりは `scripts/README.md`「The tests of one feature」）
     - 新しいテストのクラスは、名前に機能の名を 1 つだけ入れる（`ShareRequestTests` など）。入れないと共通になり、どの機能の実行でも流れる。Android・iOS・macOS の UI テストのクラスは、その OS のランナーの一覧にも足す（足さないと、端末に触れる前に止まる）
     - 全件を流すのは、リリースの前と、基準を取り直すとき。テストをわざと消した・改名したときは、基準を取り直す
     - 手で 1 つだけ流すときは次を使う
     - Android: `android/` で `./gradlew :<module>:testDebugUnitTest`（または対象テストタスク。AGP 9 は単体テストを debug にだけ作る）。Gradle のルートは `android/` で、サンプルのモジュールは `:app`、C ABI は `:ntk`（`android_library_capi`）と `:android_library_capi_test`
     - iOS: `xcodebuild test -scheme <scheme> -destination <destination>`（実機は `agent-rules/device-testing.md` の許可を得る）
     - macOS: `scripts/mac/test_mac.sh --where vm|vm26`（資格のある VM。この Mac では UI テストを流さず、単体テストも `agent-rules/device-testing.md` の区分と許可に従う）
     - Windows: MSBuild でテストプロジェクトをビルド後、`vstest.console.exe <TestProject>\x64\Debug\<TestProject>.dll`（CppUnitTest）を実行し、全ケース passed を確認する
   - C ABI に触れた場合は、C ABI のテストも流す（`common.md`「機能を足すときに C ABI で要るもの」の C ABI のテスト。端末・VM・実機を使うものは `agent-rules/device-testing.md` に従う）
   - 実機依存で自動化できない項目は「手動確認が必要」と明記する

9. 実装結果を検証する（必須）
   - 設計書の Definition of Done に対して達成状況をチェックする
   - 変更ファイル一覧と、設計差分（計画通り/差分あり）を整理する
   - 同期・非同期レイヤー対応表と実装シグネチャ / actor isolation / キャンセル契約を照合し、各操作の一致状況を報告する
   - 設計差分が発生した場合は理由と影響範囲を明記する

10. 実行確認を行う

- 実装はそのまま実施し、実装完了後にのみ本確認を行う（実装前の事前確認はしない）
- ユーザーに次を確認する: 「この実装結果を採用して、次工程へ進めますか？」
- 選択肢:
  - 実行する: この実装結果を採用して review-implementation-feature の工程へ進む
  - 修正する: 指摘内容を反映して再実装
  - キャンセル: ここまでの修正差分は保持したまま、終了

11. 完了結果ファイルを保存する（必須）

- ステップ10の確認を提示した直後に、今回の実装結果をファイルへ保存する
- 保存先は `artifact/<os>/<feature>/results/` とし、必要に応じてディレクトリを作成する
- ファイル名は `YYYY-MM-DD-<os>-<feature>-implementation-feature-result-vN.md` を基本とする
- 同名が存在する場合は `vN` をインクリメントし、既存ファイルを上書きしない
- 記載内容は `agent-rules/workflows/implement-feature/IMPLEMENT_RESULT_TEMPLATE.md` に従う
- 最低限、以下を必ず含める:
  - 実装サマリー（設計書由来 / 実装時追加判断の分離）
  - ビルド結果（実行コマンド、成功/失敗）
  - テスト結果（実行項目、件数、失敗有無、未実施理由）
  - DoD達成状況
  - ステップ10の提示文と選択肢

12. 出力ルール

- 設計書由来の実装内容と、実装時の追加判断を明確に分離する
- 変更対象ファイルは可能な限り具体パスで示す
- ドメインエラー一覧とネイティブ API の型付きエラーと C ABI のエラー番号（`NTK_<機能>_ERROR_*`）の対応表の実装反映状況を必ず報告する
- 同期・非同期レイヤー対応表との一致状況を必ず報告し、差分がある場合は理由と影響を明記する
- テスト結果は「実行したテスト」「失敗有無」「未実施理由」を明記する
- 不確実な事項は断定せず、要検証として明記する
- 文章は簡潔に、箇条書き中心で書く
- 絵文字は使用しない


## 変異の作り方（必須）

検査を追加したら壊して確認する。そのとき、**前回のレビュー指摘をそのまま戻す変異だけを作らない**。
それでは指摘された形しか塞げない。

| 作る変異 | 例 |
|---|---|
| **間接参照を 1 つ挟む** | 値を返す computed property / ヘルパーを足し、それ経由で読む |
| **名前を変える** | 検査がリテラルに依存していないか |
| **順序を入れ替える** | 2 つの値を別々に読む検査が、対にならない組を受理しないか |
| **主題を空にする** | 対象ファイルの中身を全部消しても検査が通らないか（空回り防止） |

**契約は保ったまま、実装の形だけを変えること。** 契約を壊す変異は「落ちて当然」であり、
検査の強さを測れない。
