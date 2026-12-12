# 機能を足す前の整備 — 項目（A〜L、N1〜）

- 2026-12-12 に README から移した（段階 3）。中身は変えていない。ただし、1 階層深くなったので相対リンクに `../` を 1 つずつ足し、行番号で README を指していた N16 の参照を移した先に直した。今の状態と順番は [README](../README.md)
- 項目を足すときは、このファイルに足す（README には足さない）

## 整備の項目（2026-12-06 の棚卸し）

| # | 項目 | 元の記録 | どこで行うか |
|---|---|---|---|
| A | 記録が今と合っていない: `manual-integrity`（1.15.0 では `verify_manual.sh` の 8 項目がすべて 0 なのに「一部対応」のまま）、`migration`（Apple の 2 OS は閉じた。残りは Windows のツールチェーンだけ）、`artifact/README.md` のトピック一覧（1 行が数千文字） | 各 README | Mac |
| B | 規則が 1.x の形のまま: `common.md` のエラーの流れ（`Manager → (Bool, String?) → Bridge`）、`implement-feature` の `isSuccess == true` の検査。2.0.0 の Swift / Kotlin の API（型付きのエラー）と C ABI に合わない | macOS の終わりの記録 3 章の 28 | Mac |
| C | 大きいトピックの README（ios-c-abi 164 KB、android-c-abi 108 KB、windows-architecture 49 KB、migration 35 KB）が一度に読めない | [topic-document-size](../../topic-document-size/README.md) | Mac |
| D | 終わりの記録に残した未決の項目（iOS 19、macOS 30、Android 2）。利用者の決定が要るもの・直すもの・閉じるものに分けていない | 終わりの記録 3 章、android-c-abi 5 章 | Mac |
| E | 公開面の文書の食い違いと漏れ: `PasteButtonFactory` の DocC が事実と違う、`update`・`registerCategory` などの DocC、移行の手引きの「利用者がすること」、MM-1 の注。Android の雛形の TODO の残骸（`strings.xml`、`fragment_native_dialog.xml`、サンプルの `data_extraction_rules.xml`） | macOS の終わりの記録 3 章の 5・10・18、ほか | Mac（直すと dist が変わるので次の版で） |
| F | Windows の API リファレンス（Doxygen）を C++ の API と C ABI に分ける。LaTeX の出力を止める | [windows-architecture](../../windows-architecture/README.md) 5.3 の 4 | Mac（doxygen は入っている） |
| G | 変えた機能のテストだけを流す口（Android・Windows、iOS / macOS の単体と C ABI） | [feature-scoped-testing](../../feature-scoped-testing/README.md) | Mac（Windows の分は Windows） |
| H | Windows の C ABI をサニタイザー（MSVC の ASan）で流したことが無い。全 OS で Windows だけ | [memory-sanitizers](../../memory-sanitizers/README.md)（優先度 高） | Windows の機械 |
| I | Windows の残り: 通知の活性化の自動テスト、段階 7（CI）、ツールチェーンの移行先（公開の入口は 2026-12-08 に今の C++ API の形のままと決まった。`6140ab1d`） | windows-architecture 5.3 の 1〜3、migration 7 章 | Windows の機械 |
| J | 配布の形: 機能ごとの成果物、`dist/`・`docs/` を版ごとにコミットする運用 | [feature-split-distribution](../../feature-split-distribution/README.md)、[repository-size](../../repository-size/README.md) | Mac（測ってから決める） |
| K | マニュアルを専用の Web ページにする（利用者の計画、2026-12-12）。仕様の正本を 3 つの層に分ける: API リファレンスはヘッダーと各言語の doc コメントから生成、機能ごとの振る舞い（OS の差・権限・制限・エラーの意味・スレッドと寿命）は Web の源の中の「仕様」のページ、使い方はガイドのページ。宣言の正本を C ABI の設計書の付録 A からヘッダーに移す。決めること: 版（`manual/<版>/` の写しをやめ、タグから生成するか）、言語（英語を正本にするか）、源の置き場所と公開先。画像は撮り直す前に要る画像の一覧を作る（段階 4 の決定。1.15.0 の画像は撮り直さない）。決まったこと（2026-12-12、利用者。3 つとも推奨のとおり）: 版は源を 1 つ（版の無い `manual/`、main が最新）にし過去の版はタグから組む。Web は 1.15.0 から出し、それより前はタグの中の Markdown へ案内する。今の 16 版のフォルダーは消さない（外すかは J）。言語は英語が正本、日本語・韓国語は使い方のガイドだけの翻訳（見出し・コード・アンカーの対応を機械で照らす）、仕様のページと API リファレンスは英語だけ。置き場所は同じリポジトリ、GitHub Actions で組んで GitHub Pages に出す。API リファレンスも Actions で組んで同じサイトに載せ、サイトができたら `docs/<版>/` のコミットをやめる。道具は Astro Starlight（2026-12-12 に決めた。段階 0 で確定、次点は Docusaurus）。トピックは [manual-website](../../manual-website/README.md) | 今の `manual/`、各 C ABI の設計書の第 2 部の付録 A、`check_c_abi_contract_*`、[repository-size](../../repository-size/README.md) | Mac |
| L | artifact が増え続ける（作業の多い月は約 100 ファイル・3 MB。設計書 77 本のうち約 38 本が古い版、レビュー 212 本は文書として 89 本、作業メモは 1 本で最大 466 KB、コードの写しが swift 79・swiftinterface 27・diff 25）。作業中は今の `-vN` と回ごとのレビューのままにする（上書きにすると、コミットの間の改訂が失われる）。完了したら畳む: 最終版・README・終わりの記録・照合器が読むファイル（設計書の付録 5 本、swiftinterface 2 本）は残し、古い版・回ごとのレビュー・作業メモを消す。終わりの記録に「畳んだ記録」として、消したパスの一覧と消す直前のコミットを書き、参照の切れを機械で調べる。作業メモ・生のログは判断の根拠の行を results に引用し、残りは残さない。コードの写しは、コミットにある状態のものだけをやめる（spike のコードは残す）。前提: squash・rebase のマージを止め（N6）、履歴を書き換えない（repository-size の最後の手段を外す）。agent の探し方（今のツリー → 終わりの記録の「畳んだ記録」→ `git grep <語> <コミット> -- <パス>`）を規則に書く。その先の形（2026-12-12、利用者と決めた）: K の後、照合器が artifact の設計書・企画・swiftinterface を読まなくなり（宣言の正本をヘッダーに、比べる先を前の版に。N3）、規則・サンプルのコメント・ほかのトピックが完了した課題を指さなくなったら、完了した課題はフォルダーごと消し、`artifact/README.md` の「畳んだ記録の一覧」の行（タグと終わりの記録のパス）だけを残す。消す前に、決定の要点を仕様のページに移し、指している所を直す | `agent-rules/workflows/` の design-feature・review-document・implement-feature ほか、[artifact/README.md](../../../README.md)、`agent-rules/index.md` | Mac |

## 新しく見つけた項目（2026-12-06 の調査）

上の A〜J とは別に、記録に無かったものを 3 つの観点（公開面、ビルド・リリース・配布、コード・テスト・セキュリティ）で調べた（読むだけ。重い指摘はこちらでも確かめた）。順番の表にどう組み込むかは未定。優先度は「後から直すほど高くつくか」「利用者のアプリに害が及ぶか」で付けた。

| # | 優先度 | 項目 | 根拠 | 大きさ |
|---|---|---|---|---|
| N1 | 高 | Windows の C ABI だけエラーの番号が共通の表と違う（例: `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` が Windows 16・他 3、Dialog の `CANCELED` が 2 と 6）。番号表の照合（`check_error_numbers`）は Android・iOS・macOS の照合器しか呼ばない（macOS は iOS の照合器の仕組みを使う。2026-12-12 に直した） | `windows/WindowsLibraryCApi/include/NativeToolkitC/Clipboard.h:51-62`、`Notification.h:40,46`、`Dialog.h:28` | 中〜大（直すなら Windows の C ABI の破壊的変更） |
| N2 | 高 | Android の C ABI だけ、古い大きさ（小さい `struct_size`）の構造体を `INVALID_PARAMETER` で拒む。Windows・iOS は足りない欄を 0 にして受ける。構造体に欄を足す前に直さないと、古いヘッダーで組んだ利用者が Android だけで壊れる | `android/android_library_capi/src/main/cpp/src/Common/StructSize.h:35`、`StructSizeTest.cpp:48` | 小 |
| N3 | 高 | 前の版と公開面を比べる仕組みが無い（C ABI の記号・列挙の値・構造体の並び、Swift の api-digester、Kotlin の binary-compatibility-validator）。版の方針（製品の版と OS ごとの版の関係、SemVer、C ABI で何が破壊的か）も利用者向けに書かれていない | `check_c_abi_contract_*` は設計書と、Swift は課題の途中で凍結した `swiftinterface` と比べるだけ。版の記述は `windows.md:163` の 1 行 | 中 |
| N4 | 高 | Release でもログがすべて出る（Android の Kotlin 572・C++ 288 か所、Windows の `OutputDebugStringW` 282 か所。抑える仕組みが無い）。`windows.md` に秘密の値を伏せる規則が無く、Alert の本文と通知の title を出している | `Log.h:7-9`、`windows/WindowsLibrary/src/Common/common.cpp:5-10`、`WindowsDialogWin32.h:70`、`WindowsNotificationManager.cpp:563` | 中 |
| N5 | 高 | 機能を足す手順（design-feature・implement-feature）に C ABI の工程（ヘッダー・番号表・`.def`・Doxygen・版の判断）が無く、Bridge の工程が残る。照合器の正本が閉じた課題の日付付きの設計書に決め打ち | `design-feature/workflow.md` 56・62・133 行、`implement-feature/workflow.md` 38・45 行、`check_c_abi_contract_android.py:64` ほか | 中（B と合わせて行う） |
| N6 | 高 | 公開リポジトリなのに secret scanning・push protection・private vulnerability reporting が無効。squash と rebase のマージを許している（手順は `--merge` だけに頼る）。`develop` が保護されていない | `gh api repos/...` の値 | 小（GitHub の設定。利用者が行うか許可する） |
| N7 | 中 | Kotlin の公開面に境界が無い（explicit API mode が無く、application・domain・data の 100 を超える宣言が public）。C ABI が Manager でない内部の型（`MainPoster` など）を直に import（`common.md:72` に反する）。application 層が `android.*` に依存（`common.md:93` に反する。3 ファイル） | `android/android_library/build.gradle.kts`、`notification/application/...` | 中 |
| N8 | 中 | Kotlin のエラーの約束が機能ごとにばらばら。Notification は権限が無いと黙って成功で返る（C ABI の側は `PERMISSION_DENIED` を返す） | `NotificationDispatchUseCases.kt:15`、`NotificationBridge.kt:129-145` | 中〜大 |
| N9 | 中 | 非推奨の方針（印を付ける基準・残す期間・消す版）が無い。1.x 形の API に macOS は印 16、iOS・Android は 0 | `IosDialogManager.swift`、`IosClipboardManager.swift` | 小〜中 |
| N10 | 中 | 配布物の完全性とライセンス: タグは軽量で保護も無い、SHA256 の一覧・SBOM が無い。AAR・nupkg・xcframework に LICENSE が無く（Apache-2.0 の 4(a)）、nuspec に `<license>` が無い | `release/workflow.md` ステップ 7、`scripts/nuget/.../NativeToolkit.CApi.nuspec` | 小〜中 |
| N11 | 中 | 静的解析と「警告をエラーに」がまばら（Windows の `WindowsLibrary` は `/W3`、`WindowsLibraryCApi` は `/W4` だが `/WX` 無し。Kotlin の lint・detekt 無し。Swift の warnings-as-errors 無し） | `WindowsLibrary.vcxproj:109` ほか | 中 |
| N12 | 中 | デバッグシンボル（dSYM・PDB・strip 前の `.so`）を残していない。利用者のクラッシュを読み解けない | `dist/1.15.0`、3 つのビルドスクリプト | 中 |
| N13 | 中 | Android の C ABI のヘッダーで関数ごとの説明があるのは 37 / 155（iOS・macOS は全部）。返すエラーを関数ごとに書くのは Windows だけ。`android.md` に規則が無い | `android_library_capi` の公開ヘッダー | 小〜中 |
| N14 | 中 | リリースのチェックに `check_c_abi_contract_*`・`check_cpp_api_contract.py`・`scripts/<os>/tests/` が入っていない（CI が無いので、リリースが唯一の関門） | `release/workflow.md` ステップ 3 | 小 |
| N15 | 中 | Gradle の供給網: 依存の検証（`verification-metadata.xml`）とロックが無い。wrapper に `distributionSha256Sum` が無い | `android/gradle/wrapper/gradle-wrapper.properties` | 小〜中 |
| N16 | 中 | D-17 で「別のトピック」とした公開のレジストリ（Maven Central・SwiftPM・CocoaPods・NuGet）のトピックが作られていない。NuGet の ID は未登録 | `android-c-abi/plans/2026-10-03-android-c-abi-decisions.md:101`（2026-12-12 までは README の 511 行）、`ios-c-abi/plans/2026-10-18-ios-c-abi-decisions.md:127`（2026-12-12 までは README の 559 行） | 中（まず記録） |
| N17 | 低 | テストの形: カバレッジを測る仕組みが無い。Android の Dialog は単体テスト 0、Windows の Dialog は Win32 の部分を通るテストが無い。固定時間の sleep が iOS 49・macOS 38・Android 25 か所。C ABI の入力（UTF-8・`struct_size`・JSON）に fuzz が無い | 調査の数え | 中 |
| N18 | 低 | 中身の無い雛形のテスト 7 件が基準と合格数に入っている。`android_library` の `ExampleInstrumentedTest.kt` は中身が本物なのに名前が雛形 | `IosLibraryTests.swift`、`ExampleUnitTest.kt` ほか | 小 |
| N19 | 低 | 個人の環境のファイルを追跡している（`xcuserdata` 6、`android/.idea` 17。HEAD の `deploymentTargetSelector.xml` にホームのパス）。`.DS_Store` がルートの `.gitignore` に無い。古い git worktree が 5 つ | `git ls-files`、`git worktree list` | 小 |
| N20 | 低 | Windows の使われていないヘルパー（`DFLLog`・`ToWString`・`ConcatWStrings`。最後は呼び出し側が `delete[]` する生ポインタ）。`android_library` に `resourcePrefix` が無い | `CommonInternal.h:12-22`、`common.cpp:36-70` | 小 |
| N21 | 低 | 既定のボタンの文言（OK・Cancel など）が英語に固定。どのライブラリにもローカライズの資源が無い | `AndroidDialogFragment.kt:240-285`、`IosDialogManager.swift` | 小〜中 |
| N22 | 低 | 同じ名前の C の関数の引数が OS ごとに違う（`ntk_notification_content_create` は 3 通り）ことが、マニュアルとヘッダーに無い。新しい関数の名付けの規則も無い | macOS の C ABI の設計書の第 2 部 16 章にだけある | 小 |
| N23 | 低 | ドキュメントの道具の版がそろわない（Windows の生成物は Doxygen 1.14.0、ほかは 1.18.0）。`publish_docs.sh` は doxygen が無いと黙って古い HTML を使う | `scripts/publish_docs.sh` 252・270・288 行 | 小 |
| N24 | 中 | iOS・macOS の C ABI の Clipboard の受け口が、1.x の形の callback（`(succeeded, ..., errorCode, String?)`）を呼んでいる。Share・Dialog の受け口は `Result` の形。新しい規則（`common.md`「Manager の公開 API 方式」、2026-12-12）では新しい呼び出し元は型付きの callback を使うので、受け口を型付きの callback へ移す。Manager の 1.x 形の口を非推奨にする（N9）前に要る | `ios/IosLibraryCApi/IosLibraryCApi/Clipboard/ClipboardReceiver.swift:109`、`mac/MacLibraryCApi/MacLibraryCApi/Clipboard/ClipboardReceiver.swift:180` ほか | 中（公開面は変わらない） |
| N25 | 低 | Xcode の「推奨の設定への更新」（`LastUpgradeCheck`）を iOS・macOS の project に反映していない。次にビルドの Xcode を上げるときに、設定の差を見てから反映する（段階 4 で立てた） | [iOS の終わりの記録](../../ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) 3 章の 2、[macOS の終わりの記録](../../macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) 3 章の 7 | 小 |
| N26 | 低 | macOS 26 の VM が 26.6.2 のまま。作り直して、26 で残った MM-12・`mac26-reply`（返信が取れない）を測り直し、VM の残り物を消す（段階 4 で立てた） | macOS の終わりの記録 3 章の 6・11・12・19 | 中 |
| N27 | 低 | macOS の課題で `build_ios_library_xcframework.sh` に足した守り（消して作り直す先を書く前に物理パスで照らす、`*.abi.json` を出力から消す）を、本物の iOS のビルドで確かめていない（自己テストだけ）。次に iOS の dist を組むときに確かめる（段階 4 で立てた） | macOS の終わりの記録 3 章の 24、macOS の段階 2 の作業の記録 777・809 行 | 小 |
| N28 | 低 | 実機で流していないテスト（iOS 9 件）と、人の確認（HC）の手順書が無いこと（iOS・macOS、Dock のバッジを含む）。次に機能を足すときの実機の区切りで、手順書を作ってからまとめて行う。それまでは「確かめていない」とマニュアル（K の後は仕様のページ）に書く（段階 4 の決定） | iOS の終わりの記録 3 章の 3・4、macOS の終わりの記録 3 章の 8 | 中 |
| N29 | 低 | この Mac で単体テストを流す仕組み（`--where mac` の許可）を残した。2027-12 に使っていなければ消す（段階 4 の決定） | macOS の終わりの記録 3 章の 15 | 小 |
| N30 | 低 | 閉じた課題のフォルダーに、これからもファイルが足される作り: macOS のランナーは、固定したハッシュを変えたときのレビューを `artifact/topics/macos-c-abi/` に置くよう書き、unit-audit の照合はレビューのファイルの名前が `artifact/topics/macos-c-abi/reviews/` で始まることを求める。テストのランナーを触る段階（G）で置き場所を移す。ハッシュで固定している部分を変えるので、別のモデルのレビューが要る（段階 4b で立てた） | `scripts/mac/mac_ui_runner.py` の頭の説明と 2571 行、`scripts/mac/mac_unit_audit.json` 10 行 | 小 |
| N31 | 中 | 照合器が artifact の文書を読んでいる（C ABI の 4 つ、`check_cpp_api_contract.py`、C の例の照合器、`mac_ui_runner.py`）。宣言の正本をヘッダーへ移し、前の版と比べる形（N3）にする。今の検査（宣言のほか、振る舞いと操作の対応、受け口の対応など）を 1 つずつ置き換え先に対応させてから外す。L のフォルダーごと消す目標の前提。manual-website の企画から外した（v2 の 6 章） | [manual-website の企画 v3](../../manual-website/plans/2026-12-12-manual-website-plan-v3.md) の 1 章の 6 と 6 章 | 大（別のトピックにする） |
