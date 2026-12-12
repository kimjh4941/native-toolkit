# 段階 0e の作業の記録（設定をそろえる、警告を 0 にする）

- 記録日: 2026-11-29
- 段階: 0e（企画 `plans/2026-11-22-macos-c-abi-plan.md` の 5 章の 0e の行、4 章。決定 D-8、D-14、D-15、D-22、8.3。知見 8・10・11）
- ブランチ: `feature/NTKIT-19`。HEAD `7bcbd341`（0d の終わり）の上の未コミットの変更。作業は、VM で `UnityMacPluginTests` を流す別の作業がリポジトリの作業ツリーを VM へ写すのとぶつからないよう、HEAD から作った別の作業ツリー（scratchpad）で行い、最後にリポジトリへ写した
- 環境: この Mac で**ビルドだけ**（Xcode 26.6（17F113、Swift 6.3.3）と 26.3（17C529、Swift 6.2.4））。テストはこの Mac でも VM でも流していない（7 章）
- D-22 の結果: 外す前の `UnityMacPluginTests` の 75 件は、26 の VM で `UnityMacPlugin` が残った木（別の worktree）で流し、75 件すべて通った（[2026-11-29-macos-c-abi-unity-mac-plugin-tests-before-0e.md](2026-11-29-macos-c-abi-unity-mac-plugin-tests-before-0e.md)）
- 状態: 1 章〜5 章の変更が済み、`MacLibrary`・`MacLibraryTests`・サンプル・`MacLibraryExampleTests`・`MacLibraryExampleUITests` の警告は、2 つの Xcode のどちらでも 0 件。テストの実行は VM が空いてから（7 章）。75 件の後に `scripts/` からも `UnityMacPlugin` を外した（3.7）

## 1. 測り方

| 項目 | 方法 |
|---|---|
| 警告の数 | `xcodebuild -workspace mac/MacWorkspace.xcworkspace -scheme <MacLibrary / UnityMacPlugin / MacLibraryExample> -destination 'platform=macOS,arch=arm64' -derivedDataPath <scratchpad> SWIFT_COMPILATION_MODE=wholemodule CODE_SIGNING_ALLOWED=NO clean build-for-testing`。前は `SWIFT_STRICT_CONCURRENCY=complete` をコマンドラインで渡し、後はプロジェクトの設定のまま（上書きしない。後は `UnityMacPlugin` の scheme が無い）。数え方は「ファイル・行・列・診断文」の unique 行を scheme のログの和集合で数える（調査 d の 3.2、iOS の 0e の 1 章と同じ）。Swift 以外の警告（`appintentsmetadataprocessor` の情報行を除く）は前も後も 0 |
| build setting | `xcodebuild -project <p> -target <t> -configuration <Debug/Release> -showBuildSettings` を 7 ターゲット（`UnityMacPlugin` の 2 つを含む）× 2 構成で前と後に取り、`diff` した（Xcode 26.6） |
| 意味が変わらないこと | ビルドのログの `swiftc` の呼び出しから、意味に効く引数（`-swift-version`、`-enable-upcoming-feature`、`-enable-experimental-feature`、`-default-isolation`、`-strict-concurrency`、`-enable-bare-slash-regex`、`-target`）をモジュールごとに抜き出して比べた |
| 公開 API | `MacLibrary` を dist と同じ組み方（Xcode 26.3、Release、`generic/platform=macOS`、`BUILD_LIBRARY_FOR_DISTRIBUTION=YES`、`ENABLE_MODULE_VERIFIER=NO`、`MACOSX_DEPLOYMENT_TARGET=15.0`、`CODE_SIGNING_ALLOWED=NO`）で組み、`arm64-apple-macos.swiftinterface` を写した。前の版は `dist/1.14.0/mac` の 1.3.0 と `diff` で差 0。前と後の両方を `swift-frontend -typecheck-module-from-interface` で Xcode 26.3 と 26.6 の両方とも型検査が通った |

ログと抜き出した一覧は scratchpad に置き、リポジトリには入れていない。

## 2. 0e の前の警告（Swift 5 + complete、clean、whole-module）

| 所 | Xcode 26.3 | Xcode 26.6 |
|---|---|---|
| `MacLibrary` / Dialog（`MacDialogManager.swift`） | 100 | 100 |
| `MacLibrary` / Notification（`MacNotificationManager.swift` 27、`NotificationRepositoryImpl.swift` 15、`NotificationPermissionHelper.swift` 10） | 52 | 52 |
| `MacLibrary` / Share（`MacShareManager.swift`、`SharePickerPresenter.swift` 6） | 13（7 + 6） | 17（11 + 6） |
| `MacLibrary` / Clipboard | 0 | 0 |
| `MacLibraryTests`（`SharePickerPresenterTests.swift`） | 17 | 17 |
| サンプル（`ShareSampleView.swift`） | 3 | 3 |
| `MacLibraryExampleTests` | 0 | 0 |
| `UnityMacPlugin`（Share 5、Notification 2、Dialog 1） | 8 | 8 |
| **小計（0e で 0 にする所。`UnityMacPlugin` と UI テストを除く）** | **188** | **192** |
| `MacLibraryExampleUITests`（D-14 の例外。下の注） | 316 | 316 |
| 計 | 509 | 513 |

- 企画の「215 件」は 0c の前（UI テストが 22 件だった時）の数。ライブラリの 165 件（26.3）は企画 0 章と同じ。26.6 の差（+4）は調査 d の A' のとおり `MacShareManager.swift` の `sending` 4 件
- UI テストのターゲットは 0c で `Support/` が増え、complete では 316 件（`Support/SampleApp.swift` 132、`Support/NotificationCenterUI.swift` 89、`Support/Panels.swift` 44、`Support/SharePicker.swift` 23、`ClipboardSampleViewUITests.swift` 9、`Support/OtherApps.swift` 9、`Support/PrivacyPrompt.swift` 4、`Support/UnexpectedInterruptionGuard.swift` 3、`Support/SampleUITestCase.swift` 2、`ClipboardPrivacyUITests.swift` 1）。HEAD の数で、別の作業が今直している `Support/` の変更は入っていない。D-14 のとおり minimal に置いたので数えない（3.4）

`MacLibrary` の 169 件（26.6）の種類:

| 種類 | 件数 | 主な所 |
|---|---|---|
| main actor のプロパティを nonisolated の文脈から参照する / 書き換える | 39 / 37 | Dialog の `executeDialog`・`executeOpenDialog`・`executeSaveDialog`（`NSAlert`・`NSOpenPanel`・`NSSavePanel` の設定）。76 件すべて Dialog |
| `Sendable` でない値を `@Sendable` の closure に捕まえる | 40 | `DispatchQueue.main.async` に渡す `self`・`completion`・`options`、`UNUserNotificationCenter` の完了の closure に渡す `self`・`completion`・`content` |
| `sending 'X' risks causing data races` | 38 | 同上（`Task` と `DispatchQueue.main.async` に渡す所） |
| main actor のメソッド・初期化子を同期の nonisolated の文脈から呼ぶ | 4 + 3 | Dialog の `runModal()`・`addButton(withTitle:)`・`NSAlert()` などの初期化子 |
| `static let shared` が concurrency-safe でない | 3 | 3 つの Manager |
| main actor の実装と nonisolated の要求の間で `[Any]` を送る / `ShareResult` を返す | 3 + 2 | `SharePickerPresenter`（Swift 6 で止まる 5 件。調査 d の C） |

## 3. 共通の設定

### 3.1 `UnityMacPlugin` をワークスペースから外した（D-22）

- `mac/MacWorkspace.xcworkspace/contents.xcworkspacedata` から `UnityMacPlugin.xcodeproj` の `FileRef` を消した。`xcodebuild -list` の scheme は `MacLibrary` と `MacLibraryExample` の 2 つになった。ソース（`mac/UnityMacPlugin/`）は 1b の参照のために残した（段階 3 で消す）
- `scripts/mac/test_mac.sh` は、もともと `MacLibraryExample` と `MacLibrary` の scheme だけを組み、`UnityMacPlugin` を組まない。`scripts/mac/mac_ui_runner.py` は単体テストの監査（U-29）の対象の木に `mac/UnityMacPlugin/UnityMacPlugin/Clipboard` とワークスペースのファイルを持つ。75 件の後に外した（3.7）
- **ワークスペースを外したことで壊れるもの**: `scripts/mac/build_mac_library_xcframework.sh` と `build_xcode16_library_xcframework.sh` の `-m UnityMacPlugin` は `-workspace mac/MacWorkspace.xcworkspace -scheme UnityMacPlugin` で組むので、scheme が見つからずに止まる（`-m MacLibrary` は `-project` なので影響しない）。企画 5.2 の「0e（ブリッジを外す）」の行。75 件の後にスクリプトから `UnityMacPlugin` を外した（3.7）。`mac/generate_docc.sh` は `-project` で組むので影響しない（段階 3 で消す）
- `UnityMacPlugin` のソースがまだ組めるか: `-project` で、0e の後の `MacLibrary` の Debug の生成物を `FRAMEWORK_SEARCH_PATHS` に渡して組んだ。**Swift のコンパイルは通った**（警告は前からの `@unknown default` の 1 件と、`@Sendable` を期待する所に non-Sendable の `handler` を渡す 4 件（`UnityMacNotificationManager.swift:318`・`326`、`UnityMacShareManager.swift:62`・`85`）。Swift 5 の minimal でも出る）。ビルドは `MacLibrary.framework` を埋め込む段で、自分の生成物の場所に framework が無いために止まった（ワークスペースの外で組んだため。リリースのスクリプトは archive を渡す形）。D-22 のとおりブリッジには手を入れない

### 3.2 最小 macOS を 15.0 にした（D-15、知見 11）

- `MacLibrary.xcodeproj` と `MacLibraryExample.xcodeproj` のプロジェクトの階層（Debug / Release）の 15.1 と、`MacLibraryExampleTests` のターゲット（Debug / Release）の 15.1 を 15.0 にした
- `UnityMacPlugin.xcodeproj` のプロジェクトの階層の 15.1 は変えていない（ワークスペースとテストの基準から外したので。`UnityMacPluginTests` は 15.1 のまま）

### 3.3 `CURRENT_PROJECT_VERSION` のずれを直した

- `UnityMacPlugin.xcodeproj` の 6 か所（ターゲット 2 つ × 2 構成とプロジェクトの階層）の 10 を、`MacLibrary` と同じ 11 にした。ずれの元はビルドのスクリプトが明示した module だけ +1 すること（調査 d の 2 章の 3）。`UnityMacPlugin` はもう組まないので、これからずれは生じない
- 出し済みの `dist/1.14.0/mac` の `CFBundleVersion`（11 / 10）は変わらない。サンプルのアプリとテスト（1）は配らないので変えていない

### 3.4 Swift の設定を固定した

`MacLibrary.xcodeproj` と `MacLibraryExample.xcodeproj` のプロジェクトの階層（Debug / Release）に足した。ターゲットはこれを継ぐ。値と理由は iOS の 0e（`ios-c-abi/results/2026-10-24-ios-c-abi-stage0e-working-notes.md` の 2.4）と同じ。

| 設定 | 値 | 理由 |
|---|---|---|
| `SWIFT_STRICT_CONCURRENCY` | `complete` | 0e の目標（8.3）。UI テストのターゲットを除く 4 つ |
| `SWIFT_DEFAULT_ACTOR_ISOLATION` | `nonisolated` | Xcode 26 の既定と同じ値。新しい雛形と推奨設定で `MainActor` になると、注釈の無い宣言の隔離が変わる |
| `SWIFT_APPROACHABLE_CONCURRENCY` | `NO` | 有効にすると 5 つの upcoming feature がまとめて入る |
| `SWIFT_UPCOMING_FEATURE_*`（18 個） | `NO` | 今の値（Swift 5 では既定が `NO`）を明示した。Xcode 26.3 と 26.6 の `Swift.xcspec` にある個別の 18 個は同じ（`SWIFT_UPCOMING_FEATURE_6_0` は束ねる設定なので足していない。iOS と同じ） |
| `MacLibraryExampleUITests` のターゲットの `SWIFT_STRICT_CONCURRENCY` | `minimal` | D-14 の例外（知見 9）。言語モードは 0f でも Swift 5 のまま。プロジェクトの階層のほかの固定は継ぐ |

言語モード（`SWIFT_VERSION = 5.0`）は変えていない（Swift 6 は 0f）。0f の注意は iOS の 2.4 と同じ: Swift 6 では 13 個の固定は効かなくなり（入る）、条件の無い 5 つ（`EXISTENTIAL_ANY`、`INFER_ISOLATED_CONFORMANCES`、`INTERNAL_IMPORTS_BY_DEFAULT`、`MEMBER_IMPORT_VISIBILITY`、`NONISOLATED_NONSENDING_BY_DEFAULT`）と `SWIFT_DEFAULT_ACTOR_ISOLATION` の固定は効き続ける。

### 3.5 `LastUpgradeCheck` は上げない（知見 10。着手の前に決めた）

`LastUpgradeCheck` / `LastSwiftUpdateCheck` は 3 つのプロジェクトとも 1620 のまま。scheme の `LastUpgradeVersion` も変えていない。

理由: iOS の 0e の 2.3 と同じ。「Update to recommended settings」は Xcode の画面の機能で、変える項目の一覧をコマンドラインで出せない。数字だけを上げると、何を推奨されたかを見ないまま確かめた印だけを付けることになる。代わりに、推奨設定で意味が変わりうる並行性の設定を 3.4 で明示的に固定した（推奨設定を当てても固定した値は残る）。iOS も 2.0.0 で反映しないまま出した。**扱い**: 0e〜2.0.0 では扱わない。利用者が Xcode の画面で一覧を見ると決めたときに、当てた後に 1 章の 3 つ（build setting の差分、`swiftc` の引数、警告の数）を取り直す。

### 3.6 変わった build setting（`-showBuildSettings` の差分の全部）

| ターゲット（Debug / Release とも同じ） | 前 → 後 |
|---|---|
| `MacLibrary`、`MacLibraryTests`、`MacLibraryExample`、`MacLibraryExampleTests` | `SWIFT_APPROACHABLE_CONCURRENCY`（無し → `NO`）、`SWIFT_DEFAULT_ACTOR_ISOLATION`（無し → `nonisolated`）、`SWIFT_STRICT_CONCURRENCY`（無し → `complete`）、`SWIFT_UPCOMING_FEATURE_*` 18 個（無し → `NO`） |
| `MacLibraryExampleUITests` | 同じ。ただし `SWIFT_STRICT_CONCURRENCY` は（無し → `minimal`） |
| `MacLibraryTests`、`MacLibraryExampleTests`、`MacLibraryExampleUITests` | `MACOSX_DEPLOYMENT_TARGET` 15.1 → 15.0、`LLVM_TARGET_TRIPLE_OS_VERSION`・`LLVM_TARGET_TRIPLE_OS_VERSION_NO` macos15.1 → macos15.0 |
| `UnityMacPlugin`、`UnityMacPluginTests` | `CURRENT_PROJECT_VERSION` 10 → 11、`VERSION_INFO_STRING`（`-10` → `-11`） |

後の実効の値: 最小 macOS は `UnityMacPluginTests` の 2 構成（15.1）を除く 12 構成すべてで 15.0。`SWIFT_STRICT_CONCURRENCY` は 8 構成が `complete`、UI テストの 2 構成が `minimal`。`CURRENT_PROJECT_VERSION` は `MacLibrary`・`UnityMacPlugin` の 8 構成が 11、サンプルの 6 構成が 1。「無し」は、設定していないので `-showBuildSettings` に出ていなかったもの。ほかの build setting は 14 個の一覧のどれでも変わっていない。

`swiftc` の意味に効く引数の差（complete を渡した前と比べて）は、3 つのテストのターゲットの `-target` が `arm64-apple-macos15.1` → `15.0` になったことと、UI テストのターゲットから `-enable-upcoming-feature StrictConcurrency` が無くなったこと（minimal。HEAD の設定と同じ）だけ。固定した設定は引数を 1 つも足していない（今の意味のまま）。

### 3.7 `scripts/` から `UnityMacPlugin` を外した（75 件の後）

| ファイル | 変更 |
|---|---|
| `scripts/mac/build_mac_library_xcframework.sh`、`build_xcode16_library_xcframework.sh` | モジュールは `MacLibrary` だけにし、ほかの名前（`UnityMacPlugin` を含む）は始めに断る（iOS の `build_ios_library_xcframework.sh` と同じ扱い）。`UnityMacPlugin` のための分岐（暗黙に `MacLibrary` を先に組む、ワークスペースで組む、`FRAMEWORK_SEARCH_PATHS`、`MacLibrary.framework` を置く段）と使い方の例を消した。26 の版は、リポジトリの外に写した木で `-c release -v 2.0.0-probe -o <scratchpad>` を流し、xcframework ができた（リポジトリの pbxproj は書き換えていない）。`-m UnityMacPlugin` は「The only module is MacLibrary」で止まる。前からの不備（debug で `-v` を付けないと、空の配列で `XCODE_EXTRA_SETTINGS[@]: unbound variable` で止まる）は直していない |
| `scripts/mac/mac_ui_runner.py` | 単体テストの監査（U-29）の木 `AUDIT_TREE_PATHS` から `mac/UnityMacPlugin/UnityMacPlugin/Clipboard` を外した |
| `mac/MacLibrary/MacLibraryTests/Clipboard/ClipboardDocumentationTests.swift`、`ClipboardLogAuditTests.swift` | ブリッジの `UnityMacPlugin/Clipboard` のソースを読むのをやめ、`MacLibrary/Clipboard` だけを見る（監査の木から外すので、読む所も合わせた。ブリッジは段階 3 で消す） |
| `scripts/mac/mac_unit_audit.json` | 上の 2 つの理由と `about` を直した。0e で足した `MacDialogManagerTests` と `MacNotificationManagerTests` をいったん `notListed` に入れた（3.8 のやり直しで `suites` に移した）。`treeHash` を今の木で取り直し、`auditedAt`・`auditedBy` を 0e にした。**`review` は 0d の Codex のもののまま**で、木と表の digest が合わないので、別のモデルのレビューを通すまで `--where mac` の単体テストは 0 件（正しい振る舞い）。残りの載せた suite の語の数は今のファイルと合っている（`audit_state` で確かめた。残る問題はレビューが無いことだけ） |
| `scripts/mac/tests/test_mac_ui_runner.py` | 監査の木の確かめを「`MacLibrary` のソースが入り、`mac/UnityMacPlugin` が入っていない」に替えた。断る scheme の例を `UnityMacPlugin` から `SomeOtherScheme` に |
| `scripts/mac/tests/mac_ui_runner_mutations.py` | 監査の木の変異（B-2）を、ブリッジの行を消す形から `mac/MacLibrary/MacLibrary` を消す形に替えた（VM でしか流さない） |
| `scripts/README.md` | 2 つの macOS のビルドのスクリプトの行に、`MacLibrary` だけで、ほかは断ると書いた |

`scripts/mac/test_mac.sh` には `UnityMacPlugin` を組む所も名前も無い（変えていない）。fixture（`scripts/mac/tests/fixtures/mac_ui_runner/unit-enumeration.json`）は 0d の列挙のままで、新しい 2 つの suite は入っていない（この Mac で列挙を取り直さない。VM の本物の列挙では 2 つは `notListed` に当たる）。UI テストの信頼する部分のハッシュは変わらない（UI テストのフォルダーは変えていない）。`scripts/common/check_design_consistency.py` と `scripts/common/publish_docs.sh` の `UnityMacPlugin` は、DocC とブリッジの文書と一緒に段階 3 で外す。

ランナーの自己テスト（`python3 -m unittest scripts/mac/tests/test_mac_ui_runner.py`、この Mac では偽の口だけ）: 213 件、成功（skip 8）。直す前は、0e で監査の木が変わったため `test_the_repository_table_is_bound_to_the_tree` が 1 件落ちていた。`MacLibrary` の scheme は直した後も clean・whole-module で警告 0。

### 3.8 単体テストの監査（U-29）のやり直し（2026-11-29、0e のコミット `91cca1be` の後）

U-29 の観点（hostless の `MacLibraryTests` のうち、この Mac の私物（一般の貼り付け板、通知センターと通知の許可、画面、ファイル、LaunchServices、defaults、本物の共有のサービス）に触れないと読んで言える suite だけを `suites` に載せる。既定の範囲を使う呼び出しを人が確かめる）で、0e で本文か依存する実装が変わった suite と、足した 2 つの suite を読み直した。`MacLibraryTests` に `TEST_HOST` は無い（hostless）。Clipboard の実装は 0e で変わっていないので、Clipboard の suite（載せたものも `notListed` も）の判断は 0d のまま。

| suite | 判断 | 読んだこと |
|---|---|---|
| `NotificationCategoryUseCasesTests`、`NotificationDispatchUseCasesTests`、`NotificationQueryUseCasesTests`、`NotificationScheduleUseCasesTests` | `suites`（そのまま） | use case は repository しか呼ばず、渡すのは `MockNotificationRepository` だけ。0e の変更は、モックの状態を `Mutex` に入れたことと、完了の値を `Captured`（同じモックのファイルにある）で受けることだけ |
| `MacShareManagerTests` | `suites`（そのまま） | `MacShareManager(repository:)` は `ShareRepositoryImpl` も `SharePickerPresenter` も作らない。0e で足した 3 件は global のキューから呼び、`MainThreadCallRecorder` で呼ばれたスレッドを記録するだけ。空の `items` は use case で repository の前に失敗する |
| `ShareUseCasesTests` | `suites`（そのまま） | `MockShareRepository`（0e で main actor に）だけ |
| `ClipboardDocumentationTests`、`ClipboardLogAuditTests` | `suites`（そのまま） | `#filePath` から `MacLibrary/Clipboard` のソースを読むだけ（3.7 でブリッジのソースを読まなくなった） |
| `MacNotificationManagerTests`（0e で足した） | **`suites`**（3.7 では `notListed` に置いていた） | `MacNotificationManager(repository:)` にモックを渡すだけ。`shared` も `setup()` も `NotificationRepositoryImpl` も通らないので、`UNUserNotificationCenter` にも通知の許可にも届かない。`requestPermission`・`setBadgeCount` もモックに行く（Dock のバッジに触れる分岐は `NotificationRepositoryImpl` の中）。`openNotificationSettings`（`NSWorkspace`）は呼ばない。handler の設定は `Mutex` に書くだけ |
| `MacDialogManagerTests`（0e で足した） | **`suites`**（3.7 では `notListed` に置いていた） | `MacDialogManager.shared` に構成の誤り（タイトルが空、ボタンが無い、既定のボタンが 2 つ、`showOpenDialog` のタイトルが空）だけを渡す。`showDialog`・`showOpenDialog` は main キューの block の前で戻るので、`NSAlert`・`NSOpenPanel`・`NSSavePanel` を作らず、画面に何も出ない。`shared` の `init` はログだけ。3.7 で外したのは「確かめが通ったら alert が出うる」という用心だったが、読んだ今の実装では通らない。実装が変われば `treeHash` が変わり、表は失効する |
| `SharePickerPresenterTests` | `notListed`（そのまま） | 0e で `SharePickerPresenter` が main actor になったが、50 ms の固定の待ちで本物の Mail の作成を防いでいる形は同じ |

照らし直したもの:

- `allowed` の語と数: 載せた 22 の suite と 5 つの helper（`Mock*.swift`）の語の数は、今のファイルと表で一致した（`audit_state` に、仮のレビューを入れた表を渡して確かめた: 22 の suite が選ばれ、問題は 0）。0e で変えた・足したファイルには、照らす語（`NSPasteboard.general`、`.general`、`UNUserNotificationCenter.current`、`MacNotificationManager.shared`、`NSSharingService`、`MacShareManager.shared`、`NSWorkspace`、`TEST_HOST` など）が 1 つも無い
- `helpers`: ランナーは `**/Mock*.swift` だけを helper として語を照らす（`AUDIT_HELPER_GLOB`）。0e で足した `MainThreadCallRecorder.swift` はこれに当たらないので、表の `helpers` には入れていない（入れると「missing」になる）。語の照らしの外だが、`treeHash` の木に入っているので、変われば表は失効する。照らす範囲を広げるかは、次のレビューで決める
- `treeHash` を今の木で取り直した。`auditedAt` 2026-11-29、`auditedBy` は `Claude (stage 0e re-audit)`、**`review` は null**（表が変わったので、0d の Codex のレビューは失効した。別のモデルのレビューは親が頼む）。レビューが入るまで、`--where mac` の単体テストは 0 件（ランナーの `_audit_for` の問題はレビューが無いことの 1 つだけ）
- 表は `suites` 22（0d の 20 に、足した 2 つ）、`notListed` 11（0d と同じ）
- ランナーの自己テスト（`python3 -m unittest scripts/mac/tests/test_mac_ui_runner.py`）: 213 件、成功（skip 8）

#### 3.8.1 監査のやり直し（2 回目、監査表のレビュー v3 の後）

6.1 の直し（`ClipboardLogAuditTests`、`MacDialogManagerTests`、`MacDialogManager.swift` のコメントと DocC）の後に、変えた suite を読み直した。

| suite | 判断 | 読んだこと |
|---|---|---|
| `MacDialogManagerTests` | `suites`（そのまま） | 足した 2 件は、値の無い systemSymbol のアイコンで `validateDialogOptions` → `validateIconConfiguration()` の表示の前の検査で失敗する（`createImage()` を通らず、画像も alert も作らない）。失敗は main キューに積むだけ。理由に「アイコンの検査の失敗」を足した |
| `ClipboardLogAuditTests` | `suites`（そのまま） | 読むのは `MacLibrary/Clipboard` のソースだけ。root の確かめと下限を 1 root に合わせた。理由に「1 つの root を名指しで確かめる」を足した |
| `ShareItemConverterTests` | `suites`（そのまま） | ソースは変えていない。理由を C-1 のとおり直した |

`MacDialogManager.swift` はコメントと DocC だけの変更で、コードは変わっていない。照らす語は足したテストにも直したテストにも無い（載せた 22 の suite と 5 つの helper で一致。仮のレビューを入れた表で 22 が選ばれ問題 0）。`treeHash` を取り直し、`review` は null のまま（ランナーの問題はレビューが無いことの 1 つだけ）。2 つの scheme は Xcode 26.6 と 26.3 で clean・whole-module で組め、警告 0。ランナーの自己テスト 213 件、成功（skip 8）。テストはこの Mac では流していない（VM で流す）。`@Test` の数は 328 → 330（+2）。

## 4. 警告を直したもの

`migration` の案 C と iOS の 0e の決定（完了を main で返し、`@MainActor @Sendable` にする）に沿った。**`@unchecked Sendable`、`nonisolated(unsafe)`、`@preconcurrency` は使っていない**。`MainActor.assumeIsolated` を 3 か所で使った（4.1 の 1 か所と 4.3 の 2 か所。どれも AppKit が main で呼ぶ delegate の中で、外れたら止まる実行時の確かめ）。`shared` に `@MainActor` は付けていない（0f）。1b の作業（層の分け方、Dialog の結果の型、エラーの case、ログの規則、category の FIFO）には手を付けていない。

### 4.1 Dialog（`Dialog/MacDialogManager.swift`、`Dialog/IconConfiguration.swift`）

| 変更 | 理由（前の警告） |
|---|---|
| `MacDialogManager` を `public final class ...: NSObject, Sendable` に | `static let shared`（1 件）、`DispatchQueue.main.async` に `self` を渡す（`sending 'self'` と capture）。`Sendable` のクラスは `final` が要る。`init` は `private` で、もとから外のモジュールは継承できない（`@_hasMissingDesignatedInitializers`）ので、`final` は利用者に影響しない |
| `helpButtonHandler` を `@MainActor private var` に | 書くのは `DispatchQueue.main.async` の中、読むのは `alertShowHelp(_:)`（どちらも main）。main actor に置くと、`Sendable` のクラスにも変えられる状態を持てる |
| 7 つの `show...` の完了を `(@MainActor @Sendable (Result<..., DialogError>) -> Void)?` に | 0e の行。`completion` を `DispatchQueue.main.async` に渡す capture と `sending`（3 件 × 2）。完了はもとから main の block の中で呼んでいた |
| `executeDialog`・`executeOpenDialog`・`executeSaveDialog` を `@MainActor private func` に | 76 件（main actor のプロパティ）と 7 件（main actor のメソッドと初期化子）。3 つとも `DispatchQueue.main.async` の block の中から同期に呼ばれる（Swift は `DispatchQueue.main.async` の closure を main actor に隔離されたものとして扱う）ので、呼び出しは変わらない |
| `DialogButton`、`DialogOptions`、`DialogResult`、`OpenDialogOptions`、`OpenDialogResult`、`SaveDialogResult`、`IconConfiguration` とその 4 つの enum に `Sendable` | `options` を `DispatchQueue.main.async` に渡す（capture と `sending`、2 件 × 2）。どれも値型で、中身もすべて `Sendable`（`DialogOptions.accessoryView` の `NSView` は main actor のクラスなので `Sendable`） |
| 表示の前の失敗（タイトルが空、ボタンが無い、既定のボタンが 2 つ以上、アイコンの設定の誤り。`showDialog` と `showOpenDialog`）を `DispatchQueue.main.async` で返す。`validateDialogOptions` は完了を受け取らず、`DialogError?` を返す形に | 完了の型が `@MainActor` になったので、呼び出し元のスレッドで同期に呼べない。4.4 の動作の変更 |
| `alertShowHelp(_:)` の中を `MainActor.assumeIsolated { }` で包んだ | SDK の要求は `NS_SWIFT_UI_ACTOR`（main actor）で、AppKit は main で呼ぶ。宣言に `@MainActor` を付けると公開の宣言が変わるので、宣言は nonisolated のまま main actor の状態を読む |
| DocC の「Thread Safety」を書き直した | どのスレッドから呼べるか、`runModal()` で main キューが閉じるまで捌かれないこと、完了がいつも main で 1 回・非同期に来ること、型の意味 |

**`runModal()` に入る経路は変えていない（D-8）**。前も後も、`show...` は呼び出し元のスレッドから `DispatchQueue.main.async` で main に 1 回移り、その block の中で同期に `execute...` を呼び、そこで `runModal()` に入る。`Task { @MainActor }` や `@MainActor async` から入る形にはしていない。`@MainActor` を付けたのは block の中から同期に呼ぶ private の関数だけで、main actor への非同期の hop は 1 つも増えていない。

### 4.2 Notification

| ファイル | 変更 | 理由（前の警告） |
|---|---|---|
| `Domain/Model/` の 7 つ（`ActiveNotification`、`NotificationAuthorizationStatus`、`NotificationAction`、`NotificationCategory`、`NotificationContent`、`NotificationTrigger`、`ScheduledNotification`） | `Sendable` を付けた | 値型で、中身もすべて `Sendable`（macOS の `userInfo` は `[String: String]` なので、iOS の `sending` は要らない）。`content` と結果の配列を `@Sendable` の closure に渡す |
| `Application/Port/NotificationRepository.swift` | `NotificationRepository: Sendable`。6 つの完了を `@escaping @Sendable` に | `Sendable` の Manager と use case が持つ。完了は `UNUserNotificationCenter` の `@Sendable` の完了の closure の中から（決まっていないキューで）呼ばれる |
| `Application/UseCase/` の 5 つ | `: Sendable`。完了を `@Sendable` に | 同上。`NotificationCategoryUseCases` の `registeredCategories`（`var`）は `Mutex`（`Synchronization`。macOS 15 から）に入れ、読む・変える・`setCategories` を 1 回の lock の中で行う（前は呼び出し元のスレッドで守りなしに読み書きしていた。1 つのスレッドから呼ぶ限り動作は同じ。FIFO の直しは 1b） |
| `Data/Repository/NotificationRepositoryImpl.swift` | 保持していた `center` を消し、操作のたびに `UNUserNotificationCenter.current()` を読む（private の computed property）。**`init(center:)` の宣言は残し、引数は使わない**（DocC に書いた）。完了を `@Sendable` に | `UNUserNotificationCenter` は SDK で `Sendable` でない（ヘッダーにも apinotes にも注釈が無い）。`init` は使えない（`NS_UNAVAILABLE`）ので、渡せる値は `.current()` だけで、意味は変わらない。iOS は `init()` に変えたが、macOS は公開の宣言を変えない形にした（0e で変えてよい公開の範囲を完了と handler の型に絞るため） |
| `Presentation/Permission/NotificationPermissionHelper.swift` | `: Sendable`。3 つの完了を `@MainActor @Sendable` に | 3 つとも main で返す（`DispatchQueue.main.async`）。capture と `sending`（10 件） |
| `MacNotificationManager.swift` | `NSObject, Sendable`。11 の操作の完了を `@MainActor @Sendable` に。`onActionReceived`・`onTextInputActionReceived` と 2 つの `set...Handler` の handler を `@MainActor @Sendable` に。2 つのプロパティは 1 つの `Mutex` で守る computed property に。DocC にスレッドの節 | `static let shared`、capture と `sending`（27 件）。handler はもとから `didReceive` の中で `DispatchQueue.main.async` に積んで呼んでいた（iOS は同期に呼ぶので `@Sendable` だけだった）。プロパティはアプリが書き、delegate のコールバックが読むので、`Sendable` にするには守りが要る |

delegate の 2 つのメソッド（`willPresent`・`didReceive`）の振る舞いと、`didReceive` が handler を main に積む形は変えていない。`setup()` も変えていない。

### 4.3 Share

| ファイル | 変更 | 理由（前の警告） |
|---|---|---|
| `Domain/Model/` の 3 つ（`ShareContent`、`ShareItem`、`ShareResult`）、`Application/UseCase/` の 3 つの use case | `Sendable` を付けた | 値型で中身もすべて `Sendable`。`content` を `Task { @MainActor }` に渡す、`ShareResult` を main actor の実装から返す（サンプルの 3 件もこれで消えた。サンプルのソースは変えていない） |
| `Application/Port/ShareRepository.swift` | `ShareRepository: Sendable` | `Sendable` の `MacShareManager` が持つ |
| `Presentation/SharePickerPresenter.swift` | `SharePickerPresenting: Sendable` にし、3 つの要求を `@MainActor` に。`SharePickerPresenter` を `@MainActor final class` にした。`init` は `nonisolated`。`NSSharingServicePickerDelegate` の 3 つのメソッドは `nonisolated` にし、状態を読む所だけ `MainActor.assumeIsolated` で入る | Swift 6 で止まる 5 件（`[Any]` を main actor の実装へ送る、`ShareResult` を返す）。要求を `@MainActor` にすると、`ShareRepositoryImpl` が作ったばかりの `[Any]` を渡すことを region-based isolation が確かめる（iOS の 3.1 と同じ）。`continuation` と `excludedServiceTitles` は main actor に置く。`NSSharingServiceDelegate` は SDK で `NS_SWIFT_UI_ACTOR` なのでそのまま合う。`NSSharingServicePickerDelegate` は SDK で注釈が無い（nonisolated の同期の要求）ので、main actor のメソッドでは満たせない。AppKit は main で呼ぶ（前のコメントにも書かれていた）ので、`assumeIsolated` で確かめて入る（外れたら止まる。前は守りなしに読み書きしていた） |
| `Data/Converter/ShareItemConverter.swift` | 保持していた `FileManager` を消し、`FileManager.default` をその場で使う。`init(fileManager:)` → `init()`（internal） | `ShareItemConverter` を `Sendable` にするため（`FileManager` は `Sendable` でない）。`fileManager` を渡す呼び出し元はテストを含めて無かった。iOS の 3.1 と同じ |
| `MacShareManager.swift` | `NSObject, Sendable`。2 つの callback 版の `completion` を `(@MainActor @Sendable (Bool, Bool, String?, String?) -> Void)?` に。DocC に型の意味 | `static let shared`、capture と `sending`。完了はもとから `Task { @MainActor in }` の中で呼んでいた |

### 4.4 動作の変更

| 変更 | 前 | 後 |
|---|---|---|
| Dialog の表示の前の失敗（`showDialog` のタイトルが空・ボタンが無い・既定のボタンが 2 つ以上・アイコンの設定の誤り、`showOpenDialog` と、それを呼ぶ 4 つの便利なメソッドのタイトルが空）の完了 | 呼び出し元のスレッドで、`show...` が戻る前に同期に呼ばれていた | main キューに積んで、`show...` が戻った後に非同期に呼ばれる（どのスレッドから呼んでも main で 1 回）。ほかの Dialog の完了と同じ扱いになった。main キューの順序は表示の block と同じ FIFO |
| Dialog の `validateDialogOptions` のログ | - | `[validateDialogOptions] options: ...` の 1 行が増えた（ログの規則） |
| `SharePickerPresenter` の初期化のログ | - | `[init]` の 1 行が増えた（`override` の関数のログの規則） |
| `NotificationCategoryUseCases` | 守りなし | `Mutex` の中で読み書き（1 つのスレッドから呼ぶ限り同じ） |
| `NotificationRepositoryImpl` | 作ったときの center を保持 | 操作のたびに `current()` を読む（同じ center） |

ほかの動作は変えていない。Notification と Share の完了と handler は、前から全経路で main で、非同期に返っていた（Notification は `DispatchQueue.main.async`、Share は `Task { @MainActor }`）。**サンプル（`MacLibraryExample`）のソースは 1 行も変えていない**（完了の型が `@MainActor` になったので、SwiftUI の view の中で書いた完了のコードはそのまま通る）。

## 5. 公開 API の差分（swiftinterface）

置き場所: `results/swiftinterface/`（iOS と同じ形）。

| ファイル | 中身 |
|---|---|
| `MacLibrary-before-0e-7bcbd341.swiftinterface` | 0e の前（コミット `7bcbd341`）。`dist/1.14.0/mac` の 1.3.0 と差 0 |
| `MacLibrary-after-0e.swiftinterface` | 0e の後 |
| `2026-11-29-stage0e.diff` | 上の 2 つの `diff -u`（179 行の増減） |

| 宣言 | 前 | 後 | 利用者への影響 |
|---|---|---|---|
| 完了（Dialog 7、Notification の Manager 11、`NotificationPermissionHelper` 3、Share 2） | `((...) -> Void)?` / `@escaping (...) -> Void` | `@MainActor @Sendable` が付く | **破壊的**（型が変わる）。0e の行の範囲。Swift 5 の minimal では警告も出ない。complete / Swift 6 では、`Sendable` でない値を捕まえた closure が警告 / エラーになる。closure の本体は main actor に隔離される |
| 通知の action handler（`onActionReceived`、`onTextInputActionReceived`、`setActionReceivedHandler`、`setTextInputActionReceivedHandler`） | `(...) -> Void` | `@MainActor @Sendable (...) -> Void` | 同上。2 つのプロパティは interface では `{ get set }` の computed property（ソースは変わらない）。interface ではこの 2 つが `#if compiler(>=5.3) && $NonescapableTypes` の中に出る（`Mutex` を使う computed property のため。Xcode 26.3・26.6 は満たす） |
| `NotificationRepository` の 6 つの完了、それを実装する公開の `NotificationRepositoryImpl` の 6 つのメソッドの完了、5 つの use case の 8 つの完了 | `@escaping (...) -> Void` | `@escaping @Sendable (...) -> Void` | **破壊的**（型が変わる）。main で返す約束が無い層なので `@MainActor` は付けない。ブリッジのために公開している層（企画 4 章。1b で消すか決める） |
| `protocol NotificationRepository`、`protocol ShareRepository` | 適合無し | `: Sendable` | **破壊的**。利用者が自分で適合させた型は `Sendable` が要る（Swift 5 + complete では警告、Swift 6 ではエラー） |
| `MacDialogManager` | `public class ...: NSObject` | `final public class ...: NSObject, Sendable` | 足しただけ（もとから外のモジュールで継承できない）。interface では各メソッドに `final` が付き、`alertShowHelp` から `dynamic` が消える |
| `MacNotificationManager`、`MacShareManager`、`NotificationPermissionHelper`、5 つの use case、Share の 3 つの use case、Dialog・Notification・Share の値型 21 個（4.1〜4.3） | 適合無し | `: Sendable` | 足しただけ |
| `swift-module-flags` | - | `-enable-upcoming-feature StrictConcurrency` が増えた | 3.4 による。interface から組み直す利用者のコンパイラにも同じ引数が渡る |
| `import Synchronization` | - | 増えた | macOS 15 の SDK で組む利用者には影響しない（最小 macOS は 15.0） |

`NotificationRepositoryImpl.init(center:)` の宣言は変わっていない（4.2）。

**決定（2026-11-29、親。推奨のとおり）**: 上の表のうち、(a) 2 つの公開の protocol への `Sendable`、(b) 公開の use case と repository の完了の `@Sendable`（main で返さない層）、(c) 値型・クラスへの `Sendable` の適合と `MacDialogManager` の `final`、と `NotificationRepositoryImpl.init(center:)` の扱い（宣言を残して引数を使わない）は、0e の範囲に入れる（iOS の 0e と同じ形。2.0.0 の破る変更の内）。4.4 の Dialog の表示の前の失敗の届き方の変化（同期 → main の非同期）も受け入れる（完了を main で返す方針の帰結）。企画 4.1 には書き足さない（設計書でまとめる）。利用者に見える変更は 5.1 に集める。

### 5.1 2.0.0 の移行ガイドに書くこと（0e の分）

| 変更 | 利用者がすること |
|---|---|
| 完了の型に `@MainActor @Sendable` が付く（Dialog の 7 つの `show...`、`MacNotificationManager` の 11 の操作、`NotificationPermissionHelper` の 3 つ、`MacShareManager` の callback 版の 2 つ） | Swift 5 の minimal ではそのまま組める。complete / Swift 6 では、完了の closure が `Sendable` でない値を捕まえると警告 / エラーになるので、捕まえる値を `Sendable` にするか、main actor の状態を使う形にする。closure の本体は main actor に隔離されるので、main actor の状態をそのまま使える（`MainActor.assumeIsolated` などで包み直さなくてよい） |
| 通知の action handler（`onActionReceived`、`onTextInputActionReceived`、`setActionReceivedHandler`、`setTextInputActionReceivedHandler`）に `@MainActor @Sendable` が付く | 上と同じ。2 つのプロパティはどのスレッドから読み書きしてもよくなった |
| `NotificationRepository`、公開の実装クラス `NotificationRepositoryImpl`（6 つのメソッド）、5 つの通知の use case の完了に `@Sendable` が付く（main で返す約束は無い） | これらを直に呼ぶ・実装する利用者は、完了を `@Sendable` にする。`NotificationCategoryUseCases` は lock の中で `setCategories` を呼ぶ（lock は再入できない）ので、自分で実装した `NotificationRepository` の `setCategories` の中から同じ use case を呼ばない（止まる） |
| `protocol NotificationRepository`、`protocol ShareRepository` が `Sendable` を継ぐ | 自分で適合させた型は `Sendable` にする（Swift 5 + complete で警告、Swift 6 でエラー） |
| `MacDialogManager` が `final` になる | 影響なし（もとから外のモジュールで継承できない）。interface の表現だけが変わる |
| 値型 21 個（Dialog・Notification・Share）、`MacDialogManager`・`MacNotificationManager`・`MacShareManager`・`NotificationPermissionHelper`・通知の 5 つと Share の 3 つの use case が `Sendable` になる | 足しただけ。スレッドや task の間で渡せる |
| `NotificationRepositoryImpl.init(center:)` の `center` を使わない | 影響なし（渡せる値はもとから `.current()` だけ） |
| Dialog の表示の前の失敗（タイトルが空、ボタンが無い、既定のボタンが 2 つ以上、アイコンの設定の誤り）が、呼び出し元のスレッドで同期にではなく、main キューで `show...` が戻った後に届く | 失敗が呼び出しの中で同期に返ることを前提にした書き方（呼んだ直後に結果の変数を読むなど）は、完了の中で扱う形に直す。表示した後の完了と同じく、いつも main で 1 回、非同期に届く |
| interface の `swift-module-flags` に `-enable-upcoming-feature StrictConcurrency`、`import Synchronization` が増える | Xcode 26.3 以上（D-16）で組む利用者には影響しない |
| `UnityMacPlugin` がワークスペースから外れ、ビルドのスクリプトの `-m UnityMacPlugin` は断られる。2.0.0 の途中の版では Unity のブリッジ（`unity-mac-native-toolkit-*.xcframework`）を作らない | ソースは段階 3 まで参照のために `mac/UnityMacPlugin/` に残る。1.x のブリッジが要るときはタグ `1.14.0` から組む。2.0.0 では C ABI（`mac-native-toolkit-capi-*`）に替わる（段階 3） |


### 5.2 0f の下調べ（コードは変えていない）

#### 5.2.1 Swift 6 の言語モードにしたときの新しいエラーの見込み

0e の後の木（HEAD `7bcbd341` に 0e の変更を当てたもの）で、`SWIFT_VERSION=6.0` をコマンドラインで渡し、2 つの scheme を clean・whole-module の `build-for-testing` で組んだ（Xcode 26.6 と 26.3。scratchpad。コードは変えていない）。

| ターゲット | Xcode 26.6 | Xcode 26.3 |
|---|---|---|
| `MacLibrary`、`MacLibraryTests` | エラー 0、警告 0（`TEST BUILD SUCCEEDED`） | エラー 0、警告 0 |
| `MacLibraryExample`、`MacLibraryExampleTests` | エラー 0、警告 0（app と `.xctest` ができた） | エラー 0、警告 0 |
| `MacLibraryExampleUITests` | エラー 2、警告 308（コマンドラインの上書きが UI テストのターゲットにも当たったため。0f でも Swift 5 のまま残す D-14 の例外なので、0f の対象の外） | エラー 2 |

UI テストの 2 件は `Support/OtherApps.swift:92` と `Support/SampleApp.swift:438` の「main actor-isolated default value in a nonisolated context」（作業ツリーの別の作業の変更を含む木で測った）。**見込み: 0f の言語モードの切り替えで、コンパイルのエラーは出ない**（0e の前は `MacLibrary` が 8 件のエラーで止まっていた。調査 d の C）。0f の作業は、プロジェクトの設定（UI テストのターゲットだけ `SWIFT_VERSION = 5.0` を残す）、Swift 6 で入る 13 個の upcoming feature の影響の確かめ（3.4 の注意）、下の実行時の検査が中心になる。

#### 5.2.2 `@MainActor` のクラスを main 以外で手放す経路（知見 8）

`MacLibrary`・テスト・サンプルの `@MainActor` のクラス（`@MainActor` の struct とテストのスイートは除く）:

| クラス | `deinit` | 作る所・持つ所 | main 以外で手放されうるか |
|---|---|---|---|
| `SharePickerPresenter`（0e で `@MainActor` に） | 無い（`NSObject` の既定） | `nonisolated init`。`ShareRepositoryImpl` の既定の引数で作り、`MacShareManager.shared` が持つ（手放さない） | **ある**: `SharePickerPresenterTests`（`@MainActor` でない struct）が作り、協調のスレッドで手放す。`MacShareManager(repository:)` を使うテストはモックなので作らない。0f で最初に見る |
| `ClipboardPasteContainerView`（`NSView`） | ある。`MainActor.assumeIsolated { onCancel(handle) }`（main 以外で呼ばれたら止まる） | `PasteButtonFactory`（main actor）が作り、SwiftUI / AppKit の view の階層が持つ | 普段は無い（AppKit が main で手放す）。テストは `PasteButtonLifetimeTests`（`@MainActor`）。view を main actor の外の task に持ち出す経路が無いかを 0f で見る |
| `ClipboardChangeMonitor` | ある。nonisolated の `deinit` から `pollTask?.cancel()` と `activeObservers.removeAll()`（`Sendable` なものだけ） | `MacClipboardManager`（main actor）が持つ | 持ち主が main actor なので普段は無い。`deinit` は main の外で走っても安全な形に書かれている |
| `ClipboardSystemCoordinator`、`LazyProviderRegistration`、`ClipboardPasteLoader`、`ClipboardRepositoryImpl`、`ClipboardTypeIdentifierValidator`、`ClipboardChangeTracker`、`MacClipboardManager`（`shared`） | 無い | どれも main actor の持ち主から作る | テストは `@MainActor` のスイートから作る。0f で確かめる |
| テストの `MockShareRepository`（0e で `@MainActor` に）、`MockClipboardRepository`、`MockClipboardTypeIdentifierValidating`、`MockClipboardPromiseRegistry` | 無い | `@MainActor` のスイートの中で作る | 無い見込み |
| サンプルの `NotificationEventViewModel`（`ObservableObject`） | 無い | SwiftUI の view が持つ | 無い見込み |

Swift 6 で入る `DynamicActorIsolation` は、Objective-C から呼べる `@MainActor` のメソッド（`SharePickerPresenter` の `NSSharingServiceDelegate` の 3 つ、`ClipboardPasteContainerView` の AppKit の override など）に、main で呼ばれたかの実行時の検査を足す。AppKit がこれらを main 以外で呼べば止まる。0e で入れた `MainActor.assumeIsolated` の 3 か所（4.1・4.3）も、main 以外なら止まる。**0f で流すもの**: Swift 6 にした後の `MacLibraryTests` 全件（とくに `SharePickerPresenterTests`）と、Share（ピッカーとサービス）・Dialog のヘルプのボタン・Clipboard の貼り付けのボタンの UI テストを VM で。iOS で止まった形（`@MainActor` のクラスを main 以外で手放す）が出たら、`isolated deinit`（Swift 6.2）か、テストを `@MainActor` にする直しを比べる。

## 6. 残っていること

- **単体テストの監査（U-29）の別のモデルのレビュー**: 監査をやり直した（3.8）。`review` は null で、別のモデルのレビューを通すまで `--where mac` の単体テストは 0 件（親が頼む）
- 0f: 下調べは 5.2。言語モードの切り替えでコンパイルのエラーは出ない見込み。実行時の検査の確かめが残る
- 0e・0f の後の 1a-6 の測り直し（企画の 0f の行）。0e では `runModal` に入る経路を変えていない（4.1）
- ヘルプのボタンのある alert では、完了がヘルプを押したときと閉じたときの 2 回以上呼ばれる（`helpButtonHandler`）。前のままで、1b の Dialog の結果の型で扱う（D-8 の「ヘルプのボタンは完了でなくイベントにする」）
- 企画 4.1 は書き足さない（設計書でまとめる。5 章の決定。企画 4.1 の文もそう直した）。8.3 の表と README の状態の行の更新は、0e を終えたときに親がまとめて行う
- ~~コミットは VM の 75 件の後~~ → 済んだ: 75 件は 26 の VM で通り（冒頭のリンク）、`scripts/` から外し（3.7）、0e は `91cca1be` でコミットした
- **1b で扱う（レビュー v1 の Claude B-2）**: `NotificationRepositoryImpl` の 5 つの操作（`requestAuthorization`・`getAuthorizationStatus`・`add`・`getScheduled`・`getDelivered`）は `[weak self]` と `guard let self else { return }` を使うので、通知センターの callback の前に repository が解放されると完了が届かない。manager は repository を強く持つので manager の経路では起きない。公開の `NotificationRepositoryImpl` を一時の値で直に呼ぶと起きる。0e の前からある形。0e で repository は状態を持たない型になったので、`[weak self]` は何も守っていない（`TAG` だけを捕まえる形にできる）。ブリッジのための公開の整理（企画 4 章）と一緒に扱う

### 6.1 レビュー v1 から 0f の始めに回すとしたもの → 0e で入れた（2026-11-29）

単体テストの監査表のレビュー v3（Codex。A 0・B 1・C 1）の B-1 でソースを直すことになったので、監査をもう一度回すのを 1 回で済ませるため、0f の始めに回した 4 件も同じ回に入れた（親の指示）。

| # | 出どころ | 入れたこと |
|---|---|---|
| 1 | 0e レビュー v1 の Claude C-1 | `MacDialogManager.alertShowHelp(_:)` の前のコメントを、宣言は SDK の要求から main actor と推論される（swiftinterface は前も後も `@MainActor @preconcurrency`）、`assumeIsolated` は実行時の確かめとして残す、に直した |
| 2 | 同 Claude C-4 | `MacDialogManager` の型の DocC の「main キューは閉じるまで捌かれない」を、1a-6 で測った結果（`results/2026-11-22-macos-c-abi-stage0a-working-notes.md` の 2 章）を指す書き方にした（main キューと main actor の仕事が閉じるまで待つ） |
| 3 | 同 Codex B-1 | `MacDialogManagerTests` に 2 件を足した: 不正なアイコンの設定（値の無い `IconConfiguration(type: .systemSymbol)`）と有効なタイトル・ボタンで、background から呼んで `.invalidConfiguration` が main で 1 回届く / main actor から呼んで `showDialog` が戻った後に届く。表示の前の検査で失敗するので、alert も画像も作らない |
| 4 | 同 Codex C-1 | `MacDialogManager` の DocC の「全経路で 1 回」を、「終わりの結果は 1 回。`showsHelp` ではヘルプを押すたびに同じ完了に届くので、複数回呼ばれうる（イベントに分けるのは 2.0.0 で予定）」に直した |

あわせて直したもの（監査表のレビュー v3）:

- **B-1**: `ClipboardLogAuditTests.auditHasSubjects` が、ブリッジを外した後も 2 つの root と、2 つの root で測った下限（42 ファイル・170 式）を求めていた（1 root では必ず落ちる形。テストは流していないので、落ちたのを見たのではなく読んで分かった）。root の集合を `["MacLibrary/MacLibrary/Clipboard"]` と名指しで比べ、各 root がファイルを出すことを確かめる形にし、下限を今の 1 root の実測（41 ファイル・149 式。テストと同じ数え方を Python で写して数えた）のすぐ下の 40・140 にした。対象の欠けを見つける意味（root が消える・ファイルや呼び出しがまとめて消える）は保つ
- **C-1**: 監査表の `ShareItemConverterTests` の理由に、UUID 付きの名前の一時ファイルに合成のデータを書いて `defer` で消す 2 件と、存在しない合成のパスで失敗を確かめる件があり、利用者のファイルを列挙も読みもしないことを書いた

## 7. 確かめたこと（この Mac ではビルドだけ）

| 確かめ | 結果 |
|---|---|
| 2 つの scheme（`MacLibrary`、`MacLibraryExample`）を clean・whole-module で、Xcode 26.6 と 26.3 | 4 回とも `TEST BUILD SUCCEEDED`、エラー 0、警告 0（5 つのターゲットすべて。Swift 以外の警告も 0） |
| build setting の差分（3.6） | 意図した差だけ |
| `swiftc` の意味に効く引数（3.6） | 意図した差だけ |
| swiftinterface の型検査（Xcode 26.3 と 26.6、前と後） | 4 回とも通った |
| `UnityMacPlugin` の Swift のコンパイル（3.1） | 通った（埋め込みの段はワークスペースの外なので止まった） |
| UI テストのフォルダーとサンプルのソース | 変えていない（閉じた形のソースの規則が読む識別子は同じ）。`scripts/` は 75 件の後に変えた（3.7） |

テストは流していない（この Mac で単体テストを流せるのは監査済みの suite だけで、0e のコードの変更で 0 件になる。VM は別の作業が使っている）。

### 7.1 テストの変更

| ファイル | 変更 |
|---|---|
| `MacLibraryTests/Share/Mock/MockShareRepository.swift` | `@MainActor` を付けた（`ShareRepository` が `Sendable` になったので、変えられる状態を持つモックを main actor に置く。iOS の 3.3 と同じ） |
| `MacLibraryTests/Share/MacShareManagerTests.swift`、`ShareUseCasesTests.swift` | スイートに `@MainActor`。`MacShareManagerTests` に 3 件を足した: background のスレッドから呼んで、完了が main で 1 回だけ来る（成功、`items` が空の早い失敗、サービスを名指しする形） |
| `MacLibraryTests/Notification/MockNotificationRepository.swift` | `NotificationRepository` の要求は同期の nonisolated なので、`@MainActor` にできない。スタブと回数を 1 つの `State` にまとめて `Mutex` に入れ、`@dynamicMemberLookup` でテストからは前と同じ書き方（`repo.shouldFail = true`）で読み書きする。`@Sendable` の完了が書いた値をテストが読むための `Captured<Value>`（`Mutex` の箱）を足した |
| `NotificationCategoryUseCasesTests`・`NotificationDispatchUseCasesTests`・`NotificationQueryUseCasesTests`・`NotificationScheduleUseCasesTests` | 完了が `@Sendable` になって、捕まえた `var` に書く形が警告になった（17 件）ので、`Captured` に替えた。確かめる内容は同じ |
| `MacLibraryTests/MainThreadCallRecorder.swift`（新） | background のキューから操作を始め、完了の呼ばれた回数と main だったかを記録する。最初の呼び出しの後 200 ms 待って 2 回目も見る |
| `MacLibraryTests/Notification/MacNotificationManagerTests.swift`（新） | 12 個（引数付きを含めて 17 ケース）: `show`（成功・失敗・検査の失敗）、`update`、`schedule`（成功・失敗）、`getScheduled`、`getDelivered`、`requestPermission`（成功・失敗）、`getAuthorizationStatus`、`registerCategory`（成功・検査の失敗）、`removeCategory`、`setBadgeCount`（成功・失敗）の完了が main で 1 回だけ来る。action handler を別のスレッドから設定できる。モックを使うので通知センターに届かない。`openNotificationSettings` はシステム設定を開くので入れていない |
| `MacLibraryTests/Dialog/MacDialogManagerTests.swift`（新） | 5 個: 表示の前の失敗（タイトルが空、ボタンが無い、既定のボタンが 2 つ、`showOpenDialog` のタイトルが空）の完了が background から呼んでも main で 1 回だけ来る。main actor から呼んだとき、完了は `showDialog` が戻った後に来る（4.4 の変更を固定する。前の版なら失敗する）。構成の誤りだけを使うので、alert もパネルも作らず、画面に何も出ない |

`@Test` の数は 308 → 328（+20。引数付きを数えると +25 ケース）。3.8.1 の 2 件を足して 330（+27 ケース）。新しいスイートは 3.8 の監査のやり直しで `suites` に載せた（レビュー待ち）。

### 7.2 VM で確かめてほしいこと

1. `MacLibraryTests` 全件（15 の VM と 26 の VM）。足した 27 ケースを含め全部通ること。0d の基準の件数とは +27 で合わない（iOS と同じく 0g の後の全件で基準を取り直す）
2. `MacLibraryExampleTests`（最小 macOS を 15.1 → 15.0 にしたので）
3. UI テスト（`test_mac.sh --where vm` と `--where vm26`）のうち Dialog・Notification・Share の機能と共通のもの。基準と比べて changed=0 であること。特に Dialog の入力の誤り（表示の前の失敗）を見るテストがあれば、完了が非同期になった（4.4）ことで結果の行の出方が変わらないか
4. 1a-6 の測り（出し方 A のまま）は 0f の後に流し直す（企画の 0f の行）。0e だけで流すなら、Dialog の間のほかの完了と取り消しの振る舞いが 0e の前と同じであること

## 8. VM の比べ（2026-11-29 昼。基準は取り直していない）

全件を 15 と 26 の VM で 1 回ずつ流し、0d の基準（15: `scripts/mac/baselines/test_mac.baseline.vm-15.8.3.json`、26: `scripts/mac/baselines/test_mac.baseline.vm26-26.6.2.json`）と比べた。どちらも `--where vm` / `--where vm26` の全件（`--baseline` なし）。

| VM | 流した木 | 件数 | 落ちた | changed | added | removed |
|---|---|---|---|---|---|---|
| 26（26.6.2、Xcode 26.6） | `91cca1be`（12:08 に渡した作業ツリー。0e の本体のみ） | 471 | 1 | 1 | 20 | 0 |
| 15（15.8.3、Xcode 26.3） | `a8fb3b2b`（監査の直し `11ef5730` を含む） | 470 | 0 | 0 | 22 | 0 |

- **26 の 1 件**: `MacLibraryTests/ClipboardLogAuditTests/auditHasSubjects`（passed → failed）。0e の直しの不備（plugin を外した後も 2 つの root を求めていた）で、OS の揺れではない。直しは `11ef5730` で入った。26 の回はその前の木を渡していたので、直しの後の `a8fb3b2b` の `mac/` を VM に写し、`MacLibrary` のスキームの単体テストだけを別に 1 回流した: 330 件すべて通った（`auditHasSubjects` を含む。Xcode 26.6、約 22 秒）
- **added**: 26 は 0e で足したテスト関数 20 個（`MacDialogManagerTests` 5、`MacNotificationManagerTests` 12、`MacShareManagerTests` 3。引数付きを数えると 25 ケース）。15 はそれに `11ef5730` の後の `MacDialogManagerTests` の 2 個（`showDialogInvalidIconCompletesOnMainOnceFromBackground`、`showDialogInvalidIconIsAsynchronousOnMain`）を足した 22 個。すべて通った
- **UI テスト**: 15・26 とも、Dialog・Notification・Share・Clipboard と共通のものがすべて通り、changed は 0。`MacLibraryExampleTests` も両方で通った
- **既知の OS の揺れ**（NotificationCenter がバナーを出さない判断。N11・N12）は、この 2 回では出なかった。落ちたテストだけを流し直す回は要らなかった
- **Dialog の表示前の失敗が main の非同期で届くこと（4.4）**: UI テストには、表示の前の失敗（タイトルが空、ボタンが無いなど）を押して結果の行を見るものが無い（`DialogUITests` の D1〜D17 は表示した後の完了だけ）。そのため、UI テストの上では変わって見えない。この振る舞いは、単体テストの `MacDialogManagerTests` の 7 個（26 は 5 個）が確かめていて、両方の VM で通った
