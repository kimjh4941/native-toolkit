# 機能を足す前の整備（全 OS）

- 記録日: 2026-12-06
- 分類: 横断課題（整備。機能追加ではない）
- 状態: 進行中（段階 1 は済んだ。次は段階 2）
- 関連: 下の表の各トピック、[iOS の終わりの記録](../ios-c-abi/results/2026-11-22-ios-c-abi-closing.md) と [macOS の終わりの記録](../macos-c-abi/results/2026-12-06-macos-c-abi-closing.md) の 3 章、[android-c-abi](../android-c-abi/README.md) の 5 章の「小さな残り」

## なぜ今やるか

native-toolkit は OS の基盤の SDK になるので、機能を足す前に、今あるものを整える（利用者の方針。2026-12-06）。
1.15.0 で全 OS の C ABI がそろい、進行中の大きな課題は無い。規則・記録・テストの口・配布の形の古さや抜けは、
機能を足すたびに写されて広がるので、今のうちに直す。

## 整備の項目（2026-12-06 の棚卸し）

| # | 項目 | 元の記録 | どこで行うか |
|---|---|---|---|
| A | 記録が今と合っていない: `manual-integrity`（1.15.0 では `verify_manual.sh` の 8 項目がすべて 0 なのに「一部対応」のまま）、`migration`（Apple の 2 OS は閉じた。残りは Windows のツールチェーンだけ）、`artifact/README.md` のトピック一覧（1 行が数千文字） | 各 README | Mac |
| B | 規則が 1.x の形のまま: `common.md` のエラーの流れ（`Manager → (Bool, String?) → Bridge`）、`implement-feature` の `isSuccess == true` の検査。2.0.0 の Swift / Kotlin の API（型付きのエラー）と C ABI に合わない | macOS の終わりの記録 3 章の 28 | Mac |
| C | 大きいトピックの README（ios-c-abi 164 KB、android-c-abi 108 KB、windows-architecture 49 KB、migration 35 KB）が一度に読めない | [topic-document-size](../topic-document-size/README.md) | Mac |
| D | 終わりの記録に残した未決の項目（iOS 19、macOS 30、Android 2）。利用者の決定が要るもの・直すもの・閉じるものに分けていない | 終わりの記録 3 章、android-c-abi 5 章 | Mac |
| E | 公開面の文書の食い違いと漏れ: `PasteButtonFactory` の DocC が事実と違う、`update`・`registerCategory` などの DocC、移行の手引きの「利用者がすること」、MM-1 の注。Android の雛形の TODO の残骸（`strings.xml`、`fragment_native_dialog.xml`、サンプルの `data_extraction_rules.xml`） | macOS の終わりの記録 3 章の 5・10・18、ほか | Mac（直すと dist が変わるので次の版で） |
| F | Windows の API リファレンス（Doxygen）を C++ の API と C ABI に分ける。LaTeX の出力を止める | [windows-architecture](../windows-architecture/README.md) 5.3 の 4 | Mac（doxygen は入っている） |
| G | 変えた機能のテストだけを流す口（Android・Windows、iOS / macOS の単体と C ABI） | [feature-scoped-testing](../feature-scoped-testing/README.md) | Mac（Windows の分は Windows） |
| H | Windows の C ABI をサニタイザー（MSVC の ASan）で流したことが無い。全 OS で Windows だけ | [memory-sanitizers](../memory-sanitizers/README.md)（優先度 高） | Windows の機械 |
| I | Windows の残り: 通知の活性化の自動テスト、段階 7（CI）、ツールチェーンの移行先（公開の入口は 2026-12-08 に今の C++ API の形のままと決まった。`6140ab1d`） | windows-architecture 5.3 の 1〜3、migration 7 章 | Windows の機械 |
| J | 配布の形: 機能ごとの成果物、`dist/`・`docs/` を版ごとにコミットする運用 | [feature-split-distribution](../feature-split-distribution/README.md)、[repository-size](../repository-size/README.md) | Mac（測ってから決める） |
| K | マニュアルを専用の Web ページにする（利用者の計画、2026-12-12）。仕様の正本を 3 つの層に分ける: API リファレンスはヘッダーと各言語の doc コメントから生成、機能ごとの振る舞い（OS の差・権限・制限・エラーの意味・スレッドと寿命）は Web の源の中の「仕様」のページ、使い方はガイドのページ。宣言の正本を C ABI の設計書の付録 A からヘッダーに移す。決めること: 版（`manual/<版>/` の写しをやめ、タグから生成するか）、言語（英語を正本にするか）、源の置き場所と公開先 | 今の `manual/`、各 C ABI の設計書の第 2 部の付録 A、`check_c_abi_contract_*`、[repository-size](../repository-size/README.md) | Mac |
| L | artifact が増え続ける（作業の多い月は約 100 ファイル・3 MB。設計書 77 本のうち約 38 本が古い版、レビュー 212 本は文書として 89 本、作業メモは 1 本で最大 466 KB、コードの写しが swift 79・swiftinterface 27・diff 25）。作業中は今の `-vN` と回ごとのレビューのままにする（上書きにすると、コミットの間の改訂が失われる）。完了したら畳む: 最終版・README・終わりの記録・照合器が読むファイル（設計書の付録 5 本、swiftinterface 2 本）は残し、古い版・回ごとのレビュー・作業メモを消す。終わりの記録に「畳んだ記録」として、消したパスの一覧と消す直前のコミットを書き、参照の切れを機械で調べる。作業メモ・生のログは判断の根拠の行を results に引用し、残りは残さない。コードの写しは、コミットにある状態のものだけをやめる（spike のコードは残す）。前提: squash・rebase のマージを止め（N6）、履歴を書き換えない（repository-size の最後の手段を外す）。agent の探し方（今のツリー → 終わりの記録の「畳んだ記録」→ `git grep <語> <コミット> -- <パス>`）を規則に書く | `agent-rules/workflows/` の design-feature・review-document・implement-feature ほか、[artifact/README.md](../../README.md)、`agent-rules/index.md` | Mac |

## 順番

| 段階 | 項目 | この順にする理由 | 状態 |
|---|---|---|---|
| 1 | A | 小さく、後の段階が読む記録を先に正しくする | 済み（2026-12-06） |
| 1b | S（scripts/ の整理） | 利用者の依頼（2026-12-12）。64 個が平らに並び、データと名前の決まりが崩れていた | 済み（2026-12-12、`5ed37813`） |
| 2 | B、L の運用の規則 | これからの作業はすべて規則に従って書かれる。古い規則のままだと、整備の中で書くコードがまた 1.x の形になる。L もワークフローを書き換えるので、同じ回で行うと手戻りが少ない（利用者の決定、2026-12-12） | 済み（2026-12-12。コミットの前。レビューは `reviews/2026-12-12-stage2-rules-review.md`） |
| 3 | C | 進行中のトピックが無い今が時期（途中で分けると参照が崩れる）。D の仕分けもこの後の方が読みやすい | 未 |
| 4 | D | 未決の項目を、利用者に 1 回でまとめて尋ねる形にする。E と I の中身はここで決まる | 未 |
| 5 | F、G | Mac で行え、公開物の形を変えない。G は E の版の確かめを速くする | 未 |
| 6 | E | 直すと dist と `.swiftdoc` が変わり、`unity-native-plugin` の確かめにも響くので、まとめて 1 つの版にする | 未 |
| 7 | H → I | Windows の機械が要る。機械が使えるときは、段階に関係なく H を先に差し込む（基盤の SDK で、C ABI のメモリの誤りは利用者のアプリを壊すため） | 未 |
| 8 | J | 配布の形を変えると dist・照合・マニュアル・`unity-native-plugin` のすべてに響く。規則・テスト・文書が整ってから、全 OS をまとめて測って決める | 未 |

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
| N16 | 中 | D-17 で「別のトピック」とした公開のレジストリ（Maven Central・SwiftPM・CocoaPods・NuGet）のトピックが作られていない。NuGet の ID は未登録 | `android-c-abi/README.md:511`、`ios-c-abi/README.md:559` | 中（まず記録） |
| N17 | 低 | テストの形: カバレッジを測る仕組みが無い。Android の Dialog は単体テスト 0、Windows の Dialog は Win32 の部分を通るテストが無い。固定時間の sleep が iOS 49・macOS 38・Android 25 か所。C ABI の入力（UTF-8・`struct_size`・JSON）に fuzz が無い | 調査の数え | 中 |
| N18 | 低 | 中身の無い雛形のテスト 7 件が基準と合格数に入っている。`android_library` の `ExampleInstrumentedTest.kt` は中身が本物なのに名前が雛形 | `IosLibraryTests.swift`、`ExampleUnitTest.kt` ほか | 小 |
| N19 | 低 | 個人の環境のファイルを追跡している（`xcuserdata` 6、`android/.idea` 17。HEAD の `deploymentTargetSelector.xml` にホームのパス）。`.DS_Store` がルートの `.gitignore` に無い。古い git worktree が 5 つ | `git ls-files`、`git worktree list` | 小 |
| N20 | 低 | Windows の使われていないヘルパー（`DFLLog`・`ToWString`・`ConcatWStrings`。最後は呼び出し側が `delete[]` する生ポインタ）。`android_library` に `resourcePrefix` が無い | `CommonInternal.h:12-22`、`common.cpp:36-70` | 小 |
| N21 | 低 | 既定のボタンの文言（OK・Cancel など）が英語に固定。どのライブラリにもローカライズの資源が無い | `AndroidDialogFragment.kt:240-285`、`IosDialogManager.swift` | 小〜中 |
| N22 | 低 | 同じ名前の C の関数の引数が OS ごとに違う（`ntk_notification_content_create` は 3 通り）ことが、マニュアルとヘッダーに無い。新しい関数の名付けの規則も無い | macOS の C ABI の設計書の第 2 部 16 章にだけある | 小 |
| N23 | 低 | ドキュメントの道具の版がそろわない（Windows の生成物は Doxygen 1.14.0、ほかは 1.18.0）。`publish_docs.sh` は doxygen が無いと黙って古い HTML を使う | `scripts/publish_docs.sh` 252・270・288 行 | 小 |
| N24 | 中 | iOS・macOS の C ABI の Clipboard の受け口が、1.x の形の callback（`(succeeded, ..., errorCode, String?)`）を呼んでいる。Share・Dialog の受け口は `Result` の形。新しい規則（`common.md`「Manager の公開 API 方式」、2026-12-12）では新しい呼び出し元は型付きの callback を使うので、受け口を型付きの callback へ移す。Manager の 1.x 形の口を非推奨にする（N9）前に要る | `ios/IosLibraryCApi/IosLibraryCApi/Clipboard/ClipboardReceiver.swift:109`、`mac/MacLibraryCApi/MacLibraryCApi/Clipboard/ClipboardReceiver.swift:180` ほか | 中（公開面は変わらない） |

## 記録

- 2026-12-06: 棚卸しと順番を書いた。Windows のビルドとテストはこの Mac ではできない（`scripts/windows/test_windows.ps1`、windows-architecture 7.4）ので、H と I は Windows の機械が使えるときに行う
- 2026-12-06: 新しい項目 N1〜N23 を調べて書いた（上の節）。
- 2026-12-06: 段階 1 を行った。`manual-integrity` を完了にした（1.13.0・1.14.0・1.15.0 を `verify_manual.sh` で比べ、画像は 1.15.0 の `a3a5a1b9`・`c3be5aac`、アンカーは 1.12.0 で 0 になったと確かめた。規則とスクリプトに古い除外は残っていない）。`migration` の頭に今の状態の表を足し、状態を「一部対応」にした（Windows の C++ 標準は D-2 で C++20 に済んでいた。残りは Windows の Toolset・SDK の移行先と baseline の仕組みの要否）。`memory-sanitizers` の状態の語を「一部対応」に合わせた。`artifact/README.md` のトピック一覧を 1〜2 文の要約に縮め、経過を書き足さない決まりを足した
- 2026-12-12: develop を `ffd1227d` に進めた（Windows の入口の決定 `6140ab1d`、OS をまたぐ共通の C ABI を作らない決定 `df2002ce`、新しいトピック agent-interface）。I から入口の検討を外した
- 2026-12-12: scripts/ を OS ごとのフォルダー（`android/`・`ios/`・`mac/`・`windows/`・`common/`、それぞれに `baselines/` と `tests/`）に分けた（利用者の決定: OS ごと、パスは書き換える、古いものは消す）。ファイル名は変えない（2 つの OS の Python のモジュールの名前がぶつからないように。記録が名前だけで引けるように）。例外は macOS のビルドで、`build_xcode26_library_xcframework.sh` を `build_mac_library_xcframework.sh` にした。消したもの: `build_xcode16_library_xcframework.sh`、日付付きの古い基準 9 個（初めに 8 個と伝えたのは数え違い）。参照は 289 ファイルの 1,177 か所を機械で書き換えた（artifact/ を含む）。書き換えないもの: dist/・docs/・版のマニュアル・生成した Doxygen・基準の JSON（記録）、dist の照合がバイトで比べる公開 C ヘッダー（17 ファイル）、UI テストのランナーがハッシュを固定している ios/・mac/ のソース（21 ファイル。`LegacySampleApp.swift` が固定に掛かった）、Windows のビルドの入力 2 つ（`SOURCE-HASH.txt` に掛かる）。これらのコメントの古いパスは、その OS を次に直すときに合わせる
- 2026-12-12: 自己テストを 1 つのプロセスで流すと、`test_mac_ui_runner.py` が読み込みで差し替える `subprocess.Popen` が漏れ、544 件の失敗と 4 件のエラーになっていた（README の流し方のまま。移動の前から）。ファイルごとに別のプロセスで流す `scripts/common/test_scripts.sh` を足した。移動の前のファイルごとの結果は 1,477 件中 1 件の失敗で、それは古くなった自己テスト（`test_check_manual_c_examples_mac.py` が「最新のマニュアルに macOS の C ABI の節が無い」ことを前提にしていた）だったので、1.14.0 に固定して直した
- 2026-12-12: 本物の木に対する照合: 4 OS の `check_*_dist.py 1.15.0` は Android・iOS・macOS が通り、Windows は `source` の 1 項目が落ちる（ビルドの入力の `scripts/nuget` とビルドスクリプトを動かしたので、パスを含むハッシュが `dist/1.15.0/windows/SOURCE-HASH.txt` と合わない。Windows の機械で組み直すまで続く。扱いは利用者に尋ねる）。C ABI の照合 4 つ、C++ の API の照合、マニュアルの C の例の照合 4 つ、`check_sample_app_inputs.py`、`verify_manual.sh 1.15.0` は通った。`check_design_consistency.py` は移動の前後で出力が同じ
- 2026-12-12（利用者の決定。どちらも推奨のとおり）:
  - Windows の dist の照合の `source` の 1 項目は、次に Windows の機械で組み直すまでこのまま落ちる形で置く。出荷した 1.15.0 には影響しない（`dist/` は変えていない。タグ `1.15.0` の木では同じ照合が OK）。次の版で Windows を組み直さずに 1.15.0 の写しで出すなら、組み直すか照合器に例外を教える必要がある
  - macOS のランナー（`mac_ui_runner.py` の `summary --save-baseline`）は、置き換える前の基準を `baselines/` に日付の名前で残すのをやめ、その回の出力フォルダー（`--results` の隣。`mac/MacLibraryExample/build/test_mac/<回>/`、git は無視する）に写す形にした。コミットした基準は git の履歴に残る。自己テストも結果の側を別のフォルダーに分け、`baselines/` に写しが増えないことを確かめる形にした（`test_mac_ui_runner.py` 295 件、変異の 7 件が通った）。iOS のランナーには同じ作りは無い
- 2026-12-12（利用者の決定）: 項目 K（マニュアルの Web 化と仕様の 3 つの層）と L（artifact の流れ込みを止め、完了したら畳む）を足した。L の流れ込みを止める部分は段階 2 で B と一緒に行う。K の順番は、版・言語・源の置き場所と公開先を決めてから入れる。L の畳む部分は K の仕様のページができてから（同じ日に見直し: 最終版を残す形にしたので K を待たない。下の L の直しの記録）。判断の基準は長期の運用（機能・OS・版が増えても保てるか、手で保たなくても腐らないか）
- 2026-12-12（利用者と確かめた）: L の初めの案（1 文書 1 ファイルで上書き、作業メモ・コードの写しをコミットしない）は記録が失われるので直した。コミットの間の改訂、squash のマージで消える途中のコミット、照合器が artifact の設計書の付録と swiftinterface を読んでいること、spike のコードがほかに無いことによる。直した形は上の L の行
- 2026-12-12（利用者の許可で `gh api` を使って変更）: GitHub のリポジトリの設定で squash と rebase のマージを止め、merge commit だけにした（L の前提、N6 の一部）。`develop` の保護、secret scanning などの N6 の残りはまだ
- 2026-12-12（段階 2 の書き換え、レビューの前）: `common.md` に「エラー処理」と「C ABI の受け口」「機能を足すときに C ABI で要るもの」を置き、Bridge と `(Bool, String?)` を前提にした記述を 1.15.0（OS ごとのライブラリ 2.0.0）の形にした。新しい callback は型付きの結果（Swift の `Result<T, DomainError>` など）を渡す（利用者の決定）。`ios.md`・`mac.md`・`index.md` と、design-feature・implement-feature（結果の雛形を含む）・review-document・review-implementation-feature・design-sample-app・implement-sample-app・review-implementation-sample-app のワークフローを合わせた。L の運用は `artifact/README.md` の「文書の残し方と畳み方」と `index.md` に書いた
  - 見つけて直した 1b の漏れ: `build_windows_library_dll.ps1` が移す前の `scripts\check_windows_dist.py` を呼んでいた（リリース用の組み立てでソースのハッシュの記録が落ちるところだった。Windows の機械では未確認）。macOS の変異の 1 件が移す前の `scripts/` を指していた。ほかは説明の文字
  - 残り: `scripts/common/check_design_consistency.py` に 1.x の設計書向けの検査（`Bridge endpoint` の件数、`BridgeError` の 13xx の帯）が残る。新しい設計書では SKIP になるだけで害は無いが、C ABI の形の検査は無い。K で照合器の正本を移すときに合わせて直す
- 2026-12-12（段階 2 のレビュー）: サブエージェント（事実の照合）と Codex（食い違い・記録の運用）の 2 本。A 5 件・B 15 件ほどをすべて直し、A が残らないので閉じた。新しく N24（iOS・macOS の Clipboard の C ABI の受け口を型付きの callback へ）を立てた。1 つの OS だけに機能を足すときのエラー番号の表の扱いは未決で、K で決める。記録の運用は、K を待たずに畳める形に見直した（前の記録に書き足した）
