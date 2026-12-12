# macOS の C ABI 段階 2 の作業の記録

- 設計: `designs/2026-11-29-macos-c-abi-c-abi-design-part2.md`（以下「第 2 部」。2026-11-30 に決定、`b6143ab0`）
- 段取り: 第 2 部 13 章

## 1. TB-0 `MacLibrary` の変更（第 2 部 7 章。2026-11-30）

この Mac ではビルドと静的な確かめだけを行った（単体テストと UI テストは流していない）。VM の全件・ログの監査の Swift の試験・`treeHash` のレビューは、VM の係が空いてから親が手配する。

### 1.1 変えたもの

| 所 | 中身 | 第 2 部 |
|---|---|---|
| `MacNotificationManager` | `cancelScheduled(identifier:completion:)`・`cancelAllScheduled(completion:)`・`removeDelivered(identifier:completion:)`・`removeAllDelivered(completion:)`（今の 4 つの口に既定 `nil` の完了を足した。同じ名前の口を 2 つ並べると完了なしの呼び出しが曖昧になるため）。完了はシステムの同期の削除の呼び出しが戻った後に main で 1 回。bundle が無ければ何もせず `unavailableInProcess`。完了なしは今と同じ | MP2-10 |
| 同上 | `nonisolated public static var isDelegateInstalled`。`NotificationInstallState.process`（新、internal。単調な `Atomic`）を読み、`shared` を作らない。`shared` の installer だけがこの状態を使い、テストの installer は自分の状態を持つ | MP2-22 |
| `NotificationDelegateInstaller` | 入ったかの印を `NotificationInstallState` に移し、初期化で受ける（既定は新しい状態） | MP2-22 |
| `NotificationTrigger` | `public var isValid`（iOS と同じ規則: 時間の間隔で 0 以下・NaN、繰り返しで 60 秒未満だけ `false`。calendar はいつも `true`） | MP2-21 |
| `NotificationRepositoryImpl` | trigger を作る前に `isValid` を確かめ、偽なら `invalidTrigger`（通知センターを取る前）。Manager・deprecated の use case・repository のどの道でも断る。今成功している呼び出しは変わらない（偽の入力は前はシステムの例外で止まった） | MP2-21 |
| `MacShareManager` | `shareViaService(content:serviceName:presenter:completion:)` と `async throws(ShareError)` 版。ピッカーと同じ列と受付の規則（受け付けて完了していない Share があれば `alreadyInProgress`）、空の項目は `noValidItems`。前の名指しの 2 つの口（`shareViaService(content:serviceName:) async throws` と 1.x の完了の形 `share(content:serviceName:completion:)`）は deprecated（後者は親の答えで足した。メッセージは新しい完了の形を名指し）。列への積み方をピッカーと共通の `enqueue` にまとめた | MP2-20 |
| `ShareRepositoryImpl` | `performService(content:serviceName:presenter:serviceStarting:)`: ピッカーと同じ表示元の確かめ（`ShareAnchorResolver`。`.applicationModal` は `noPresenter`、`.foreground` で後ろなら `notForeground`）、項目の変換、サービスを始める直前に `serviceStarting`（ここで列の枠を返す） | MP2-20 |
| サンプル `ShareSampleView` | 名指しのサービスの 2 つのボタンを新しい口（`presenter: .keyOrMainWindow`）に移した（deprecated の警告を出さないため）。結果の文言は今と同じ | MP2-20 |
| Swift の設計書 | 3.3 の移行の表に 4 行、10.2 に MP2-16 の (4) の例外、20.4 に 1 行、付録 A に足した宣言 | 第 2 部 7 章 |
| 第 1 部 | 8 章「第 2 部に送るもの」を第 2 部の MP2-n に結んだ | 第 2 部 7 章 |

決めたこと: 1.x の完了の形 `share(content:serviceName:completion:)`（今のブリッジが使う形）も列に入らず前面を見ないので、親に尋ね、`async` の形と同じく deprecated にした（2026-11-30）。メッセージは `shareViaService(content:serviceName:presenter:completion:)` を名指しする。古い口をわざと確かめる `MacShareManagerTests` の 3 件と補助の関数は `@available(*, deprecated)` を付けて警告を抑えた。サンプルに古い口の呼び出しは無い。第 2 部 MP2-20・7 章、Swift の設計書 3.3・20.4・付録 A も合わせた。

### 1.2 足したテスト（流していない）

| 試験 | 中身 |
|---|---|
| `NotificationOperationTests.theRemovalsCompleteOnceOnMainAfterTheCall` | 4 つの削除の完了が main で 1 回ずつ、repository の呼び出しの後に、呼んだ順に来る |
| `NotificationOperationTests.theRemovalsWithoutAnAppBundleFailWithTheirCompletion` | bundle が無いと 4 つとも `unavailableInProcess` で、repository を呼ばない |
| `NotificationOperationTests.isValidIsFalseOnlyForTheTriggersTheSystemRaisesFor` | `isValid` の 11 の入力（0・負・NaN・無限大・0.5・59.9 と 60 の繰り返し・空と範囲外の calendar など） |
| `NotificationOperationTests.theRepositoryRefusesAnInvalidTriggerBeforeTheCenter` | NaN と繰り返しの 59.9 が `invalidTrigger` で、通知センターを 1 度も読まない |
| `NotificationDelegateInstallerTests.theInstalledFlagIsKeptInTheGivenState` | installer は渡した状態に印を付け、ほかの状態に触れない |
| `ShareRequestTests.aNamedServiceGoesThroughTheQueueAndCompletes` | 新しい名指しの口が列を通って結果を返す |
| `ShareRequestTests.aNamedServiceIsRefusedWhileAShareIsInProgress` | ピッカーが結果を待っている間の名指しは受付の時点で `alreadyInProgress`、ピッカーが終わった後は通る |
| `ShareRequestTests.aNamedServiceWithoutItemsFailsOnce` | 空の項目は `noValidItems` |

### 1.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、Xcode 26.6 と 26.3、ふつうと whole-module | 8 回ともエラー 0、警告 0 |
| swiftinterface | `results/swiftinterface/MacLibrary-after-2-tb0.swiftinterface`、差は `2026-11-30-stage2-tb0.diff`（`isValid`、`isDelegateInstalled`、削除の 4 つの口の完了、名指しの 2 つの口、前の名指しの 2 つの口の deprecated）。26.3 と 26.6 で型検査が通った |
| ログの監査（Python の写し） | 101 ファイル、537 の値で違反 0 |
| 監査表 | `ShareRequestTests`・`NotificationOperationTests`・`NotificationDelegateInstallerTests` の理由を直し、`treeHash` を取り直した（`72431635…`。1.x の完了の形の deprecated の後）。`review` は null。仮のレビューで 40 の suite が選ばれ問題 0 |
| ランナー | `check-sources` は通る。自己テストの落ちは列挙の fixture の 2 件だけ |

### 1.4 VM で流すべきテスト

- 単体テスト（`MacLibraryTests`）の全件。特に 1.2 の 8 件と、変えた所に関わる `MacNotificationManagerTests`・`NotificationDelegateInstallerTests`（全件。installer の状態を移したため）・`NotificationDelegateRouterTests`・`ShareRequestTests`・`MacShareManagerTests`・`ShareStageTests`・`ModalPresentationQueueTests`・`LibraryLogAuditTests`
- `MacLibraryExampleTests`（ST-05 など、サンプルの公開の操作の照らし）
- UI テスト: Share の名指しのサービスの行（S11 など。サンプルが新しい口に移り、列と表示元の確かめを通るようになった）と Share の全件、通知の削除と取り消しの行（N 系。完了なしの呼び出しは今と同じ）
- 監査表の `treeHash`（`72431635…`）の別のモデルのレビュー

### 1.5 Codex のレビュー v1 の指摘と直し（2026-11-30。`d74c9469` に対して。A 1、B 3、C 2）

親の判定: A-1 は致命的の 3 つの定義には当たらないが、K-9 に反するので直す。この Mac ではビルドと静的な確かめだけ（テストは流していない）。

| 指摘 | 中身 | 直したこと |
|---|---|---|
| A-1 | 削除の 4 つの口に既定 `nil` の完了を足したため、`let f: () -> Void = manager.cancelAllScheduled` のような関数の参照が壊れた（K-9） | 元の 4 つの宣言を基点（`b02955f6`）と同じ形で戻し、完了を取る形を別の overload として足した（完了は `@escaping`、既定値なし）。完了を取る形には `@_disfavoredOverload` を付けた: 付けないと、型を書かない `let f = manager.cancelAllScheduled` が曖昧になり、これも今組める形を壊すため（小さな Swift のファイルで確かめた。親の指示に足した判断）。`NotificationOperationTests.theOneXRemovalsKeepTheirFunctionTypes` で 4 つの関数型の代入・型なしの参照・完了の形の参照を組む（呼ばない）。swiftinterface は `MacLibrary-after-2-tb0-review-v1.swiftinterface`、差は `2026-11-30-stage2-tb0-review-v1.diff`（今の 4 つの口が戻り、完了の 4 つの口が `@_disfavoredOverload` で既定値なし）。26.3 と 26.6 で型検査が通った。第 2 部 7 章、Swift の設計書の 3.3 の移行の行・付録 A・20 章の履歴を合わせた |
| B-1 | 名指しの Share の試験が、本番の前面の判定と枠の返しを通っていない | `ShareRepositoryImpl.performService(...presenter:)` が表示元を確かめる app の状態（`PresenterEnvironment`）を引数で受けるようにし、窓の確かめは `PresenterResolver`（ピッカーの `.presenter` の窓の確かめと同じ。使える窓は内容の view を持つ）で行う。本番は `AppKitPresenterEnvironment.shared`。`MacShareManager` の本番の名指しの道を `namedService(_:environment:)` 1 つにまとめ、試験用の `init(namedServiceRepository:environment:queue:)` が同じ道を使う。`ShareRequestTests` に 3 件: 背景で `.foreground` は `notForeground` で実行 0 回、`.applicationModal` は `noPresenter` で実行 0 回、サービスが始まると後ろの Dialog（`FakeItem`）が始まり、結果までは次の Share が `alreadyInProgress`、結果の後は受け付ける。presenter・app の状態・run loop はすべて代わり（本物の画面とサービスに触れない） |
| B-2 | 削除の完了の試験が background からの呼び出しで「戻った後」を見ていない | `MockNotificationRepository` に削除の途中で呼ぶ口（`duringRemoval`）を足し、試験は 4 つの口を global queue から呼び、semaphore で削除の中に止める。止めている間は main を空けても完了 0 回、戻した後に main で 1 回（完了の時点で削除が戻っていたことも見る）。前の main からの試験はこれに置き換えた |
| B-3 | `isDelegateInstalled`・process の状態・本番の installer の結線を試験が通らない | 本番の installer を `MacNotificationManager.libraryInstaller(sink:)`（`.process` の状態）にまとめ、`shared` を作った回数 `libraryInstances`（`Atomic`）を足した。`NotificationInstallProcessStateTests` は exit test（子のプロセス）で: background の照会が偽で `shared` を作らない、`libraryInstaller` で `FakeNotificationCenter` に入れると照会が真、ほかの delegate に置き換えられても真、background でも真、最後まで `shared` は 0 回。単調な状態は子のプロセスだけで変わり、ほかの試験と隔離される。本物の通知センターは使わない |
| C-1 | 第 2 部の「schedule の検査が `isValid` を使う」が実装（repository の共通の検査）と違う | 第 2 部 MP2-21 と 7 章を「repository が system の trigger を作る前の共通の検査で `isValid` を確かめる（どの口も通る）。schedule の use case の今の検査はそのまま」に直した |
| C-2 | サンプル `ShareSampleView.swift:384` のログがエラー全体を public で出す | `errorCode` だけを出すようにした。同じファイルの `runShare`・`runCanPerform` などの前からある同じ形のログ（361・364・397・400 行など）は指摘の外なので残した |

| 確かめ | 結果 |
|---|---|
| 2 つの scheme、Xcode 26.6 と 26.3、ふつうと whole-module（build-for-testing） | 8 回ともエラー 0、警告 0 |
| ログの監査（Python の写し） | 101 ファイル、534 の値で違反 0 |
| 監査表 | `ShareRequestTests`・`NotificationOperationTests` の理由を直し、`NotificationInstallProcessStateTests` の行を足した。`treeHash` を取り直した（`b6560fcb…`）。`review` は null。仮のレビューで 41 の suite が選ばれ問題 0。runner の自己テストは通る |

VM で流すべきテスト（1.4 に足す）: `NotificationOperationTests`（4 つの background の削除、関数の参照）、`ShareRequestTests`（名指しの 3 件）、`NotificationInstallProcessStateTests`（exit test。子のプロセスを起こせること自体も確かめる）、監査表の `treeHash`（`b6560fcb…`）の別のモデルのレビュー。

## 2. TA-1・TA-2 機械照合（第 2 部 12.3・13 章。2026-11-30）

この Mac では Python の照合と自己テストだけを流した（Swift のテストは流していない）。

### 2.1 形

| もの | 中身 |
|---|---|
| `scripts/ios/check_c_abi_contract_ios.py` | 照合の本体のまま、OS ごとの定数を 1 つの表 `IOS` にまとめた（道、framework の名前、Manager の名前、8.1 の列、8.2・10 章・11 章の読み方、エラーの表と Swift のソース、clang の target と SDK、スライス、layout の行、設定、Common.h を比べる相手、写し）。`configure(表)` がその表を照合の名前にし、`main(argv, 表)` が受ける。iOS の自己テストが使う名前（`NOT_IMPLEMENTED_YET`、`COMMON_INCLUDE` など）は今と同じ所にある |
| `scripts/mac/check_c_abi_contract_mac.py`（新） | macOS の表 `MAC` と `NOT_IMPLEMENTED_YET` を渡すだけ（D-1） |
| `scripts/common/c_abi_contract_common.py` | 明示の読み取り 2 つ: `section_8_2_by_header`（8.2 の 3 列。`_` で始まる名前は、直前の完全な名前が始まる最も長い型の名前に足す。`（N）`、`の N`、行の数、`計`、見出しの数、行のヘッダーで宣言されていること）と `error_mapping_rows`（11 章の Swift の case が先の 4 列。注だけの行は errorCode が `-`）。読めない部分・数の合わない行は問題として落とし、飛ばさない。`check_functions` に読み取りを渡せるようにした。名前の規則に「関数と型の名前が重ならない」「X_free は X* を 1 つだけ取る」を足した（macOS だけで使う） |
| 番号の表 | Clipboard に `WRITE_REJECTED`（30）・`OWNERSHIP_LOST`（31） |
| 番号の照合（OS の数によらない形） | 表を共有する OS（iOS・Android・macOS）とそのヘッダーの場所を `NUMBER_OSES` に 1 つ持ち、各 OS の照合は自分と残りの全部を読む。ヘッダーがまだ無い OS（今の macOS）は設計書の付録 A から読む。どの OS も宣言しない名前は古い名前として落ちる |
| 写しの照合 | `MacLibraryCApi/Common` = `IosLibraryCApi/Common`（`IosLibraryCApi`→`MacLibraryCApi`、`IosLibrary`→`MacLibrary`、`iOS`→`macOS` の置き換えの後、コメントを除いたコードで比べる）。許しの表は `Registry.swift` の MP2-19 だけで、`// BEGIN macOS only (MP2-19)`〜`// END macOS only (MP2-19)` の block を比べる前に除く。ほかの形の印、ほかのファイルの印、閉じない block は落ちる |
| `Common/` が無いとき | 決めたこと: macOS の `Common/` が無い間（TB-2 の前）は SKIP。`--require-complete` で FAIL（TB-8 の完了の条件と同じ旗）。iOS の `Common/` が無いのは FAIL |
| `scripts/mac/check_manual_c_examples_mac.py`（新） | マニュアルの `## macOS` の `### C ABI` の C の例。例が無ければ SKIP（`--require-examples` で FAIL）。ヘッダーが 1 つも無い間は付録 A をヘッダーとして書き出して照らす（一部だけ書かれていれば FAIL） |

macOS の 8.1 は Notification の行（OP-21〜OP-41）に Manager を書いていないので、macOS の表では「行の Manager は C の関数の機能の Manager（`Mac{機能}Manager`）」とし、行が別の Manager を書けば落とす。呼び出しの形の行（`show(.alert(...), presenter: .foreground, requestBox:completion:)`、`show(.openPanel(...), ...)`）は selector に直して照らす（`...` は上の行の同じ関数のラベル）。

### 2.2 結果

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --design-only` | 0 で終わる。104 関数、43 操作、42 の Swift の口、10 章 BH 9・CM 4・EV 3・RG 3・PR 3、52 case、番号 86 名。写しは SKIP |
| `check_manual_c_examples_mac.py` | SKIP（1.14.0 に macOS の C ABI の節は無い） |
| iOS の照合（引数なし、`--design-only`、`--require-compile`、`--require-complete`、dist/1.14.0 の 2 つのスライスに `--library`） | 前と同じ。違いは番号の行だけ: `the iOS and Android errors ... (84 names)` が `the macOS Appendix A reads whole` と `the iOS, Android and macOS errors ... (86 names)` の 2 行に。終わりの値も同じ |
| Android の照合（引数なし、`--design-only`） | 番号の行の数が 84 から 86 になっただけ |
| Windows の照合、iOS・Android のマニュアルの照合 | 前と同じ |
| 自己テスト | 新: `test_check_c_abi_contract_mac.py` と `test_check_manual_c_examples_mac.py`。iOS の自己テストは 2 か所を直した（木に macOS の設計書を写す。11.5 の最後の番号の照らしに macOS 第 2 部 11.5 の足すものを入れる）と 1 件を足した（macOS だけの名前は macOS の付録 A が要る） |
| 変異 | 足した規則 27 か所を 1 つずつ外して macOS の自己テストを流し、全部が落ちた（最初に落ちなかった 5 か所は試験を足した: 空の 2 列の行、表に 1 回だけの名前の番号、別の Manager の実在する口、本文の無い印の形違い、全部の case を残したままの余分な case） |

### 2.3 Codex のレビュー v1 の指摘と直し（`9997ff97` に対して。A 3、B 0、C 0）

親の判定: 3 件とも「比べを誤らせる」に当たるので致命的として直す。

| 指摘 | 中身 | 直したこと |
|---|---|---|
| A-1 | `table_rows()` は表の途中で行頭が `|` でない行に出会うと黙って止まる。11 章の末尾の注記の行を字下げすると誤った番号のまま通り、8.2 の「計」の後の不正な行も読まれない | `c_abi_contract_common.strict_table_rows` を足した。見出しの行から次の見出しまでの節に表は 1 つ。字下げは無いものとして読む。見出し行と区切り行の後に行が並び、各行は `|` で終わる。途中の区切り、`|` で終わらない行、表の後に残った表らしい行（行頭が `|`、または backtick の外に `|` が 2 つ以上）は問題として落とす。macOS の 8.2・10 章・11 章の読み取りはこれを使い、8.1 も macOS では `operations` で同じ形を確かめる（表の名前 `STRICT_TABLES`。iOS は偽）。8.2 は「計」が最後の行で、その後の行は落ちる |
| A-2 | `without_comments()` が Swift のブロックコメントの入れ子を扱わず、入れ子のコメントで印の外の release を無効にしても一致と判定する | 字句の状態を追う読み方にした。ブロックコメントは深さを数え、文字列（1 行、三つの引用符の複数行、`#` の raw）の中の `//` と `/*` は文字列のもの、文字列の中の `\(...)` は再びコードとして読む |
| A-3 | case が先の 11 章で、古い case を探す正規表現が英字だけなので、数字や `_` を含む未知の case を見逃す | `ERROR_TABLE == "case"` では `cited - set(cases)` をそのまま落とす。iOS の説明の列向けの選別は従来の分岐に残した |

確かめ: 足した試験は、11.2 の末尾の注記の行の 6 通りの壊し方（字下げは読んで番号を比べる）、8.2 の「計」の後の 5 通り、8.1 と 10 章の表の後に残った行、入れ子のコメントで release を隠す（`FAIL copy`）と、隠さない入れ子のコメントは通る、文字列の中のコメントの記号は比べる、`invalidConfiguration2`・`invalid_configuration` の行、読み取りの単体試験 2 件。新しい規則 5 か所（厳密な抽出、「計」が最後、入れ子の深さ、文字列を保つ、古い case の選別をしない）を 1 つずつ外すと macOS の自己テストが落ちる。`test_check_*.py` は全件通る。iOS（引数なし、`--design-only`、dist の 2 スライス）・Android（2 通り）・Windows・macOS の照合の出力は `9997ff97` と同じ。

## 3. TB-1 `MacLibraryCApi` の本番の形・5 つの公開ヘッダー・`ntk_notification_install`（第 2 部 13 章。2026-11-30）

この Mac ではビルドと照合だけ（テストは流していない）。`MacLibrary` のソースと監査表の木（`mac/MacWorkspace.xcworkspace` を含む）には触れていない。

### 3.1 足したもの

| 所 | 中身 |
|---|---|
| `mac/MacLibraryCApi/include/NativeToolkitC/*.h` | 付録 A の宣言そのままに Doxygen を付けた（各宣言の前に説明、機能のヘッダーの頭にスレッド・完了・`release`・`struct_size` などの規則）。`Common.h` は iOS の `Common.h` の説明の iOS を macOS に替えたもの（宣言と前処理の行は付録 A と同じ） |
| `mac/MacLibraryCApi/MacLibraryCApi/module.modulemap`、`MacLibraryCApi.exp` | iOS と同じ形（`framework module MacLibraryCApi`、`_ntk_*`） |
| `MacLibraryCApi/Notification/NotificationEntry.swift`・`NotificationReceiver.swift` | `ntk_notification_install`: main 以外は `WRONG_THREAD`（16）で何もしない。main では `MacNotificationManager.shared.installDelegate()`。`installed`・`alreadyInstalled`・`reinstalled` は `NONE`、`unavailable` は `NOT_SUPPORTED`、知らない case は `UNKNOWN`。ログは `Common/` の `CApiLog` が来るまで（TB-2）受け口のファイルの `Logger`。版の確かめ（`VersionCheck`）は `Common/` と一緒に TB-2 |
| `mac/MacLibraryCApi/MacLibraryCApi.xcodeproj` | framework の target 1 つ（iOS の TB-1 の形から試験の target を除いたもの）。設定は第 1 部 5.4・第 2 部 5.6（版付き、`EXPORTED_SYMBOLS_FILE`、rpath の 3 つ、`PUBLIC_HEADERS_FOLDER_PATH = $(CONTENTS_FOLDER_PATH)/Headers/NativeToolkitC`、Release で Swift のモジュールを配らない、Debug だけ `@testable` の 2 つ、bundle id、2.0.0、macOS 15.0）。`DEVELOPMENT_TEAM` は書いていない（私物。署名する人が足す） |
| 同上の集約の target `MacLibraryCApiHeadersLink` | 版付きの framework で Xcode が作らない最上位の `Headers` のリンクを、framework の target より前に作る（第 1 部 MP1-3、1a-1）。framework の target の中の script の段にすると、script の sandbox を切ったときは警告（Copy Headers が遅れる）、切らないと module の検証の段が先に走ってヘッダーが見えずに落ちたため、依存の target にした |
| `mac/MacLibraryCApiTests/StructLayoutTests.m` | 18 の構造体と 121 の欄の `sizeof`・`offsetof`（LP64 の規則で宣言から計算した数。照合が arm64 と x86_64 で組む）。この file を組む試験の target は TB-2 |
| `scripts/mac/check_c_abi_contract_mac.py` | `NOT_IMPLEMENTED_YET` に 103 の関数（8.2 の 104 から `ntk_notification_install` を除いたもの） |

### 3.2 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile`（`--design-only` なし） | 0 で終わる。104 関数、341 の宣言、ヘッダーだけのコンパイル 42 回（5 つのヘッダー × framework と写しの 2 通り × C99・C11・C++・Objective-C と、layout の試験の 2 スライス）、layout 18 構造体・121 欄、設定、install の 4 case、入口 1 of 104。写しは SKIP（TB-2）、complete は SKIP（103） |
| 同上に Release の framework の本体を `--library`（`--architectures arm64,x86_64`） | `symbols` が通る（`_ntk_notification_install` だけ、2 つのアーキテクチャ） |
| ビルド（Xcode 26.6、Debug と Release、`generic/platform=macOS`） | エラー 0、警告 0。Release の本体は `_ntk_notification_install` だけを書き出し、Swift のモジュールを持たない。依存は `@rpath/MacLibrary.framework/Versions/A/MacLibrary`、Foundation、`/usr/lib/swift/*` |
| Xcode 26.3 | `MacLibraryCApi` は組めない（`@c` が無い。企画 0 章と同じ）。第 2 部 5.6 のとおり capi は 26.6 で組む。`MacLibrary` は変えていない |
| iOS の照合 | macOS のヘッダーができたので、番号の行が `the macOS Appendix A reads whole` から `the macOS headers read whole` に変わった。ほかは同じ |
| 自己テスト | `test_check_*.py` 全件。macOS の写しの試験の 1 件を、`--require-complete` で写しの行だけを見る形に直した（`NOT_IMPLEMENTED_YET` が TB-8 まで空でないため） |

### 3.3 親に決めてほしいこと

- `mac/MacWorkspace.xcworkspace` に `MacLibraryCApi.xcodeproj` を足すと、監査表の木（`treeHash`）が変わり、レビューが失効する。今回は足さず、scratchpad の作業用の workspace（`MacLibrary` と `MacLibraryCApi` の 2 つ）で組んだ。足すなら、監査表の取り直しとレビューと一緒に（TB-2 の試験の target を足すときにまとめるのがよい）

## 4. TB-2 `Common/` の写し・版の確かめ・試験の target・ランナーの区分（第 2 部 13 章。2026-11-30）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストは流していない）。`MacLibrary` のソースには触れていない。

### 4.1 足したもの

| 所 | 中身 |
|---|---|
| `MacLibraryCApi/Common/`（10 ファイル） | `IosLibraryCApi/Common/` の写し（`IosLibraryCApi`→`MacLibraryCApi`、`IosLibrary`→`MacLibrary`、`iOS`→`macOS`）。`Common.h` の 11 の関数の入口（`CommonEntry.swift`）が入り、`NOT_IMPLEMENTED_YET` は 103 から 92 になった |
| `Registry.swift` の印の block（MP2-19） | `// BEGIN macOS only (MP2-19)`〜`// END macOS only (MP2-19)` の `extension Registry` に 2 つの明示の選び方: `acceptStartingHere`（受け付けを main に積まず呼び出し元で `start` を呼び、箱を結んでから `out_request_id` を書く）と `cancelWaitingForLibrary`（`closeBox` を呼ぶだけ。状態を変えず削除も積まない）。既定（`accept`・`cancel`）は iOS のまま。Dialog の受け口（TB-4）がこの 2 つを使う |
| 版の確かめ | `VersionCheck` は写しのまま（最初の受付・拒否・install で 1 回、2 つの framework の `CFBundleShortVersionString` を比べてログだけ）。`ntk_notification_install` が呼ぶ |
| `MacLibraryCApi.xcodeproj` | target を足した: `MacLibraryCApiTestHost`（権限を求めない app、窓なし）、`MacLibraryCApiTests`（host で動く単体テスト。`StructLayoutTests.m` を組む）、`MacLibraryCApiHostlessTests`（host なし = bundle の無いプロセス）、`MacLibraryCApiUITestApp`（C の関数だけで呼ぶ app。`main` で install、版を表示する窓。行と UI テストは TB-3〜TB-7）。app は 2 つの framework を埋め込む。署名は `-`（team は書かない）。scheme `MacLibraryCApi` の試験は 2 つの試験の target、scheme `MacLibraryCApiUITestApp` を足した |
| `MacWorkspace.xcworkspace` | `MacLibraryCApi.xcodeproj` を足した（TB-1 で決めたとおり、監査表の取り直しと一緒に） |
| 試験（`mac/MacLibraryCApiTests/`） | iOS の `Common` の試験の写し: `CommonEntryTests`・`StructReaderTests`（配列の試験は `ntk_share_item` で）・`CApiStringInputTests`・`EntryFoundationTests`・`RegistryTests`（第 1 部 5.7 の状態機械・`release`・完了）・`EventLedgerTests`・`NotificationInstallTests`（macOS の結果の 4 つの case）。機能の受け口が無いので、取り消しの種類は試験の `TestKinds` で持つ。新: `RegistryStartingHereTests`（MP2-19: 呼び出し元での開始と ID の公開の順、ID を受け取ってすぐの取り消し、完了のコールバックの中の取り消し、完了と並ぶ別のスレッドからの取り消し（50 回）、main キューの完了とのどちらの順でも、知らない ID・種類違い、既定の道は変わらない）。`MacNotificationManager` の代わりに `FakeDialogLibrary`（取り消しの完了を main の run loop の block で返す） |
| 試験（`mac/MacLibraryCApiHostlessTests/`） | bundle の無いプロセスで `ntk_notification_install` が `NOT_SUPPORTED`（main）・`WRONG_THREAD`（main 以外）、`Common.h` の関数が動く |
| `scripts/mac/test_mac.sh --capi` | `--where vm|vm26` だけ。ほかの VM の実行と同じ資格の確かめ・受け渡し・写しとランナーの照合のあと、4 通り（通常・ASan・TSan・Rosetta の x86_64）を順に build-for-testing と test-without-building。ほかの選択肢は取らない（`--vm`・`--keep-vm-run` だけ）。この Mac では流さない |
| `scripts/mac/mac_ui_runner.py` | `capi-unit-record`（VM の中で 1 通りを判定: 終了 0、要約で全部 passed・skipped 0、log に sanitizer の報告が無い、2 つの framework がその通りの sanitizer の runtime だけを読む）、`capi-not-run`、`capi-accept`（この Mac で記録の形を確かめ直す。外に出るのは通り名・PASS/FAIL・数・理由の名前だけ）、`capi-summary`（4 通りが 1 回ずつ PASS で同じ数）。`TRUSTED_FILES` と VM の profile には触れていない |
| 監査表 | workspace が木に入るので `treeHash` を取り直した（`f76762cf…`）。`review` は null に戻した（Codex のレビュー待ち）。仮のレビューで 41 の suite、問題 0 |

### 4.2 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile` | 0 で終わる。`copy` が OK（10 ファイル、印の block 1）。入口 12 of 104、92 が未実装 |
| Release の本体に `--library --architectures arm64,x86_64` | `symbols` が OK（12 の記号） |
| Xcode 26.6 の build-for-testing（scheme `MacLibraryCApi`。arm64、x86_64、ASan） | エラー 0、警告 0 |
| 同 TSan | エラー 0、警告 1: `MacLibraryCApiTestHost: ld: warning: duplicate -rpath '@executable_path' ignored`。TSan のときだけ clang の driver（`-fsanitize=thread`）と Xcode の両方が host の app のリンクに `@executable_path` の rpath を足すため。設定では消せない（ld にこの警告を消す選択肢が無い） |
| 同 `MacLibraryCApiUITestApp`、Release の build | エラー 0、警告 0 |
| Python の自己テスト | `test_check_*.py` 全件、`test_mac_ui_runner`（足した `CApiRuns` 6 件を含む）、ほかのランナー |

### 4.3 親の決めたこと（2026-11-30）

- `MacLibrary` の版（今は 1.3.0）は、TB-9（dist）でリリース版を決めるときに capi（2.0.0）と揃えて上げる。それまでは版の確かめが「違う」の 1 行を出す前提のままでよい（`EntryFoundationTests` もこの前提）
- TSan のときの `duplicate -rpath` の警告（4.2）は例外として認める。TSan の試験の host だけに出て、配布物には出ないため。第 2 部 15.2 の警告 0 の行に注を書いた

### 4.4 Codex のレビュー v1 の指摘と直し（`cd28703e` に対して。A 2（致命的 0）、B 1）

| 指摘 | 中身 | 直したこと |
|---|---|---|
| A-1 | テストのホストと UI テスト用のアプリのソースがコミットに無い | 親の入れ忘れ。`8e4ed978` で入った |
| A-2 | `--where vm --capi` が 15 の VM の既定の Xcode 26.3 で capi を組み、`@c` が無くて落ちる | `test_mac.sh` の capi のビルドと試験（`xcodebuild` と `xcrun otool`）だけを、`DEVELOPER_DIR` で Xcode 26.6 にした。候補（`/Applications/Xcode26.6.app`、`/Applications/Xcode.app`）のうち、`xcodebuild -version` がランナーの `capi-xcode-check` で 26.6 と判定されたものを使い、無ければその通りの FAIL。VM の profile の Xcode（15 は 26.3）と、ほかの道（`vm_build`・`vm_unit`・`vm_ui`）は変えていない。第 2 部 12.1 と 12.5 を「VM の中の 26.6 で組む」に直した（ホストで test bundle を組んで渡す形より、この Mac で組む物が減り、渡す物の同一性の確かめも要らないため）。ランナーの自己テストを 1 件足した |
| B-1 | 別のスレッドの取り消しが完了と重なることを試験が保証しない | `testACancelOnAnotherThreadWhileTheCompletionCallbackRuns` を足した: 完了のコールバックの中で別のスレッドを起こし、その取り消しが戻り worker が終わるまでコールバックを保つ。その間は ACTIVE・release 0・取り消しが library に 1 回届いた、後で完了と release が 1 回ずつ。50 回の stress test は残した。`testACancelAndAMainQueueCompletionInEitherOrder` は、main キューの要求を保っておいて 2 通りの順を作り、2 つの要求の呼び出しの前後の順を assertion にした |

確かめ: Xcode 26.6 の build-for-testing でエラー 0・警告 0、`test_mac_ui_runner` が通る。ランナーは監査表の木に入らないので `treeHash` は変わらない（`f76762cf…`）。

### 4.5 VM で流すべきテスト

- `scripts/mac/test_mac.sh --where vm --capi` と `--where vm26 --capi`（`MacLibraryCApiTests` と `MacLibraryCApiHostlessTests` を 4 通りで）。最初の回で確かめること: Rosetta の x86_64 が VM で動くか、TSan の host の起動、`EntryFoundationTests` の版の行（`MacLibrary` が 1.3.0 の間は「違う」の 1 行）、`NotificationInstallTests`（host の app で本物の通知センターに delegate を入れる。権限は求めない）
- `MacLibraryCApiUITestApp` の起動（UI テストは TB-3 以降）
- 監査表の `treeHash`（`f76762cf…`）の別のモデルのレビュー

## 5. TB-3 Clipboard（OP-01〜OP-16。第 2 部 12.1 の Clipboard・所有権・受け手・取り消しの行。2026-11-30）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストは流していない）。`MacLibrary` のソースには触れていない。

### 5.1 足したもの

| 所 | 中身 |
|---|---|
| `MacLibraryCApi/Clipboard/ClipboardEntry.swift` | `Clipboard.h` の 33 の関数の入口（`@c @implementation`）。`NOT_IMPLEMENTED_YET` は 92 から 59 になった |
| `ClipboardMapping.swift` | C の入力の読み（scope・必要な scope・作る要求・content・options の予約の byte・所有権・型・型の絞り（NULL と 0 は無し、片方だけは INVALID）・間隔（0 は既定、負・NaN・60 超は INVALID））と、11.3 の表のエラーの写し（1501〜1599）、pattern の bit と access behavior の値 |
| `ClipboardHandles.swift` | 読みの結果（item ごとの型は並べて渡す）・snapshot・変化の handle と、その読み出し（悪い入力は -1・0・NULL） |
| `ClipboardValuesJson.swift` | 値の検出の JSON。1.x の bridge と同じ形（キーの並び、null を書く、ISO8601 の UTC で秒まで）。有限でない数は null、U+0000 は U+FFFD |
| `ClipboardReceiver.swift` | 受け口。`MacClipboardManager.shared` を呼ぶ `Operations`（試験で差し替える）。非同期は既定の `Registry.accept`・`Registry.cancel` を使う（MP2-19 の opt-in は Dialog だけ）。OP-14 の取り消しは `cancelLoad` を任意のスレッドから library に届け、完了は CANCELED で 1 回。受け手は 6.1 の状態の表のとおり: 受付の後、main で hub に登録し、`done` を 1 回（成功のときは最初の event より前）、解除は任意のスレッドから待たずに戻り、release は解除の後か失敗の `done` の後に 1 回 |
| 試験（`mac/MacLibraryCApiTests/`） | `ClipboardEntryTests`（入口の拒否、各入力の読み、11.3 の表、access behavior。18 件）、`ClipboardListenerTests`（6.1 の表の各行、2 つの受け手、別のスレッドの解除と NULL、OP-14 の取り消し、受付の直後の取り消し、知らない・終わった ID、完了は main で 1 回。12 件。manager の代わりに `FakeClipboard`）、`ClipboardPasteboardTests`（本物の名前付き・一意の pasteboard で MP2-7 の所有権と `OWNERSHIP_LOST`、読み・snapshot・clear、作成と削除、general の削除は `CANNOT_REMOVE_GENERAL`、値の JSON。5 件）、`ClipboardTestSupport` |
| `scripts/mac/check_c_abi_contract_mac.py` | `NOT_IMPLEMENTED_YET` から `ntk_clipboard_*` の 33 を除いた（59） |

### 5.2 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile` | 0 で終わる。59 が未実装 |
| Release の本体に `--library --architectures arm64,x86_64` | `symbols` が OK |
| Xcode 26.6 の build-for-testing（scheme `MacLibraryCApi`。arm64、ASan）と Release の build | エラー 0、警告 0 |
| 同 TSan | エラー 0、警告は 4.3 で認めた `duplicate -rpath` の 1 だけ |
| ログの確かめ | 全引数のログは受け口（`ClipboardReceiver`）の各関数の先頭。pointer は有無だけ、`user_data` は private、ほかは数・種類・関数名だけで、pasteboard の中身や名前は出さない |
| 監査表の木 | `MacLibrary` に触れていないので `f76762cf…` のまま |

### 5.3 VM で流すべきテスト

- `scripts/mac/test_mac.sh --where vm --capi` と `--where vm26 --capi`（4 通り）。新しいのは `ClipboardEntryTests`・`ClipboardListenerTests`・`ClipboardPasteboardTests`。`ClipboardPasteboardTests` は名前付きと一意の pasteboard だけを使い、general の pasteboard の中身は読み書きしない（general は削除の拒否だけ）

## 6. TB-4 Dialog（OP-17〜OP-20。第 2 部 12.1 の Dialog の取り消しの行、12.2 の Dialog。2026-11-30）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストも UI テストも流していない）。`MacLibrary` のソースには触れていない。

### 6.1 足したもの

| 所 | 中身 |
|---|---|
| `MacLibraryCApi/Dialog/DialogEntry.swift` | `Dialog.h` の 13 の関数の入口（`@c @implementation`）。`NOT_IMPLEMENTED_YET` は 59 から 46 になった |
| `DialogMapping.swift` | C の入力の読み: alert（ボタン 0 は入口で `INVALID_PARAMETER`、style・アイコンの kind・描き方・太さ・大きさ（0 は既定、範囲外は `INVALID_PARAMETER`）、`point_size`（0 は既定、負・NaN・無限は `INVALID_PARAMETER`）、色の配列、抑止の欄（`show_suppression` が 0 で題があるときは `INVALID_PARAMETER`: 黙って捨てないため）、予約の byte）、開くパネル（0 で埋めた要求は「ファイルを 1 つ」、ほかは `OpenDialogOptions()` の既定）、保存のパネル、拡張子の配列（件数 0 は絞らない）、`directory`（空は `INVALID_PARAMETER`）。題の `NULL` は空として渡し、空の題・既定のボタン 2 つ・アイコンの中身の良し悪しは `MacLibrary` が完了で `INVALID_PARAMETER` を返す（AP-19）。答えの写し（保存のパネルの `_directory` は選んだパスの親、選ばずに閉じたら空。1.x と同じ）と、11.1 の表（`errorCode` から。知らない値は `UNKNOWN`） |
| `DialogHandles.swift` | 結果のハンドルと読み出し。`NULL` と種類違いは `NULL`・0・-1、`_answer_kind` は `UINT32_MAX`（0 が `BUTTON` のため。iOS P2-29 の -1 と同じ考え） |
| `DialogReceiver.swift` | MP2-19 の opt-in の上の受け口: `Registry.acceptStartingHere` で登録し、呼び出し元のスレッドで `MacDialogManager.show(_:presenter: .foreground, requestBox:completion:)` を呼んで箱を結んでから ID を公開する。取り消しは `Registry.cancelWaitingForLibrary`（`MacDialogManager.cancel(_:)` だけを呼び、ライブラリの完了 = run loop の block の `CANCELED` を待つ）。ヘルプ（MP2-5）は `onHelp` から main で、登録が ACTIVE の間だけ `runCallback` の中で呼ぶ（C の関数ポインターを運ぶ `HelpEvent` だけ `@unchecked Sendable`。`Registration` の callback と同じ P1-17 (1) の理由）。manager の口は `Operations`（試験で差し替える。どのスレッドからも呼ぶので `Mutex` で持つ） |
| 試験（`mac/MacLibraryCApiTests/`） | `DialogEntryTests`（入口の拒否、C の値の写し、0 で埋めた要求と `NULL`、11.1 の表、結果の読み出し。13 件）、`DialogReceiverTests`（manager の代わりの `FakeDialogManager` で: 呼び出し元のスレッドでの開始と ID の公開の順、答えと失敗の値、ID を受け取ってすぐの取り消し、main キューを止めた間の取り消しが run loop で届く、完了のコールバックの中の取り消し、答えと並ぶ別のスレッドの取り消し（40 回）、main キューの完了とのどちらの順、知らない ID・完了の後の ID、ヘルプのイベント・ヘルプの中の取り消し・ヘルプなし。11 件）、`DialogManagerTests`（本物の `MacDialogManager` で、何も表示しない道: 窓の無いホストの `NOT_FOREGROUND`、ライブラリが断る要求の `INVALID_PARAMETER`、ID を受け取ってすぐの取り消し、main キューの block を止めた間の開始前の取り消しが block の中に届き、後で走る開始が何も出さない。4 件。万一表示されたら 5 秒後の取り消しで閉じる）、`DialogTestSupport` |
| `RegistryTestSupport.swift` の `TestKinds`（VM の係の TB-2 の回の 1 件の落ち） | 試験の種類の `closeBox` が `{ _ in }` で箱を閉じず、`testCancelClosesTheBoxInsideTheCallFromAnotherThread` が落ちていた。iOS と同じく dialog は本物の `DialogReceiver.cancelKind`（`MacDialogManager.cancel`）。clipboardLoad は、本物の種類が `MacClipboardManager`（main actor）に検出が始まった後でしか届かないので、同じ名前の試験の種類で `MacDialogManager.cancel`（同じ `close(.canceled)`）にした。ほかの写しの試験（`CommonEntryTests`・`StructReaderTests`・`CApiStringInputTests`・`EntryFoundationTests`・`EventLedgerTests`・`RegistryTests`）を iOS と比べ、同じ形の見落としは無かった |
| UI テストのアプリ（`mac/MacLibraryCApiUITestApp/`） | 結果の行 `capi.result`（`#<n> <text>`。`ResultLine.swift`）と Dialog の 10 の行（`DialogRows.swift`。C の関数だけを呼ぶ）: 3 つのボタンと抑止の欄、ヘルプ、アイコン（赤 60pt・青 60pt・赤 12pt の palette）、表示中の取り消し（1.5 秒後に別のスレッドから）、列の中の取り消し（2 つ目）、ホストのモーダルの上の取り消し（main キューの block の中で要求し、ホストが自分の `NSAlert` の `runModal` を開く。D21 の C 版）、開くパネル（アプリの一時フォルダーの 1 つのファイル）、保存のパネル（同じフォルダーと決まった名前） |
| UI テスト（`mac/MacLibraryCApiUITests/`、target `MacLibraryCApiUITests`） | `DialogCApiUITests` の CD1〜CD8（上の行ごと）。`Support/` はサンプルの `MacLibraryExampleUITests/Support` の形: `CApiUITestCase.swift`（`SampleUITestCase.swift` の写し。名前の置き換えと、コールドスタートの `expectedLaunchCopy` を外した）、`StepCode.swift`・`UnexpectedInterruptionGuard.swift`（写し。見出しの名前だけ違う）、`CApiApp.swift`（新: アプリの行・結果の行・alert・パネルの操作。押す前にアプリが前面で要素が 1 つで押せることを確かめる）、`DeviceRequirements.json`（パネルの 2 件だけ `panels`）。試験のファイルは XCTest と Foundation だけを import し、`XCUIApplication` などは Support の中だけ。scheme `MacLibraryCApiUITestApp` の試験に入れた。**サンプルの `TRUSTED_FILES` には触れていない**（サンプルの Support は変えていない）。capi の Support のハッシュの固定は `--capi-ui`（次のまとまり）で行う |

### 6.2 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile` | 0 で終わる。46 が未実装 |
| Xcode 26.6 の build-for-testing（scheme `MacLibraryCApi`。arm64、ASan、x86_64）と Release の build | エラー 0、警告 0 |
| 同 TSan | エラー 0、警告は 4.3 で認めた `duplicate -rpath` の 1 だけ |
| Release の本体に `--library --architectures arm64,x86_64` | `symbols` が OK（58 の記号） |
| 同（scheme `MacLibraryCApiUITestApp`、UI テストの target を含む） | エラー 0、警告 0。`DeviceRequirements.json` が試験の bundle に入る |
| ログ | 受け口の各関数の先頭で全引数（pointer は有無、`user_data` は private）。題・本文・ボタンの題・パスは出さない。補間は ID・件数・列挙の値・`errorCode`・関数名だけ |
| 監査表の木 | `MacLibrary` に触れていないので `f76762cf…` のまま |

### 6.3 VM で流すべきテスト

- 単体: `scripts/mac/test_mac.sh --where vm --capi` と `--where vm26 --capi`（4 通り）。新しいのは `DialogEntryTests`・`DialogReceiverTests`・`DialogManagerTests` と、直した `RegistryTests/testCancelClosesTheBoxInsideTheCallFromAnotherThread`
- UI（12.2）: `DialogCApiUITests` の CD1〜CD8。`--capi-ui` ができるまでは、VM の中で Xcode 26.6 の `xcodebuild test -scheme MacLibraryCApiUITestApp`（`TEST_RUNNER_NTK_HOST=vm`、`TEST_RUNNER_NTK_ALLOW=panels`）で流せる。CD3 の大きさ（60pt が 12pt より多く描く）は、`NSAlert` がアイコンを枠に合わせて拡大するなら成り立たない。VM で初めて確かめる

## 7. `--capi-ui`（C ABI の UI テストを VM で流す道。第 2 部 12.2・12.5。2026-11-30）

親の決め（2026-11-30）: 新しい道を作らず、サンプルの VM の UI テストの道（資格、`--no-clipboard`、通知の準備、信頼のハッシュ、結果の受け取り）をそのまま使い、違いは組（profile）だけにする。サンプルの判定と資格は 1 つも緩めない。

### 7.1 変えたもの

| 所 | 中身 |
|---|---|
| `scripts/mac/mac_ui_runner.py` | 組: `PROFILE_NAMES`（サンプル専用の値 34 個: UI の target・bundle id・基底クラスと基底のファイル・クラスの表・通知と権限と貼り付けのプライバシーの段・資格の試作・OS だけ・後回し・凍結・信頼の表・危ない名前の許し・公開の試験名の形・実行のアプリ・UI の target の `TEST_TARGET_NAME`・基準の名前・ボタンの網羅の読み方）。`SAMPLE_PROFILE` は今の値そのもの（読み込みの時点の写し）、`CAPI_PROFILE` は `MacLibraryCApiUITests` の値で、凍結・通知の段・資格の試作・OS だけ・後回しの表は空、`WATCH_TEST` は無し、基準は `test_mac.capi-ui.baseline.*`、網羅はアプリの行（`*Rows.swift` の `("dialog.<row>", ...)`）。1 つのプロセスは 1 つの組（`--profile`、既定 sample）。capi の計画は `"profile": "capi"` を持ち、ほかの組のコマンドは読まない（サンプルの計画は今と同じで鍵を持たない）。組に合わせて直した所: `record_invocation` の既定の target を呼んだ時点の値に、`pbxproj_problems` の `TEST_TARGET_NAME`、基準の名前、`WATCH_TEST` が無い組、`preflight` の `--unit-enumeration`（サンプルは今と同じく必須、capi は無し） |
| `scripts/mac/test_mac.sh` | `--capi-ui`（`--where vm|vm26` だけ。`--capi`・`--feature`・`--skip-unit`・`--qualification` は断る。単体テストは流さない）。Mac 側は `PROFILE=capi` と capi の試験のフォルダー・pbxproj を `run_vm` に渡すだけ。受け渡しで組を run の folder の `profile` に書き、VM 側（`in_vm_main`）はそれを読んでアプリ名・bundle id・target・scheme・試験と網羅のフォルダー・試験の binary を決める（サンプルの値は今の文字列と同じ）。capi のときだけ、Xcode を使う op で `capi_developer_dir`（ランナーの `capi-xcode-check` で 26.6 と確かめた dir）を `DEVELOPER_DIR` にする。build は使った版を `NTK-VM ui xcode` で返し、Mac 側が確かめ直してその版を計画と環境の Xcode にする（TB-2 v2 B と同じ考え）。前の回のアプリは両方の組のものを止める |
| `mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj` | `MacLibraryCApiTestHost` と `MacLibraryCApiUITestApp` の `INFOPLIST_KEY_NSPrincipalClass = NSApplication` を外した。閉じた規則（6.1）が pbxproj の `NSPrincipalClass` を断るため。どちらも `static func main` で `NSApplication.shared` を使い、`NSApplicationMain` を呼ばないので要らない。Xcode 26.6 で組み直して警告 0、Info.plist に鍵が無いことを確かめた |
| 信頼の表 | **サンプルの `TRUSTED_FILES` は変えていない**（サンプルの Support も変えていない）。capi の `CAPI_TRUSTED_FILES` に 4 つ（`Support/CApiApp.swift`・`CApiUITestCase.swift`・`StepCode.swift`・`UnexpectedInterruptionGuard.swift`）を今の内容で固定した。別のモデルのレビューはまだ |
| 自己テスト（`CApiUIProfile`、8 件） | サンプルの値の digest を組の前の値で固定（`apply_profile` で行き来しても同じ値・同じ object に戻る）。capi の名前と空の表、同じ閉じた規則（危ない名前・import・語彙は組に入れない）、capi の Support が規則と固定したハッシュで通る、サンプルの組では capi の試験のフォルダーが通らない、どちらの組もほかの組の試験名・公開の記録を取らない、capi の計画の組の名前と組の違う計画の拒否、アプリの行と `CApiRow` の一致、シェルの組の流れ、`--capi-ui` の断り |

### 7.2 確かめたこと

| 確かめ | 結果 |
|---|---|
| `test_mac_ui_runner`（229 件） | 通る（skipped 8）。サンプルの今の自己テストは 1 つも変えていない |
| サンプルの値 | 組を足す前と後で digest が同じ（`93e008b0…`） |
| `check-sources`（サンプル・capi） | どちらも通る |
| capi の `preflight`・`invocations`・`only-testing` を手元の合成の列挙で | 8 件が 1 回の xcodebuild（`DialogCApiUITests`）。サンプルの組は capi の計画を断る |
| 監査表の木 | `f76762cf…` のまま |

### 7.3 VM で流すもの

- `scripts/mac/test_mac.sh --where vm26 --capi-ui`（と `--where vm`）。初めての回は、15 の VM の Xcode 26.6 の準備（`-runFirstLaunch`）が要る。`DialogCApiUITests` の CD1〜CD8 が 1 回の xcodebuild で流れ、ボタンの網羅（10 行）、fixture の照合、要約まで同じ形で出る

### 7.4 Codex のレビュー v1 の指摘と直し（`0513c378` に対して。A 2（致命的 1）、B 2）

| 指摘 | 中身 | 直したこと |
|---|---|---|
| A-1（致命的。親も致命的と判定） | 信頼にした Support（基底）と UI テストのアプリが、VM であることを自分で確かめず、この Mac の Xcode のふつうの Test・Run で UI テストやアプリが動く | `VMGate`（`NTK_HOST=vm` と `kern.hv_vmm_present` = 1 の両方。変数が無い・違う値・事実が 1 でない・読めないはどれも不可）を、アプリ（`MacLibraryCApiUITestApp/VMGate.swift`）と Support（`Support/VMGate.swift`）に同じファイルで置いた（ランナーの自己テストが byte で比べる）。基底は `setUpWithError` の最初、宣言・監視の install・subclass の setup より前に、通らなければ失敗で止める（skip でなく失敗）。アプリは `main` の最初、通知の install・窓・event loop より前に、通らなければ何もせず終わる。`CApiApp` はアプリを `NTK_HOST=vm` 付きで起動する。純粋な試験 `CApiSupportRuleTests`（CS1: 変数が無い・空・`mac`・`VM`・空白つき・ほかの名前、事実 0・nil・2 をすべて断る）。テストのホスト（`MacLibraryCApiTestHost`）は窓も UI 操作も無いので UI の扱いは要らないが、その上の単体テスト（`NotificationInstallTests` が本物の通知センターに delegate を入れる、名前付きの貼り付け板を作る）は scheme `MacLibraryCApi` の Test をこの Mac で押すと動く。同じ確かめを入れるかは親の判断に返す |
| A-2 | `--capi-ui --baseline` は、計画に単体の呼び出しが無いので必ず断られる | 全件の条件を組ごとにした（`full_run_refusal`）。sample は今のまま（`--feature` なし・単体の呼び出しあり）。capi は `--feature` なし・列挙の全件を選び除外なし・`#buttonCoverage` と `#fixture` の記録が 1 回ずつ通った。ほかの条件（失敗なし、全件を 1 回ずつ実行、失ったもの無し、mac/ の未コミット無し、VM の OS・ビルド・言語）は保つ。自己テスト: 15 と 26 の VM で capi の基準が取れる、ほかの条件それぞれで断る、網羅・fixture の欠け・重複・失敗、除外・`--feature` で断る、sample の単体なしは今と同じ文で断る |
| B-1 | `CApiApp` の押下の確かめがサンプルより弱い（窓の持ち主と通知センターの重なりを見ない）。パネルがランナーの fixture でなくアプリの一時フォルダーを使い、場所を確かめない | サンプルの `OverlayRule`・`OverlayCheck`（同じ規則・同じ system の持ち主）と `PanelFixture` を `Support/CApiOverlay.swift` に写し、`CApiApp.guardedClick` をサンプルの `guardedClick`・`checkBeforePress` と同じ形にした（前面、空でない枠、点の最前面の窓がアプリ（パネルはその view service も）、通知センターの窓・バナーが重ならない。5 秒・10 秒まで待つ）。パネルはランナーの fixture（`NTK_FIXTURE_DIR`）を確かめて `NTK_PANEL_FOLDER` でアプリに渡し、アプリはそれだけを使う（無ければ行が `noFolder` を返す）。項目を選ぶ前と確定の前に、場所の pop-up が fixture を指すことを待って確かめる。CD7 は fixture の `a.txt` を選び、CD8 は fixture に提案の名前で保存の答えを受ける（何も書かないことはランナーの fixture の比べで分かる）。「SampleApp と同じ」の注は実際に合わせた。CS2・CS3 で押下の規則・fixture の形・結果の行の形を純粋に確かめる |
| B-2 | VM での通しの証拠が無い | VM の係が両方の VM で `--capi-ui` を流す（親の手配） |

- `CAPI_TRUSTED_FILES` を固定し直した（6 つ: `CApiApp`・`CApiOverlay`・`CApiUITestCase`・`StepCode`・`UnexpectedInterruptionGuard`・`VMGate`）。capi の組の `UI_CLASSES` に `CApiSupportRuleTests`（共通、アプリを起動しないので網羅の外）を足した
- VM の係の参考の回（直す前）の CD2・CD7 の `not hittable` は、押下の確かめをサンプルの形にしたので次の回で見る。CD3 の赤の割合 0.0（アイコンの画像の要素の中に赤が数えられない）は、要素の取り方か `NSAlert` の描き方か、まだ分けられていない
- 確かめ: Xcode 26.6 で `MacLibraryCApiUITestApp`（UI テストを含む）の build-for-testing がエラー 0・警告 0、`check-sources`（capi）が通る、`test_mac_ui_runner` 230 件が通る（skipped 8）

### 7.5 TB-4 の VM の回の 3 件の落ち（「TB-4 の VM」）の分け方と直し

- **試験の誤り**（ライブラリの誤りの証拠は無い）: `ClipboardPasteboardTests` の `completed` と tear-down は、`release` が 10 秒で来ないと待つのをやめ、probe を手放していた。遅れて来た完了がその解放済みの probe に書いた（ASan の `ClipboardProbe.record` の use-after-free、TSan の SEGV、次の試験 `testNoHelpCallbackIsNoHelpButton` の中の host の abort）。`release` の前に完了が遅れて来ることは第 1 部 5.7 の範囲（時間の約束は無い）。ASan が指したのはコールバック（`record`）で、`release` の後に来た証拠ではない
- **直し**: probe（`ClipboardProbe`）と Registry の試験の `Recorder` は、プロセスが終わるまで保つ（`ProbeKeeper`）。時間切れの後に来たコールバックも解放済みの所に書かない。さらに `release` の後のコールバックと 2 回目の `release` を数え（その行は `AFTER-RELEASE` を付けて残す）、probe を使う 6 つの試験の class の tear-down で 0 を確かめる。これでライブラリが 5.7 に反した場合は、落ちずに試験の失敗として見える
- **`testReadReadDataSnapshotAndClear` の `hello\nsecond`**: 試験の誤り。`read_data` は貼り付け板のその型のデータを返し、system はそれを型を持つすべての項目から作る（2 つの項目の文字列が改行でつながった）。`read_data` は 1 つの項目の貼り付け板で確かめる形にした
- **まだ分からないこと**: `testAppendWithTheCopysChangeCountAndAfterAnotherWrite` で、どの操作の完了が 10 秒を超えたか。`MacClipboardManager` の操作は main で同期に完了するので、main の上の `NSPasteboard` の呼び出しが長く止まった（貼り付け板の server の待ち）と読むが、確かめていない。直した試験の次の VM の回で、落ちる行（`completed` に行番号を渡している）と `AFTER-RELEASE` の数を見る

### 7.6 単体テストとそのホストも VM だけに（親の決め、2026-11-30）

- `MacLibraryCApiTestHost` の `main` の最初で `VMGate` を確かめ、通らなければ何もせず終わる（ホストで動く試験は始まらずに失敗する）。この Mac で scheme `MacLibraryCApi` の Test を押しても、本物の通知センターに delegate を入れたり名前付きの貼り付け板を作ったりしない
- 単体テストの全 class（`MacLibraryCApiTests` の 15 と `MacLibraryCApiHostlessTests` の 1）の基底を `VMGatedTestCase` にした。`setUp(completion:)`（XCTest が最初に呼ぶ。async と sync の `setUp` より前）で `VMGate` を確かめ、通らなければ試験を失敗にする。2 つの target に同じファイル
- `VMGate.swift` は 5 か所（UI テストのアプリ、UI テストの Support、テストのホスト、単体テスト、ホストの無い単体テスト）に同じファイル。ランナーの自己テストが byte で比べる。見出しの注が変わったので Support の `VMGate.swift` のハッシュを固定し直した
- `--capi` の `vm_capi_unit` は `TEST_RUNNER_NTK_HOST=vm` を渡す（今までは渡していなかった）
- 確かめ: Xcode 26.6 の build-for-testing（`MacLibraryCApi`・`MacLibraryCApiUITestApp`）がエラー 0・警告 0、`test_mac_ui_runner` 230 件が通る、`check-sources`（capi）が通る

### 7.7 Codex の確かめ v2 の B-1・B-3 の直し（`7a3815de` に対して。A 0、B 3。レビューはこれで閉じる。B-2 は VM の回）

- **B-1**: `CApiPanel.choose` に、サンプルの `Panels.choose`・`fixtureItem` の確かめを写した。column view を snapshot で読み、項目の集合と件数が fixture の全 7 項目にちょうど合う列が 1 つだけあることを確かめ、その列の枠の中の候補（ちょうど 1 つ）だけを選ぶ。選ぶ前に、サンプルの `scrollPanelColumnIntoView`（パネルを横に動かし、近づかなければ向きを変える。各段で押下の確かめ）で列をパネルの中に入れる。`checkBeforePress` を `guardedClick` から分けた（サンプルと同じ形）。`CAPI_TRUSTED_FILES` の `CApiApp.swift`・`CApiOverlay.swift` を固定し直した（サンプルの表は変えていない）
- **B-3**: release の後のコールバックと 2 回目の release を、XCTest の失敗につないだ。単体テストの基底 `VMGatedTestCase` が、各試験の前（`setUp(completion:)`）と後（`tearDown(completion:)`）に target の `TestProcess.check()` を呼び、前の確かめから増えていればその試験を失敗にする。最後の試験の後に来たものは、試験の bundle の observer（`testBundleDidFinish`）が見つけ、`NTK-LATE-CALLBACK` を出してプロセスを 70 で終える（ランナーは終わりの値で FAIL にする）。Registry の試験の `Recorder` も、コールバック・イベント・2 回目の release を同じ数えに足す。6 つの class の tear-down の `assertClean` は、この形に置き換えて外した。ホストの無い試験の `TestProcess` は何も見ない（コールバックが無い）。負例の試験 `LateCallbackCheckTests`（4 件）: release の前のコールバックは数えない、probe と Recorder の release の後のコールバック・イベント・2 回目の release を数える、main キューから 0.3 秒遅れて来たものも来たときに見つかる
- 確かめ: Xcode 26.6 の build-for-testing（`MacLibraryCApi`・`MacLibraryCApiUITestApp`）がエラー 0・警告 0、`check-sources`（capi）が通る、`test_mac_ui_runner` 230 件が通る

### 7.8 権限の戻しとほかのアプリの通知の消しを組のアプリに（TB-6 の一部。親の決め）

- `vm_reset_permission`（U-7: 権限の項目を消して確かめる。15 と 26）と `vm_nc_drop_other_apps`（ほかのアプリの通知の記録を消して 0 を確かめる）は、サンプルの id でなく、その回の組のアプリ（`APP_ID`。sample はサンプルの id で今と同じ、capi は `MacLibraryCApiUITestApp`）を使う。capi の回は自分のアプリの通知を残し、サンプルのものを含むほかを消す
- 自己テスト: 2 つの関数が `APP_ID` を使い `SAMPLE_ID` を含まないこと、sample の `APP_ID` がサンプルの id、capi の `APP_ID` が UI テストのアプリの id であること。今の自己テストの期待の文字列を `APP_ID` の形にした（sample の値は同じ）。`test_mac_ui_runner` 230 件が通る

## 8. TB-5 通知のビルダー・trigger・category（OP-26〜OP-28・OP-35・OP-36 の入力。第 2 部 6.3。2026-11-30）

この Mac ではビルド・build-for-testing・照合だけ（Swift のテストは流していない）。`MacLibrary` のソースには触れていない。操作（OP-21〜OP-41 の `_async`）とイベントは TB-6。

### 8.1 足したもの

| 所 | 中身 |
|---|---|
| `Notification/NotificationEntry.swift` | ビルダーの 7 つの入口（`_create`・`_set_body`・`_set_subtitle`・`_set_category`・`_add_user_info`・`_set_badge`・`_free`）。`NOT_IMPLEMENTED_YET` は 46 から 39 になった |
| `Notification/NotificationContentBuilder.swift` | ビルダー（MP2-11）。`_create` は出力を先に `NULL` にし、bundle の無いプロセスでは `NOT_SUPPORTED`（MP1-7。`NotificationProcess` と同じ判定: identifier があり `.app`）、id と title は `NULL`・空で `INVALID_PARAMETER`。setter は `NULL`・種類違いのハンドルと、断った値で何も変えない。`NULL` の本文・副題・category は外す。category は空・65 文字以上で `INVALID_PARAMETER`（`registerCategory` と同じ 1〜64 文字）。userInfo は同じキーを置き換え、空のキーと予約のキー（`MacLibrary` の内部の `NotificationMarker.key` と同じ文字列。試験で比べる）は `INVALID_PARAMETER`。badge は 0 以上、負は `INVALID_PARAMETER`、呼ばなければ変えない。操作が取る写し（`snapshot`）と `NotificationContent` への変換（userInfo が空なら nil） |
| `Notification/NotificationMapping.swift` | 6.3 の trigger の表の全行（MP2-21）: `NULL`・0 で埋めたもの・`IMMEDIATE` は `show`・`update` では即時、`schedule` では入口で `INVALID_PARAMETER`（AP-19）。`TIME_INTERVAL` は NaN・無限大・0 以下・繰り返しで 60 秒未満・繰り返しなしで 1 秒未満を断る（最後に Swift の `isValid` も照らす）。`CALENDAR` は項目 0・知らないビット・範囲外（月 1〜12、日 1〜31、時 0〜23、分・秒 0〜59、曜日 1〜7。年は範囲なし）を断り、ビットの立った項目だけを読む。予約の byte。category（id 1〜64 文字、action の id は空を断る・title は必須、文字入力でないのに placeholder があれば `INVALID_PARAMETER`: 黙って捨てない）。識別子。MP2-13 の事前の確かめの判定 `allowsAdding`（`authorized`・`provisional` だけ真。`notDetermined`・`denied`・`unsupported`・知らない値は偽） |
| 試験 | `NotificationInputTests`（trigger の表の 7 行と構造体の規則、category、`allowsAdding`。11 件。拒否の行は Swift の `isValid` が偽か真かも並べて確かめる）、`NotificationContentBuilderTests`（setter、写し、断る値、予約のキーが `NotificationMarker.key` と同じ（`@testable import MacLibrary`）、`NULL` と種類違い。6 件）、`HostlessProcessTests` に `_create` の `NOT_SUPPORTED` と出力の `NULL` を 1 件 |
| `scripts/mac/check_c_abi_contract_mac.py` | `NOT_IMPLEMENTED_YET` からビルダーの 7 を除いた（39） |

### 8.2 TB-6 の受け口の作り（MP2-13 を見越して。実装は TB-6）

- `NotificationReceiver` に Clipboard・Dialog と同じ形の `Operations`（manager の口の束。試験で差し替える）を置く。`show`・`update`・`schedule` の口に加え、権限の状態を読む口（`getAuthorizationStatus(completion:)`）を持つ
- 受付は既定の `Registry.accept`（main で開始）。入口で bundle・`NOT_INITIALIZED`（MP2-22）・ビルダーの写し・trigger（`scheduledTrigger` を含む）・識別子を確かめ、写しだけを main へ渡す
- main の開始で先に権限の状態を読み、`NotificationMapping.allowsAdding` が偽なら `add` を呼ばずに完了を `PERMISSION_DENIED`（10）で 1 回。真なら manager の `show`・`update`・`schedule` を呼ぶ。`update` は確かめで断ったとき前の通知・予約に触れない（manager を呼ばないので消さない）
- 状態の読みの失敗は 11.2 の写しで完了。確かめた後の状態の変化は守らない（MP2-13）
- 試験は偽の `Operations` で状態ごとに `add` が呼ばれるか・完了の値・`release` 1 回を見る（第 2 部 12.1 の「権限の事前の確かめ」の行）
- `vm_reset_permission` とほかのアプリの通知を消す処理を組の bundle id に変えるのも TB-6（親の決め）

### 8.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile` | 0 で終わる。39 が未実装 |
| Xcode 26.6 の build-for-testing（scheme `MacLibraryCApi`。arm64、ASan、TSan、x86_64）と Release の build | エラー 0、警告 0（`@testable import MacLibrary` を含む。増分のビルドの数え）。x86_64 だけ `[0.0, -1, -.infinity, …]` の型を推せなかったので `-Double.infinity` と書いた |
| Release の本体に `--library --architectures arm64,x86_64` | `symbols` が OK（65 の記号） |

### 8.4 VM で流すべきテスト

- `scripts/mac/test_mac.sh --where vm --capi` と `--where vm26 --capi`（4 通り）。新しいのは `NotificationInputTests`・`NotificationContentBuilderTests` と `HostlessProcessTests/testTheContentBuilderIsNotSupported`

## 9. TB-6 通知の操作とイベント（OP-21〜OP-41。第 2 部 5.4・6.3・11.2・12.1 の通知・bundle の無いプロセス・通知の受け手の行、12.2 の通知。2026-11-30）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストも UI テストも流していない）。`mac/MacLibrary/` と `mac/MacWorkspace.xcworkspace` には触れていない（監査表の木は変わらない）。

### 9.1 足したもの

| 所 | 中身 |
|---|---|
| `Notification/NotificationEntry.swift` | `Notification.h` の残り 34 の入口（権限・設定・show・update・schedule・削除・一覧・category・badge・起動の応答・受け手の登録と解除・結果の読み出しと `_free`）。`NOT_IMPLEMENTED_YET` は 39 から 5（Share の 5 つ）になった |
| `Notification/NotificationReceiver.swift` | 受け口。`Operations`（manager の完了の形の束。権限の状態を読む口を含む。試験で `use(_:)` で差し替える）。受付は既定の `Registry.accept`。入口の順は **bundle（`NOT_SUPPORTED`）→ `callback` の `NULL` → 入力の検査**。show・update・schedule は main の開始で状態を読み、`allowsAdding` が偽なら manager を呼ばずに `PERMISSION_DENIED`（MP2-13）。状態の読みの失敗は 11.2 の写し。権限の要求は `.applicationModal`（MP2-1）。イベントは 5.4 のとおり: 2 つの `EventLedger`（各 32 件保つ）の、どちらかの最初の挿入で hub に一度だけ登録し（`subscribeOnce`。外さない）、`NotificationEvent` を種類ごとの帳簿に分ける。受け手の登録と OP-38 は入口で `isDelegateInstalled`（MP2-22）を読み、まだなら戻り値で `NOT_INITIALIZED` |
| `Notification/NotificationMapping.swift` | 権限の選択肢のビット（ヘッダーのビットを system の値に 1 つずつ写す。0 は alert・sound・badge）、状態の値、11.2 の写し（`errorCode` から）、一覧の項目（予約は日時 -1、配信済みは 1970 からのミリ秒）、応答（userInfo はキーを並べた JSON、`/` を escape しない） |
| `Notification/NotificationHandles.swift` | 一覧・応答・設定の要求のハンドルと読み出し。`NULL`・種類違い・範囲外は `NULL`（`out_size` 0）、0、日時は -1 |
| 単体テスト（`mac/MacLibraryCApiTests/`） | `NotificationOperationTests`（偽の `Operations` で: 全操作の `NULL` の `callback`、入口の検査 17 行、ビルダーの写し、MP2-13 の状態ごとの行（`notDetermined`・`denied`・`unsupported` は `add` を呼ばず `PERMISSION_DENIED`、`authorized`・`provisional` は呼ぶ）、状態の読みの失敗、`add` の失敗、権限の要求（拒否は `NONE` で 0、ビット）、状態、`has_permission`・設定、削除 4 つ、一覧（C で読む）と読み出しの「無し」、category と `STORAGE_FAILED`、badge、11.2 の全行、`system_code` 0、別のスレッドから main を待たない。21 件）、`NotificationEventTests`（偽の `Events` で: 入口の拒否、別スレッドの拒否、OP-38 の拒否、`NULL` の解除、ハンドルを受け手ごとに、32 件保つ、設定の受け手が先でも応答を保つ、全部外して登録し直す、保っていたイベントの中での入れ替え、配っている最中の解除と登録、hub への登録は一度、値（空の返信・JSON・`launch`）、読み出しの「無し」、種類違い、起動の応答 4 件。18 件）、`NotificationTestSupport`（C のコールバック、`FakeNotifications`、閉じた既定 `failing`。試験の後も閉じたまま残す）、`NotificationInstallTests` に Swift の口で入れた後の `isDelegateInstalled`、`HostlessProcessTests` に OP-22〜OP-40 の `NOT_SUPPORTED`（`release` 1 回）と読み出し |
| UI テストのアプリ（`mac/MacLibraryCApiUITestApp/`） | `NotificationRows.swift`（10 行。C の関数だけを呼ぶ。`showHost` だけはわざと system を直に呼ぶ）。`main` で、ゲートの後に自分の delegate（`HostNotificationDelegate`。受けたものを結果の行に書く）、`ntk_notification_install`、受け手 2 つの登録（イベントを結果の行に書く）。窓は機能ごとの列を横に並べた（760×520） |
| UI テスト（`mac/MacLibraryCApiUITests/`） | `NotificationPermissionCApiUITests` の CP1（拒否 → `granted=0`、状態 `denied`、show が `PERMISSION_DENIED` でバナーが出ない）・CP2（許可 → `granted=1`、`authorized`）。`NotificationCApiUITests` の CN0（見張り。バナーと配信済みの一覧）・CN1（本文の押下 → 応答のイベント、userInfo の JSON、`launch=0`、起動の応答は none）・CN2（`Open`）・CN3（`Reply` と文字）・CN4（ライブラリを通さない通知が前の delegate に: presented と response が 1 回ずつ、ライブラリの受け手には来ない）・CN5（`cancel_all_scheduled_async` の完了の中の `schedule_async` が残る） |
| UI テストの Support | 新: `CApiNotificationCenter.swift`（サンプルの `NotificationCenterUI.swift` の写し。名前の置き換え、U-30 の試作の 4 つの関数を除いた、`QuietWatch` を持つ）、`CApiNotificationRules.swift`（サンプルの `NotificationRules.swift` の写し。`BannerAnchor` をこのアプリの名前と通知に、サンプルだけの表（最後のイベント・起動のコピー・一覧・秒の窓・U-30 の返信の状態）を除いた。`NotificationOverlayRule`・`CenterLayoutRule` などは変えていない）。変更: `CApiOverlay.swift`（サンプルの通知センターのラベルと `frontmostPID`）、`CApiApp.swift`（通知の 10 行、`press(_:_ token: NotificationToken)`、`state`・`hasKeyboardFocus`・`activate`・`notificationCenter(_:)`）、`DeviceRequirements.json`（9 件） |
| `scripts/mac/mac_ui_runner.py` | capi の組: `FEATURES` に Notification、`UI_CLASSES` に `NotificationCApiUITests`、`NOTIFICATION_CLASSES`、権限の段（`PERMISSION_CLASS`・`PERMISSION_ORDER` = CP1、CP2。各回の前に `ncreset`）、`SEPARATE_CLASSES`、`WATCH_TEST`（CN0）、`CLASS_MINIMUMS`。`CAPI_TRUSTED_FILES` を 8 つで固定し直した（`CApiApp`・`CApiNotificationCenter`・`CApiNotificationRules`・`CApiOverlay` が新しい値・新しい行。ほか 4 つは同じ値）。**サンプルの表は変えていない** |
| `scripts/mac/tests/test_mac_ui_runner.py` | capi の組の値（上）、信頼の 8 つ、アプリの行（`DialogRows`・`NotificationRows`）と `CApiRow` の一致、capi の計画（権限の段 → 共通 → Dialog → 通知の 1 件ずつ、最初に `ncui`、CN0 が見張り） |
| `scripts/mac/check_c_abi_contract_mac.py` | `NOT_IMPLEMENTED_YET` から通知の 34 を除いた（残りは Share の 5） |

### 9.2 設計の表に無く、ここで決めたこと（第 2 部への書き足しの候補）

- **MP2-23 の代わり**: `NotificationDomainError.isCategoryNotReadBack`（TB-0b）は `MacLibrary` にまだ無い。受け口は、`register_category_async`・`remove_category_async` の完了の `invalidCategory` を `STORAGE_FAILED` にする（`NotificationMapping.error(for:categoryChange:)`）。入口が `MacLibrary` の検査が断る値（id の空と 65 文字以上。数え方は同じ `String.count`）をすべて断るので、この 2 つの完了の `invalidCategory` は読み直しの失敗だけ、という形の推論。理由の文字列は比べない。TB-0b が入ったら `isCategoryNotReadBack` に替える
- 入口の順: bundle が無ければ、`callback` の `NULL` より先に `NOT_SUPPORTED`（`_create` と同じ）。受け手の登録は bundle → `NULL` → `NOT_INITIALIZED`
- 状態の完了の失敗の値は `NOT_DETERMINED`（0。「失敗のときの値は 0」の形）。知らない状態は `UNSUPPORTED`
- `remove_category_async` の id は category の id と同じ 1〜64 文字（空は入口で `INVALID_PARAMETER`）。`cancel_scheduled_async`・`remove_delivered_async` の id は `NULL` だけ断り、空は通す（何も消さず `NONE`。iOS と同じ）
- `update_async` の `identifier` は `MacLibrary` の `update(identifier:...)` にそのまま渡す。`MacLibrary` は content の id で置き換え、`identifier` を使わない。違っても断らない（今の Swift と同じ）
- `_date_millis_at` は負の日時と `Int64` に入らない日時も -1
- `subscribeOnce` は 2 つの帳簿の `onFirstInsertion` の両方から呼び、一度だけ hub に登録する。hub が拒んだら（install の前。入口で先に断るので起きない）ログだけ残し、登録し直さない
- UI テストの見張り（U-20）は CN0（サンプルの N4 と同じ形）

### 9.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile` | 0 で終わる。99 of 104、5 が未実装（Share） |
| Release の本体に `--library --architectures arm64,x86_64` | `symbols` が OK（99 の記号、2 つの arch） |
| Xcode 26.6 の build-for-testing（scheme `MacLibraryCApi`。arm64、ASan、x86_64）と Release の build | エラー 0、警告 0 |
| 同 TSan | エラー 0、警告は 4.3 で認めた `duplicate -rpath` の 1 だけ |
| 同（scheme `MacLibraryCApiUITestApp`、UI テストの target を含む） | エラー 0、警告 0 |
| `check-sources`（capi・sample） | どちらも通る |
| `test_mac_ui_runner`（230 件）、`test_check_c_abi_contract_mac`（78 件） | 通る（前者は skipped 8） |
| ログ | 受け口の各関数の先頭で全引数（pointer は有無、`user_data` は private、数・列挙・`errorCode`・真偽だけ public）。識別子・題・本文・返信・userInfo は出さない |

### 9.4 まだのこと

- **コールドスタートと `_is_launch` の UI テスト（12.2）は作っていない**。通知センターが LaunchServices で起こしたアプリには `NTK_HOST=vm` が無く、アプリの `VMGate` が `main` の最初で終わらせるため（install も受け手も動かない）。ゲートの形を変えるかは親の判断。`_is_launch` と起動の応答の値の写しは単体テスト（`NotificationEventTests`）で見ている
- 設定の要求のイベント（`openSettings`）の UI テストは作っていない（単体テストだけ）
- Share（OP-42・OP-43）は TB-7

### 9.5 VM で流すべきテスト

- 単体: `scripts/mac/test_mac.sh --where vm --capi` と `--where vm26 --capi`（4 通り）。新しいのは `NotificationOperationTests`（21）・`NotificationEventTests`（18）・`NotificationInstallTests/testTheReceiverReadsAnInstallMadeFromSwift`・`HostlessProcessTests/testEveryNotificationOperationIsNotSupported`・`testTheReadersWorkWithoutABundle`
- UI: `scripts/mac/test_mac.sh --where vm26 --capi-ui`（と `--where vm`）。権限の段の CP1・CP2（`ncreset` の後）、`NotificationCApiUITests` の CN0〜CN5（1 件ずつ、最初に `ncui`）。Dialog の CD1〜CD8 も同じ回で流れる。ボタンの網羅は 20 行

### 9.6 親の決め（TB-6 のコミット `d79ba3e9`・`cc66887b` の後、2026-11-30）

- 9.2 の細部の 2〜7 と 9.4 の設定の要求（UI テストは作らない）は推奨のとおり。9.2 の 1（`invalidCategory` → `STORAGE_FAILED`）は仮の形として認め、TB-0b（`isCategoryNotReadBack`）は TB-9 で版を上げるときにまとめて入れ、そのときに置き換える
- コールドスタートの UI テストは作る。`VMGate` を「`kern.hv_vmm_present` = 1」かつ「`NTK_HOST=vm` か、ランナーが VM の中に置く印のファイルがある」に広げる

### 9.7 `VMGate` の印とコールドスタートの UI テスト（9.6 の後）

| 所 | 中身 |
|---|---|
| `VMGate.swift`（5 か所、同じ byte） | 通る条件を「事実が 1」かつ「`NTK_HOST=vm` か、印が正しい」にした。印は `/private/tmp/ntk-vm-gate`、中身は 1 行 `ntk-vm-gate <回の id>`（回の id はランナーの `RUN_ID_PATTERN` と同じ形。末尾の改行 1 つは許す）。読むのは `lstat` で通常のファイル・この利用者のもの・128 byte 以下のときだけ（link・フォルダー・ほかの利用者のもの・大きいものは無し）。この Mac は事実が 0 なので、印があっても通らない。今の `allows(environment:hypervisorPresent:)` は残した（印なし） |
| `scripts/mac/test_mac.sh` | `VM_GATE_MARKER`。capi の UI の回の `vm_prepare` で、消してから `umask 077`・`set -C`（noclobber）で作る（link をたどらない）。`vm_finish` と次の回の `vm_clean` で消す。単体の回（`--capi`）は `NTK_HOST` を渡すので作らない。`vm_ui` の失敗の後の通知 UI の再起動に capi の 3 つの class を足した |
| UI テストのアプリ | `notification.showLater`（10 秒後の予約。11 行目） |
| Support | `CApiApp`: `showLater` の行、`waitForState`、`terminateForColdStart`・`adoptWokenProcess`（サンプルの形。コピーの印の照合はしない: capi の基底は `expectedLaunchCopy` を持たない。ランナーの `vm_unregister_outside` はそのまま効く）。`CApiNotificationRules`: `BannerAnchor.later`・`laterId` |
| UI テスト | `NotificationColdStartCApiUITests` の CC1（サンプルの NC1 の手順: `showLater` → 6 秒までに `notRunning`（超えたら `NTK-PRECONDITION:coldStartTiming`）→ 25 秒までに根 → 本文を押す（アプリは止まっている）→ 15 秒までに前面 → 起きたプロセスの最初の行が `event ... launch=1`、そのあと `launchResponse error=0 ... launch=1`、ほかの行は来ない）。`CApiSupportRuleTests` の CS4（印の規則: 事実 0・2・nil は印があっても断る、形の違う印を断る、link・フォルダー・無し・大きいファイルを読まない） |
| ランナー | capi の組の `UI_CLASSES`・`NOTIFICATION_CLASSES` に `NotificationColdStartCApiUITests`、`CLASS_MINIMUMS` に `{notification, coldstart}`。`CAPI_TRUSTED_FILES` を固定し直した（`VMGate`・`CApiApp`・`CApiNotificationRules`）。自己テスト: 印の形がランナーの回の id と同じ、作る・消す所、`vm_finish` の消す行、計画に CC1 |
| 確かめ | `test_mac_ui_runner` 230 件が通る（skipped 8）、`check-sources`（capi）が通る、build-for-testing（`MacLibraryCApi`・`MacLibraryCApiUITestApp`）がエラー 0・警告 0 |

- VM で流すもの: `--capi-ui` で CS4 と CC1 が増える（CC1 は通知の段の最後、1 件で `ncui` の後）。ボタンの網羅は 21 行。`--capi` の 4 つの型は `VMGate` が変わったので全件（ゲートの形の確かめ）

### 9.8 CD8 の直し（親の決め。VM の回の「`/tmp` と `/private/tmp`」）

- `DialogCApiUITests.testCD8_savePanel` の保存の答えを、行の形（`directory=`・`save=` の前まで）は文字で、フォルダーは両方の symlink を解いて（`NSString.resolvingSymlinksInPath`）比べる形にした。ファイルの名前は文字で比べ、`save` の親が `directory` と同じ文字であることも見る。C ABI が返す path の形は変えていない（パネルの答えのまま）。閉じた回の期待は今のまま
- 確かめ: `check-sources`（capi）が通る、`MacLibraryCApiUITestApp` の build-for-testing がエラー 0・警告 0。VM で CD8 を流して確かめる

### 9.9 Clipboard の 2 件（`ClipboardPasteboardTests.swift:29` の片づけの待ち。「`--capi` と CD3・CD7 の切り分け」）

- **分け方**: 試験の誤り。入口で断られたのではない（断られたなら `Entry.reject` がその場で `release` を呼び、待ちはすぐ終わる）。受け付けた後の完了が来ないのでもない（`MacClipboardManager.removePasteboard(_:completion:)` は `completeVoid` で同期に完了し、受け口はその中で完了と `release` を呼ぶ）。**受け口の開始の block が走っていなかった**: 待ちは `async` の `tearDown` の中で、そこでは試験の job そのものが main キューの block なので、入れ子の `RunLoop.main.run` は main キューを drain しない。受け口が `DispatchQueue.main.async` に積んだ開始は、`tearDown` が終わるまで走らない。`named()` で貼り付け板を作るのはこの 2 件だけで、片づけで待つのもこの 2 件だけ（落ちた 2 件と一致）。`release` の前の完了なので `AFTER-RELEASE` にも数えられない（記録の「来ない」と合う）。第 1 部 5.7 の違反ではない
- **直し**: `ClipboardTestSupport` に `awaitMain`（`Task.sleep` で main actor を明け渡しながら待つ。10 秒）と `settleMainAsync` を足した。`ClipboardPasteboardTests.tearDown` は削除の戻り値を確かめ（`NONE` であること）、受け付けたときだけ `awaitMain` で `release` を待ち、完了の行と `release` を確かめる。断られたときは `release` だけが来ていることを確かめる
- 同じ形: `NotificationOperationTests`・`NotificationEventTests` の `tearDown` の `settleMain` も効いていなかったので `settleMainAsync` にした。`DialogEntryTests`・`DialogReceiverTests` の `async` の `tearDown` の `settleMain` も同じく効かないが、待つためでなく（効かなくても試験は落ちない）、TB-4 の係のものなので触れていない
- 確かめ: build-for-testing（`MacLibraryCApi`。arm64・TSan）がエラー 0、警告は認めた 1 件だけ。VM の `--capi` で 2 件を流して確かめる

### 9.10 CD3 の直し（「`--capi` と CD3・CD7 の切り分け」の撮る時刻）

- `Support/CApiApp.swift` の `CApiAlert.iconColorShares` は、アイコンの要素の screenshot を 0.1 秒ごとに読み、続けて 2 回の PNG が同じになったものを使う（上限 5 秒。超えたら `NTK-STEP:alert` で失敗）。固定の待ちは入れていない。`CAPI_TRUSTED_FILES` の `CApiApp.swift` を固定し直した
- 残る心配: 現れる途中の画像が 0.1 秒の間で変わらない形（全く描かれていない枠が 2 回続くなど）なら、それを読んでしまう。VM の 1 秒待ちの結果では、描き終わった後に安定していた。VM で CD3 を数回流して確かめる
- 確かめ: `check-sources`（capi）、`test_mac_ui_runner` 230 件、`MacLibraryCApiUITestApp` の build-for-testing がエラー 0・警告 0

### 9.11 TB-6 の Codex のレビュー v1（A 0・B 2・C 1。親の判定で閉じる）の B-2 と、Dialog の試験の揃え

- B-1（コールドスタート）は 9.7（`1253e7e3`）で対応済み。C-1（`invalidCategory` の仮の写し）は TB-9 の TB-0b で置き換え、それまで第 2 部に「仮の形、TB-0b は未完了」と書く（文書のまとまり）
- **B-2**: `vm_ui` の、失敗の後に Notification Center を再起動する class を、組から決める形にした。ランナーに `notification-class --class <name>`（組の `NOTIFICATION_CLASSES` と `PERMISSION_CLASS` のどれかなら 0）を足し、`vm_ui` は `failed` が 1 でそれが 0 のときだけ再起動する。サンプルは今と同じ 4 つ、capi は 3 つ。自己テストを 1 件（両方の組の集まり、コマンドの終わりの値、シェルに固定の列挙が残らないこと）
- `DialogEntryTests`・`DialogReceiverTests` の `async` の `tearDown` の `settleMain` を `settleMainAsync` にした（9.9 と同じ理由。親の決め）
- 確かめ: `test_mac_ui_runner` 231 件（skipped 8）、`bash -n`、build-for-testing（`MacLibraryCApi`。arm64・TSan）がエラー 0

### 9.12 細部の文書（9.2 の細部と 9.6 の決め）

- 第 2 部: 5.4（hub への一度だけの登録、拒まれたらログだけ）、6.3（category の仮の形と「TB-0b は未完了」、入口の順、識別子、値）、11.2（`isCategoryNotReadBack` の行に仮の形）、12.2（コールドスタートの `VMGate` の印、設定の要求は単体だけ）、17.3（細部の一覧）、付録 A.4 の注
- `Notification.h` の Doxygen: bundle が無いときの `NOT_SUPPORTED` が最初、状態の失敗の値、show・update・schedule の `PERMISSION_DENIED`、`update` の `identifier`、削除の空の id、category の `STORAGE_FAILED` と id の 1〜64 文字、受け手の `NOT_INITIALIZED` の順、`_date_millis_at` の -1。宣言は変えていない（ASCII のまま）
- 確かめ: `check_c_abi_contract_mac.py --require-compile --require-complete` が 0 で終わる

## 10. TB-7 Share（OP-42・OP-43。第 2 部 6.4・11.4・12.1 の Share の行、12.2 の Share。2026-11-30）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストも UI テストも流していない）。`mac/MacLibrary/` には触れていない。

### 10.1 足したもの

| 所 | 中身 |
|---|---|
| `Share/ShareEntry.swift` | `Share.h` の 5 つの入口。**`NOT_IMPLEMENTED_YET` は 0**（104 of 104） |
| `Share/ShareMapping.swift` | 入口の読み（iOS の形）: 項目 0 は `EMPTY_CONTENT`（項目を読む前）、kind の範囲外・`NULL` の値・予約の欄・件数のある `NULL` の配列は `INVALID_PARAMETER`。ピッカーは項目と除くサービスの題、名指しは項目・受け手・件名。サービスの名前は `NULL`・空で `INVALID_PARAMETER`（知らない名前は完了で `NO_SHARE_TARGET`）。11.4 の写し（`errorCode` から。知らない値は `UNKNOWN`） |
| `Share/ShareHandles.swift` | 結果のハンドル（`_completed`、`_service_name`）。`NULL`・種類違いは 0 と `NULL`（`out_size` 0） |
| `Share/ShareReceiver.swift` | 受け口。`Operations`（`MacShareManager` の 2.0.0 の口: ピッカーは `.foreground` と `.presenter` の基点、名指しは `shareViaService(content:serviceName:presenter: .foreground)`。試験で `use(_:)`）。受付は既定の `Registry.accept`。取り消しは無い |
| 単体テスト `ShareTests` | `MacShareManager(repository:)`（`@testable`。ライブラリの本物の列と規則）の上に、結果を待たせる `HeldShareRepository` で: 入口の検査 14 行、値がライブラリに届く（4 つの kind、除く題、受け手、件名）、**同時の 2 つ目**（ピッカーと名指しのどちらも、1 つ目が待つ間は完了で `SHOW_FAILED`、リポジトリに届かない。1 つ目は後で完了し、その後は受け付ける）、ライブラリの失敗と `system_code` 0、11.4 の全行、読み出しの「無し」。6 件。何も表示しない |
| UI テストのアプリ | `ShareRows.swift`（3 行: ピッカー、同時に 2 つ、隠れてから名指し（無いサービスの名前。前面の確かめが先なので `NOT_FOREGROUND`、前面でも何も開かない））。窓は 3 列（1000×520） |
| Support | `CApiApp.swift`: share の 3 行（`sharepicker`）、`press(_:_ token: SharePickerToken)`、`sharePicker(_:)` と `CApiSharePicker`（サンプルの `SharePicker` の形: 1 つの popover、Escape は前面と最前面の確かめの後、Copy は 26 だけ）。`CApiOverlay.swift`: `copy` のラベル。`CAPI_TRUSTED_FILES` を固定し直した |
| UI テスト `ShareCApiUITests` | CH1（Copy → `completed=1 name=Copy`。26 だけ）、CH2（同時の 2 つ目が `error=19`、Escape で 1 つ目が `completed=0`）、CH3（Escape → `completed=0 name=nil`）、CH4（隠れてから名指し → `error=6`、何も出ない） |
| ランナー | capi の組に Share（`FEATURES`・`UI_CLASSES`・`CLASS_MINIMUMS` `{sharepicker}`・`OS_ONLY_TESTS` に CH1 を 26 だけ）。capi の全件の回の条件（`full_run_refusal`）を「除外は別の macOS だけの試験（`osOnly` で `OS_ONLY_TESTS` にあるもの）だけ許す」に広げた（15 では CH1 が除かれるため）。自己テストを合わせた（組の値、行、計画、15 の基準） |
| `scripts/mac/check_c_abi_contract_mac.py` | `NOT_IMPLEMENTED_YET = ()` |

### 10.2 設計の表に無く、ここで決めたこと

- 同時の 2 つ目の `SHOW_FAILED` は、入口の戻り値でなく**完了**で来る（受付の後、main で `MacShareManager` の列が `alreadyInProgress` を返す。ヘッダーの「at once」はすぐの完了）
- サービスの名前の `NULL` と空は入口で `INVALID_PARAMETER`
- 名指しの要求の受け手の配列は、件数 0 で `NULL` を許す。件名の `NULL` は無し
- 入口の順: `callback` の `NULL` → サービスの名前 → 要求（項目 0 の `EMPTY_CONTENT` は項目を読む前）

### 10.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile --require-complete` と Release の本体の `--library --architectures arm64,x86_64` | 0 で終わる。104 of 104、`complete` が OK、`symbols` が OK（104 の記号） |
| Xcode 26.6 の build-for-testing（`MacLibraryCApi` の arm64・ASan・TSan・x86_64、`MacLibraryCApiUITestApp`）と Release の build | エラー 0、警告 0（TSan の認めた 1 件のほかは無し） |
| `check-sources`（capi）、`test_mac_ui_runner` 231 件（skipped 8）、`test_check_c_abi_contract_mac` 78 件 | 通る |

### 10.4 VM で流すべきテスト

- 単体: `--capi`（4 つの型）。新しいのは `ShareTests`（6 件）
- UI: `--capi-ui`。26 は CH1〜CH4、15 は CH2〜CH4（CH1 は `osOnly`）。ボタンの網羅は 24 行（15 でも `share.pickerText` は CH3 が押す）。CH1 の Copy は一般の貼り付け板に書く（VM だけ、`clipboard`）

### 10.5 細部の文書（10.2 の 1〜3。親が認めた。2026-11-30）

- 第 2 部: 6.4 に「同時の 2 つ目は受付の後の完了で `SHOW_FAILED`」「入口の順とサービスの名前の `NULL`・空」、11.4 の `alreadyInProgress` の行に完了であること、17.4（細部の一覧）、付録 A.5 の注。`Share.h` の Doxygen にも同じ。宣言は変えていない（ASCII のまま）
- 10.2 の 4（`full_run_refusal` の広げ方）は Codex の結果を見て親が決める。5（窓の幅）は VM で確かめる
- 確かめ: `check_c_abi_contract_mac.py --require-compile --require-complete` が 0 で終わる

### 10.6 TB-7 の Codex のレビュー v1（A 1（致命的 1）・B 2・C 1）の直し

| 指摘 | 直したこと |
|---|---|
| A-1（CC1 が起きたアプリを今回のビルドのコピーと照らしていない） | アプリが `capi.launchCopy`（`copy=<12 hex>`。`Bundle.main.bundlePath` の実パス（`realpath`）の SHA-256 の先頭 12 桁。ランナーの `copy_mark` と同じ作り）を出す（`LaunchCopy.swift`）。CC1 は止める前に、出した印と、その PID の `bundleURL` の実パスの印を `NTK_EXPECTED_COPY` と照らし（`checkLaunchCopy`）、起きた後にも同じ 2 つを照らす（`adoptWokenProcess(_:expected:timeout:)`）。Support は CryptoKit を import できない（閉じた規則）ので、純粋な `SHA256Digest` を `CApiNotificationRules.swift` に置いた。CS5: SHA-256 の既知の 3 値、ランナーの `copy_mark` と同じ 2 つの値（ランナーの自己テストも同じ 2 つを持つ）、別のコピー・形の違う印をいつも断る。`CApiUITestCase.expectedLaunchCopy` を戻した。`vm_unregister_outside` は `lsregister -u` の成否を出し、もう一度 dump して回の外のコピーが 1 つでも残れば準備を失敗にする（無視しない） |
| B-1（印の末尾） | LF を 1 つだけ除き、`\A…\z` で全体を照らす（二重 LF は断る）。CR と CRLF は断る（Swift では `"\r\n"` が 1 文字なので LF として除かれない）。CS4 に CR・CRLF・LF の後の CR・2 行・先頭の LF を足した |
| B-2（印の読み方） | `open(O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)` で 1 つの FD、`fstat` で通常のファイル・この利用者・128 byte 以下、最大 129 byte を読み 128 を超えたら断る、UTF-8 でなければ断る、`defer` で全部の道で閉じる。`allowsThisProcess` は事実が 1 でなければファイルを開かない。`NTK_HOST=vm` ならファイルを読まない。CS4 に上限ちょうど・UTF-8 でないものを足した |
| C-1（osOnly の免除） | `full_run_refusal(plan, records, env)`: 除外がある計画は、計画の `osMajor` と環境の OS の major が同じでなければ断る。免除は `OS_ONLY_TESTS` の OS が計画の OS と違う試験だけ。自己テスト: 15 の計画を 26 の環境で、26 で CH1 を osOnly にした計画を、それぞれ断る |

- 5 つの `VMGate.swift` は同じ byte。`CAPI_TRUSTED_FILES` を固定し直した（`VMGate`・`CApiApp`・`CApiNotificationRules`・`CApiUITestCase`）
- 確かめ: `test_mac_ui_runner` 231 件（skipped 8）、`check-sources`（capi）、`bash -n`、build-for-testing（`MacLibraryCApiUITestApp`、`MacLibraryCApi` の arm64・TSan）がエラー 0（TSan は認めた 1 件）
- VM で流すもの: `--capi-ui` の CC1（印の 2 つの照らし）・CS4・CS5、`--capi` の全件（`VMGate` が変わった）

## 11. TB-8 main を待たないこと・競合の再現・ASan と TSan（第 2 部 12.1、13 章。2026-11-30）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストは流していない）。`mac/MacLibrary/` には触れていない。

### 11.1 足したもの

| 所 | 中身 |
|---|---|
| `mac/MacLibraryCApiTests/ThreadContractTests.swift`（iOS の `ThreadContractTests` の形） | **全 104 関数の表**（`everyFunction`）。`testTheTableIsEveryFunction`: 表の名前が 104 で重ならず、試験を組んだ木の公開ヘッダー（`#filePath` から `mac/MacLibraryCApi/include/NativeToolkitC/*.h`。ホストが埋め込む framework はヘッダーを外して写すので読めない）の関数と同じ集まりで、どれも `dlsym` で出ている。`testNoFunctionWaitsForTheMainThread`: main を止めた（試験が main で別のスレッドを待つ）まま、各関数が 5 秒以内に期待の値で戻り、呼び出しの中で何も走らず、受け付けたものは main で完了 1 回・`release` 1 回（main 以外のコールバックが無い）。install だけは main 以外で `WRONG_THREAD`。`testEightThreadsTimesTwentyFiveCalls`: 8 スレッド × 25 回を main を止めたまま同時に（Dialog・Clipboard の検出・前面の変化・通知の show・一覧・Share・2 種類の受け手）。全部 `NONE` で戻り、それぞれ完了 1 回（Share は列で 1 つ以外が `SHOW_FAILED`）・`release` 1 回、要求の ID が重ならない。競合: Clipboard の検出の 8 スレッドの取り消しと main の完了（どちらが先でも 1 回ずつ）、通知の受け手の main 以外の解除の前に積まれた配り（届かず、次の受け手に順に）、通知の受け手の解除と配り 200 回、Clipboard の変化の受け手の解除と変化 100 回（`done` が先、`release` の後に変化が来ない、hub の handler が全部外れる） |
| 何も出さない作り | Dialog は呼び出しの中で取り消す（ホストに窓も無い）、Clipboard は試験の名前付きの貼り付け板（検出は呼び出しの中で取り消すので読まない）、通知は `FakeNotifications` と偽の `Events`、Share は `ImmediateShareRepository`（すぐ「閉じた」で終わる）。試験の後は閉じた偽物を残す |
| `scripts/mac/tests/test_check_c_abi_contract_mac.py` の `ThreadContractTable` | この Mac で照らす: 公開ヘッダーの 104 関数がどれも `everyFunction` の表に 1 回ずつ、ほかの名前は無い |

### 11.2 第 2 部 12.1 の行と試験（全関数が対象に入っていること）

| 12.1 の行 | 試験 |
|---|---|
| main を待たない（install のほかの全関数） | `ThreadContractTests.testNoFunctionWaitsForTheMainThread`（104 関数。表は `testTheTableIsEveryFunction` と `ThreadContractTable` で照らす。2a の照合でヘッダー・入口・出す記号が同じ 104） |
| 完了（ちょうど 1 回、main、戻った後。`release` 1 回） | 同上と、各機能の試験（`ClipboardListenerTests`・`ClipboardPasteboardTests`・`DialogReceiverTests`・`DialogManagerTests`・`NotificationOperationTests`・`NotificationEventTests`・`ShareTests`）。`release` の後のコールバックと 2 回目の `release` は全試験で数え（`ProbeKeeper`・`TestProcess`）、`LateCallbackCheckTests` がその数えを確かめる |
| 多くのスレッド | `testEightThreadsTimesTwentyFiveCalls` |
| Dialog の取り消し（MP2-19: 始まる前・列の中・表示中、完了の中・並ぶ別スレッド・ID の直後） | `DialogReceiverTests`（並ぶ取り消し 40 回を含む）、`DialogManagerTests`、UI の CD4〜CD6 |
| Clipboard の取り消し（OP-14） | `ClipboardListenerTests`、`ThreadContractTests.testCancelsFromEightThreadsAgainstTheMainThreadsCompletions` |
| Clipboard の受け手（6.1 の状態の表） | `ClipboardListenerTests`、`ThreadContractTests.testAChangeListenerRemovedOffTheMainThreadAgainstChanges` |
| 通知の受け手（5.4、配っている最中の解除と登録） | `NotificationEventTests`、`ThreadContractTests.testADeliveryQueuedBeforeARemovalOffTheMainThreadIsNotDelivered`・`testRemovalOffTheMainThreadAgainstDeliveriesThroughC` |
| Share の同時の 2 つ目 | `ShareTests`、`testEightThreadsTimesTwentyFiveCalls` の Share |
| Registry・帳簿そのもの | `RegistryTests`・`RegistryStartingHereTests`・`EventLedgerTests`（TB-2 の写し） |
| ASan・TSan | `--capi` の 4 つの型（通常・ASan・TSan・x86_64）で全件。この Mac では 4 つとも build-for-testing まで |

### 11.3 確かめたこと

| 確かめ | 結果 |
|---|---|
| Xcode 26.6 の build-for-testing（`MacLibraryCApi` の arm64・ASan・TSan・x86_64） | エラー 0、警告 0（TSan は認めた 1 件のほかは無し） |
| `test_check_c_abi_contract_mac`（79 件。`ThreadContractTable` を含む） | 通る |
| `check_c_abi_contract_mac.py --require-compile --require-complete` | 0 で終わる（TB-7 で確かめた。TB-8 はヘッダーを変えていない） |

### 11.4 VM で流すべきテスト

- `--capi`（15・26、4 つの型）で全件。新しいのは `ThreadContractTests`（7 件）。iOS と同じく、main を止めたまま待つ試験なので、1 件が数十秒かかりうる（各呼び出しの上限は 5 秒、8 × 25 は 30 秒）

## 12. `MacLibrary` に触れるまとまり（TB-0b・版の 2.0.0・15 の N22・監査表。2026-11-30。親の指示で 1 回にまとめた）

この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストは流していない）。この依頼に限り `mac/MacLibrary/` と `mac/MacLibraryExample/` に触れた。

### 12.1 TB-0b（MP2-23）

| 所 | 中身 |
|---|---|
| `MacLibrary/Notification/Domain/Error/NotificationDomainError.swift` | `public var isCategoryNotReadBack: Bool`: `invalidCategory` の理由が `NotificationCategoryQueue.notReadBackReason`（175 行の読み直しの失敗が投げる、ライブラリの内の定数）のときだけ真。ほかの case と検査の失敗は偽。比べるのはライブラリの中の同じ定数で、C ABI の受け口は理由の文字列を比べない |
| Swift のテスト | `NotificationDomainErrorTests`: 読み直しの失敗だけが真（検査の 2 つの理由、ほかの case に同じ文字列を入れたもの、`invalidUserInfo`・`delegateNotInstalled` は偽）、`registerCategory`・`removeCategory` の検査の失敗（空の id）は偽。`NotificationOperationTests.aChangeIsReadBackBeforeItCompletes` に `isCategoryNotReadBack` が真であること |
| C ABI | `NotificationMapping.error(for:)` は `invalidCategory` を `isCategoryNotReadBack` で分ける（真は 13、偽は 1）。TB-6 の仮の `categoryChange` を外した。`NotificationOperationTests`（C ABI）: 読み直しの失敗は 13、検査の失敗は 1（register・remove とも）、11.2 の表に読み直しの行 |
| 文書 | 第 2 部 6.3・7 章・11.2・17.3・付録 A.4 の注から「仮の形」を外した。Swift の設計書の 3.3 の移行の表・付録 A・20 章の履歴に足した |
| swiftinterface | `results/swiftinterface/MacLibrary-after-2-tb0b.swiftinterface`（Xcode 26.3、Release、`generic/platform=macOS`）、差は `2026-11-30-stage2-tb0b.diff`（`isCategoryNotReadBack` の 1 つだけ）。26.3 と 26.6 の `swift-frontend -typecheck-module-from-interface` で型検査が通った。`check_c_abi_contract_mac.py` の `SWIFT_INTERFACE` をこの interface にした |
| 確かめ | build-for-testing（scheme `MacLibrary`、26.6 と 26.3）がエラー 0・警告 0。`MacLibraryCApi` の build-for-testing がエラー 0・警告 0。`check_c_abi_contract_mac.py --require-compile --require-complete` と自己テスト 79 件が通る |

### 12.2 版を 2.0.0 に揃えた（MP1-21）

- **理由（1 行）**: C ABI（`MacLibraryCApi`）を足したことと、bundle id・Swift 6・公開の口の変更・deprecated などの壊れる変更があるので、`MacLibrary` も `MacLibraryCApi` と同じ 2.0.0 にする（同じビルドの 2 つの framework は同じ版。`VersionCheck`）
- `mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj` の `MARKETING_VERSION` を 1.3.0 から 2.0.0 にした（framework と `MacLibraryTests` の Debug・Release の 4 か所。`CURRENT_PROJECT_VERSION` は 11 のまま）。組んだ 2 つの framework の `CFBundleShortVersionString` がどちらも 2.0.0 であることを確かめた
- 試験の前提: `EntryFoundationTests` は「違えば 1 行、同じなら 0 行」のどちらでも通る形だったのを、「`MacLibrary` は 2.0.0、`compare` は `.same`、`[VersionCheck]` のエラーの行（error・fault）は 0」と決まった形にした（違うときの `compare` の値は今の行で見る）
- **ビルドのスクリプトの版の書き換えの範囲**（企画の 2b の行）: `scripts/mac/build_mac_library_xcframework.sh` の `update_pbxproj_versions` は、`-v` か release のとき `mac/MacLibrary/MacLibrary.xcodeproj` の 1 つだけを書き換える（`MacLibrary` の module だけを受け付ける）。`MacLibraryCApi` とサンプルの pbxproj には及ばない。そのため `-v` に 2.0.0 以外を渡すと 2 つの framework の版が違い、`VersionCheck` が違いの行を出す。release で `CURRENT_PROJECT_VERSION` を 1 つ上げて書き換えるのも同じ範囲。capi の xcframework を足す TB-9 で、書き換えをやめるか、2 つの project を同じ値にする形に絞る（今回は変えていない）
- 確かめ: build-for-testing（`MacLibraryCApi`、`MacLibrary` の 26.6 と 26.3）がエラー 0・警告 0

### 12.3 15 の N22 の揺れ（「TB-0 の VM」）と、TB-7 の確かめ v2 の B-1

- **規則**: サンプルの `Support/NotificationRules.swift` の `CenterLayoutRule.closingRoot` に、15 の本文の押下に限って、閉じていく根の形（根が消え、根の強調の付いた枠（`highlighted(root.frame)`）の identifier の無い group が 1 つ、親が同じ）を通す行を足した。15 では強調の枠だけ（根そのものの枠は 26 だけ）、本文の押下だけ（Options・メニューの項目・権限の問い合わせは今のまま）。`afterClick` は今と同じく、根が消えたときに 1 つだけ外す
- **SupportRuleTests**: 今まで `.cannotTell` と確かめていた「根が無く強調の枠だけが残る 1 回の読み」（N22 の落ち方そのもの）を `.clear` に改め、反例（ほかの押下 2 つ、根そのものの枠、1 pt ずれ、2 つ、別の親、ほかの group が増えた、押す前の根が 2 つ）を足した
- **capi の写し**: `CApiNotificationRules.swift` にも同じ規則が要る（15 の CN1・CN4・CC1 が本文を押す）ので揃え、`CApiSupportRuleTests` の CS6 で同じ正例と反例（と 26 は今のまま）を確かめる
- **信頼の表**: サンプルの `TRUSTED_FILES` の `NotificationRules.swift` と、`CAPI_TRUSTED_FILES` の `CApiNotificationRules.swift` を固定し直した。サンプルの組の値の digest（自己テストの `SAMPLE_DIGEST`）を取り直した。変わったのはこの 1 つの値だけであることを、元の値に戻して `93e008b0…` に戻ることで確かめた
- **TB-7 の確かめ v2 の B-1**（`lsregister -dump` の `|| true`）: `vm_lsregister_outside`（dump の失敗と、取れても空の dump は失敗。成功の dump だけを読む）を分け、`vm_unregister_outside` は dump の失敗・個々の `-u` の失敗・`-u` の後にも残るコピーのどれでも準備を非 0 で止める。取れた dump に回の外のコピーが無いときだけ進む。自己テスト `test_the_vm_unregisters_every_copy_outside_the_run_or_stops` は本物の 2 つの関数を、偽の `lsregister` の上で bash で走らせ、7 つの分岐（外のコピー無し、回のコピーだけ、外を外せた、dump の失敗、空の dump、2 回目の dump の失敗、`-u` の失敗、`-u` の後も残る、何も登録が無いときの dump の失敗）を確かめる（自己テストの守りのとおり、PATH と HOME は 1 つのフォルダー）
- 確かめ: `check-sources`（sample・capi）、`test_mac_ui_runner` 232 件（skipped 8。監査表の木の 1 件は 12.4 で取り直す）、`bash -n`、build-for-testing（`MacLibraryExample` の 26.6 と 26.3、`MacLibraryCApiUITestApp`）がエラー 0・警告 0
- VM で流すもの: サンプルの `--feature Notification`（15 の N21・N22・NC1 と 26 の全件）、`--capi-ui`（CS6、15 の CN1・CN4・CC1）

### 12.4 単体テストの監査表（`scripts/mac/mac_unit_audit.json`）の取り直し

- 監査の木（`AUDIT_TREE_PATHS`）が変わったのは、12.1 の `NotificationDomainError.swift`・2 つの試験のファイルと、12.2 の `MacLibrary.xcodeproj` の版。suite の本体と、その suite が組むものを読み直した
- 変わった suite: `NotificationDomainErrorTests`（新しい試験は `MacNotificationManager(repository:categoryCenter:)` を `MockNotificationRepository` と記憶の中の `FakeNotificationCategoryCenter` で作り、空の id の `registerCategory`・`removeCategory` は列と center の前の検査で断られる。`UNUserNotificationCenter.current()` に届かない。理由を書き直した）、`NotificationOperationTests`（`isCategoryNotReadBack` を読む `#expect` を 1 つ足しただけ。理由に 1 文足した）。数える語（`AUDIT_PATTERNS`）はどちらも変わらない
- `treeHash` を `eb83507f…` に取り直し、`review` は null（別のモデルのレビューは親が頼む）。`auditedBy` を「stage 2 TB-0b, version 2.0.0 and N22 re-audit」にした
- 確かめ: 今のままでは `expired`（理由はレビューが無いことだけ）。仮のレビュー（同じ木と表の digest、監査と別のモデル）を当てると、問題 0、41 の suite がすべてこの Mac で流せる、目録の照らしも問題 0。`test_mac_ui_runner` 232 件が通る（skipped 8）
- まとめての確かめ（12.1〜12.4 の後）: build-for-testing（`MacLibraryCApi` の arm64・ASan・TSan・x86_64、`MacLibraryCApiUITestApp`、`MacLibrary` と `MacLibraryExample` の 26.6 と 26.3）と Release の build がエラー 0・警告 0（TSan は認めた 1 件）。`check_c_abi_contract_mac.py --require-compile --require-complete --library`（104 の記号、2 つの arch）と自己テスト 79 件が通る
- VM で流すもの: `MacLibraryTests`・`MacLibraryExampleTests` の全件（15 と 26。`NotificationDomainErrorTests` の 2 件が新しい）、サンプルの UI テスト（`--feature Notification` を両方の VM で）、`--capi` の 4 つの型の全件、`--capi-ui`

### 12.5 Codex のレビュー（`review/maclib2-codex-v1.md`。A 0・B 0・C 1）の C-1

- 指摘: `isCategoryNotReadBack`（Domain）が Data 層の `NotificationCategoryQueue.notReadBackReason` を直に読んでいた（`common.md` の「Domain は他の層に依存しない」に反する）
- 直し: 理由の定数を Domain の internal な `NotificationDomainError.notReadBackReason` に置き、`isCategoryNotReadBack` と queue の失敗の生成（`throw .invalidCategory(reason:)`）の両方がそれを参照する。queue の `notReadBackReason` は Domain の値を指す別名として残した（試験が読む）。Domain から Data への参照は無くなった。公開の case・reason の文字列・`errorCode` は変えていない
- swiftinterface: 26.3 の Release で組み直し、`MacLibrary-after-2-tb0b.swiftinterface` と同じ（差なし。internal の移動だけ）
- 監査表: `treeHash` を `52a38708…` に取り直し、review は null。仮のレビューで問題 0、41 の suite
- 確かめ: build-for-testing（`MacLibrary` と `MacLibraryExample` の 26.6 と 26.3、`MacLibraryCApi` の arm64・TSan）がエラー 0・警告 0。`test_mac_ui_runner` 232 件が通る

### 12.6 TB-6・TB-7 の VM の回（「TB-6 の VM」）で見つかった 2 つ

**CP1（ライブラリの誤り）**

- 原因: system は「許可しない」を `granted == false` と `UNError.notificationsNotAllowed`（`UNErrorDomain` 1）の組で返す（MM-13 の測りのとおり）。`NotificationRepositoryImpl.requestAuthorization` が error を先に見るので、新しい口でも `permissionRequestFailed` になり、C では 20 だった
- 1.x の確かめ: 1.x の repository（`0e78cb5f`）も error を先に見て、この組を `permissionRequestFailed` で返していた。今の口と deprecated の helper はこのまま（K-9）
- 直し: repository の写しを純粋な `requestResult(granted:error:)`（internal）に切り出した（振る舞いは同じ）。新しい口の答えを `MacNotificationManager.newRequestAnswer`（internal）にし、`permissionDenied` と、`permissionRequestFailed` の `UNErrorDomain` 1 を `.success(false)` にする。ほかの失敗は今のまま。center は差し替えられない型なので、`granted == false` は「repository が error を返すのは system が error を付けたときだけ」で照らす（試験は純粋な関数と偽の repository）
- Swift のテスト: 1b の期待（新しい口で `UNErrorDomain` 1 は失敗）を `false` に改め、ほかの error 2 つは失敗のまま。`theSystemsDenialIsFalseOnlyForTheNewRequest`: `requestResult` の 4 つの組と、その結果を偽の repository に入れた新しい口・今の口
- swiftinterface: 26.3 の Release で組み直し、`MacLibrary-after-2-tb0b.swiftinterface` と差なし（公開の口は変わらない。新しいファイルは作っていない）
- Swift の設計書の 8.5.7 の表と 20 章の履歴。監査表: `NotificationOperationTests` の理由に 1 文、`treeHash` を `d9ba601b…` に、review は null。仮のレビューで問題 0、41 の suite
- VM で確かめる: `MacLibraryTests`、`--capi-ui` の CP1（`granted=0`、`status=1`、拒否の後の `showImmediate` が `error=10`）

**UI テストのアプリの窓の幅**

- 原因: 結果の行（`ResultLine.field`）が文字の長さで幅を決め、長い行で窓が 1167〜1200 に広がり、VM の 1024×768 の画面の外に出た
- 直し: 結果の行の幅を 960 に決め、1 行で末尾を切る（`byTruncatingTail`。圧縮の抵抗を低く）。窓は `contentMinSize`・`contentMaxSize` を 1000×520 にして大きさを変えない。UI テストは結果の行のアクセシビリティの値（`value`）を読むので、`add` で `setAccessibilityValue` に全文を置く（画面で切れても値は全文）。Support と試験は変えていない
- 確かめ: build-for-testing（`MacLibraryCApiUITestApp`、`MacLibraryCApi` の arm64・TSan、`MacLibrary` と `MacLibraryExample` の 26.6 と 26.3）がエラー 0・警告 0、`check-sources`（capi）、`test_mac_ui_runner` 232 件
- VM で確かめる: `--capi-ui` の全件の間、窓が 1000 のままであること（長い行の CN1 の JSON、CC1、CP1）

### 12.7 26 の CC1（2 回中 2 回）と CH1（2 回中 1 回）

- **CC1**（`NTK-STEP:launchCopy expected exactly one capi.launchCopy, found 0`。起こした後）: `adoptWokenProcess` が、窓を待つ前に印を読んでいた（前面になった時刻には窓の要素がまだ無く、0.2 秒後にはあった）。窓を待ち（画面の中を確かめ）、`capi.launchCopy` が 1 つになるまで上限つき（`launchTimeout` 10 秒）で待ってから、`checkLaunchCopy`（出した印と、PID の `bundleURL` の実パスの印の 2 つ）を必ず行う形にした。照らしは緩めていない
- **CH1**（`NTK-STEP:copyMissing the share picker has no Copy`）: 原因は分からない。Copy を上限つき（`copyTimeout` 5 秒、0.2 秒ごとにピッカーを読み直す）で待ち、無ければ失敗の文にピッカーのボタンの数と、各ボタンの identifier と label を入れる。label は `CApiSystemLabels.serviceTitles`（system のサービスの題、英と日）のときだけ文字で出し、ほかは文字数だけ（ピッカーが出す人や機器は利用者のもの）
- `CAPI_TRUSTED_FILES` を固定し直した（`CApiApp.swift`・`CApiOverlay.swift`）。確かめ: `check-sources`（capi）、`test_mac_ui_runner` 232 件、`MacLibraryCApiUITestApp` の build-for-testing がエラー 0・警告 0
- VM で確かめる: 26 の CC1 と CH1 を数回
- Codex の確かめ（A 0・B 1）の B-1: CH1 の失敗の文で、ボタンの identifier も既知の固定の値（`CApiSystemLabels.serviceIdentifiers`: AppKit の `NSSharingService.Name` の定数と、コピーとリーディングリストのサービスの名前）のときだけ文字で出し、ほかは文字数だけ（空は `-`）にした。`CAPI_TRUSTED_FILES`（`CApiApp.swift`・`CApiOverlay.swift`）を固定し直した。`check-sources`（capi）、`test_mac_ui_runner` 232 件、UI のスキームの build-for-testing がエラー 0・警告 0

## 13. TB-9 配布物・`check_mac_dist.py`・smoke（第 2 部 12.4〜12.6、13 章。企画 2b の行・7.3。2026-11-30）

この Mac ではビルド（xcframework・smoke の app・26.3 の利用側）、`check_*_dist.py` と `check_c_abi_contract_mac.py` の照合、Python の自己テスト、`codesign` の読むだけの確かめ（と ad-hoc の写しへの署名。鍵を使わない）だけ。テスト・smoke・アプリは一つも流していない。`mac/MacLibrary/` のソースと試験、project の版の行（2.0.0）には触れていない。

### 13.1 リリース版

- **`dist/1.15.0`**（トップの版）。中身の macOS は 2.0.0（`mac-native-toolkit-2.0.0`・`mac-native-toolkit-capi-2.0.0`）。理由: dist の名前はリポジトリのリリースの版で、OS のライブラリの版と別（iOS の 2.0.0 は `dist/1.14.0`、Android の 2.0.0 は `dist/1.13.0`）。最新は 1.14.0 なので次は 1.15.0。企画の「マニュアルの版は 2b で決めたリリース版」もこれ（`manual/1.15.0`）
- 全 OS をそろえる: iOS・Android・Windows は `dist/1.14.0` の同じ物を `ditto` で写した（`diff -rq` で同じ）。1.13.0 → 1.14.0 も変わらない OS は同じ物を写していた（確かめた）
- `unity-mac-native-toolkit-*` は**入れない**。D-2（C ABI と同じリリースでブリッジを消す）と D-22（0e でビルドから外した）、企画 3 章の配布物の表（2 つの xcframework と `include/` だけ）のため。古い 1.3.0 は `dist/1.14.0/mac` に残り、2.0.0 の戻り先（企画 5 章）もそこ。`unity-native-plugin` は `VERSION.txt` で `dist/1.14.0` の 1.3.0 を固定しているので（13.6）、1.15.0 ができても向こうのビルドは変わらない

### 13.2 ビルドのスクリプト（`scripts/mac/build_mac_library_xcframework.sh`）

| 所 | 中身 |
|---|---|
| モジュール | `MacLibrary` と `MacLibraryCApi`。capi は Release だけ、`MacLibrary` を先に組み（頼まれていなければ依存として組んで xcframework にしない）、その archive に `FRAMEWORK_SEARCH_PATHS` を向けて組む（iOS のスクリプトと同じ形）。ほかの名前（`UnityMacPlugin`）は拒む |
| Xcode（D-16） | `DEVELOPER_DIR` に従う（`xcode-select` を変えない）。capi を組むときは `xcodebuild -version` が 26.4 未満なら止める（`@c`）。配布物は 26.6 で組む |
| 署名（D-18） | 全部 `CODE_SIGNING_ALLOWED=NO`。arm64 はリンカーの ad-hoc の署名だけ、x86_64 は署名なし |
| symlink（D-9） | 1.x の「一時の場所に作って `rsync -aL` で写す」をやめ、archive の framework から `create-xcframework` で直に出力する（版付きの構成の link が残る）。archive の段で `Versions/Current`・最上位のバイナリ・`Resources`・`Modules`（capi は `Headers` も）が link でなければ止める |
| `include/` | capi の xcframework の隣に `include/NativeToolkitC/*.h` を写す。木のヘッダーそのものやそれを含む場所を消さない守り（iOS と同じ） |
| 版の書き換えの範囲（12.2 の申し送り） | `-v` は `MacLibrary.xcodeproj` と `MacLibraryCApi.xcodeproj` の両方の `MARKETING_VERSION` を同じ値にする（組むモジュールによらない。MP1-21）。release の build 番号は、組むモジュールの project だけを 1 つ上げる（依存として組んだものは上げない）。`--keep-project-versions` で何も書かない。capi を組むときの `-v` は木の `Common.h` の `NTK_VERSION_*` と同じでなければ止める |
| `*.abi.json` | library evolution が swiftinterface の隣に書く ABI の記述は、ソースのファイルを組んだ Mac の絶対パス（利用者名とホーム）で持つ。利用者は読まないので、出力から消す（13.3 の paths で照らす） |
| 選択肢 | iOS と同じ `--output-dir`・`--build-dir`・`--keep-project-versions` を足した |

dist は次で作った（版の行は変えていない。build 番号も上げていない）:

```bash
DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer ./scripts/mac/build_mac_library_xcframework.sh \
  -m MacLibrary -m MacLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/mac --build-dir <scratchpad> --keep-project-versions
```

ビルドの警告は `appintentsmetadataprocessor` の「Metadata extraction skipped」2 件だけ（コンパイラーの警告は 0）。ビルドのログは dist に置いていない（パスが入るため）。

### 13.3 `scripts/mac/check_mac_dist.py`

企画 7.3 の表と第 2 部 12.6。iOS の `check_ios_dist.py` から、道具を読む部分（`run`・`read_plist`・`architectures`・`build_version`・`dependencies`・`imports`・`folder_contents`・`signature_problems`・定数）を import し、`check_c_abi_contract_ios.check_symbols`（2a で OS によらない形にしたもの）で記号を照らす。`check_ios_dist.py` は変えていない。

| 項目 | 照らすこと |
|---|---|
| files | capi の xcframework の名前が版を決める。2 つの xcframework と `include/NativeToolkitC/` のほかに何も無い（debug の capi、`unity-mac-native-toolkit-*` は落とす） |
| slices | `macos-arm64_x86_64` の 1 つ（Info.plist の `BinaryPath` まで）、バイナリが arm64・x86_64、`LC_BUILD_VERSION` が macOS |
| symbols | 両方のアーキテクチャの `_ntk_*` = 木のヘッダーの関数（104） |
| swift | capi の `Headers/` は `NativeToolkitC/` だけ、`Modules/` は module map だけ、Swift のモジュール・interface・`-Swift.h`・`.abi.json` が無い。`MacLibrary` は 2 つの arch の swiftinterface を持つ |
| modules | capi の module map = 木 |
| dependencies | capi は `@rpath/MacLibrary.framework/Versions/A/MacLibrary`・OS・`/usr/lib/swift/` だけ（`@rpath/libswift*` は落とす）。`MacLibrary` は `@rpath` に依存しない。capi の中に framework を埋め込まない |
| exit | `__cxa_atexit` などを import しない |
| install | `@rpath/<名前>.framework/Versions/A/<名前>` |
| rpath | capi は MP1-4 の 3 つ（と `/usr/lib/swift`）だけ。どちらも `/usr/lib/swift` のほかに絶対の rpath を持たない |
| layout | `Versions/` は `A` と `Current`、`Current` → `A`、最上位はそれぞれ `Versions/Current/<同じ名前>` への link で、先がある。capi の最上位の `Headers` からヘッダーが見える（MP1-3） |
| signable | 各 framework の写しを ad-hoc（`codesign -s -`。鍵も証明書も使わない）で署名し、`codesign --verify --strict` が通る。1.x の形（link が実体）は「bundle format is ambiguous」で落ちる（この Mac で 1.3.0 の写しで確かめた）。配る framework は署名しないので、`codesign --verify` をそのまま当てると「not signed at all」になる。D-9 の「`codesign --verify` が通る」は、この形（利用者が署名し直した後）で照らす |
| version | 2 つの `CFBundleShortVersionString` = 名前の版 = `Common.h`、`LSMinimumSystemVersion` と両 arch の minos が 15.0、bundle id（D-12）、`CFBundleExecutable`、`FMWK` |
| signature | `_CodeSignature` が無い。arch ごとに署名なしかリンカーの ad-hoc（Authority・TeamIdentifier なし） |
| headers | `include/`・capi の `Headers/NativeToolkitC/`・木が同じ |
| paths | どのファイル（バイナリ、interface、`.private.swiftinterface`、`swiftsourceinfo`、ほか全部）にも、組んだ Mac の絶対パス（`/Users/<誰の名前でも>/`、`/private/tmp/`、`/var/folders/`、と JSON のエスケープ `\/Users\/` などの形）が無い。全ファイルをバイト列で読む（`strings` で見える文字列を含む）。照合器に利用者名を書かず、落ちたときもファイルの名前だけを出し、見つけたパスは出さない |

自己テスト `scripts/mac/tests/test_check_mac_dist.py`（39 件）: 本物のビルドの写しを 1 か所ずつ壊し、その項目だけが落ちることを確かめる（12.6 の変異）。壊し方は、ヘッダーの欠け、debug の capi、ブリッジの同居、x86_64 の欠け、Info.plist の余分なスライス、木にだけある関数、capi の `-Swift.h`・swiftmodule、`MacLibrary` の interface の欠け、module map、`@rpath/libswiftCore`、capi の中の `MacLibrary.framework`、終わりの import、install name、rpath の欠けと絶対の rpath、最上位の link を実体に（`rsync -aL` の形）、バイナリを実体に、`Versions/Current` を実体に、link の先の違い、capi の最上位の `Headers` の欠け、版の違い、`Common.h` の版、最小 macOS、古い bundle id、`codesign -s -` で封をした framework と、リンカーでない ad-hoc の署名、ヘッダーの差 3 つ、paths の 5 つ（interface の中の `/Users/…`、`.abi.json` の `\/Users\/…`、どんな名前でも落ちる（3 つの名前 × 2 つの形）、`swiftsourceinfo` の中、バイナリの中の `/Users/…`（`install_name_tool -add_rpath`。rpath も落ちる））。ほかに、パスの読み方の単体の 2 件（bundle id や OS のパスは落とさない）。fixture は `NTK_MAC_DIST` か、capi のある最も新しい `dist/<版>/mac`

`scripts/mac/tests/test_build_mac_library_xcframework.py`（14 件）: 何も組まずに、ヘッダーを消しうる出力先 7 つ、`UnityMacPlugin`、debug の capi、`Common.h` と違う `-v`、26.3 の Xcode での capi を拒むこと（project が変わらないことも）。偽の `xcodebuild` で archive の手前まで走らせ、`-v` が 2 つの project の `MARKETING_VERSION` を一緒に変えること、release が組む project の build 番号だけを上げること、`--keep-project-versions` が何も書かないこと

### 13.4 smoke（`mac/MacLibraryCApiSmoke`）と `scripts/mac/run_mac_capi_smoke.sh`

- **app**: C（`Smoke.c`）と Objective-C（`main.m`。AppKit のホスト）だけ。Swift を持たない。`main` で `ntk_notification_install`、窓を出して前面になってから、版・install の結果・受け手の登録（install が効いた印）・名前付きの貼り付け板（作る → 4 バイトの UTF-8 を含む文を書く → 読んで同じか → 消す）・アラート（出して 1.5 秒後に `ntk_dialog_cancel`、`CANCELED` まで）を順に通し、要求ごとの完了と `release` が main で 1 回ずつかを数える。`--load-only` は AppKit を使わずに版だけを出す（読み込みの確かめ）。`--panel-share` は sandbox の確かめ（決定の文書 8.6）: 開くパネル → 人か UI テストがファイルを選ぶ → 完了の 2 秒後にそのパスを読み直す → `ntk_share_content_async` で共有 → 人がピッカーを閉じる。一般の貼り付け板には触れない。選んだパスは出力しない
- **変種**（12.4 の Hardened Runtime と sandbox の組み合わせ、Library Validation の正と負）: `plain`、`hardened`（ad-hoc＋Hardened Runtime。**読み込みを拒まれるのが期待**）、`hardened-dlv`（`disable-library-validation`）、`sandbox`、`sandbox-hardened-dlv`。どれも ad-hoc（`-`）で組み、team を書かない
- **`build`**（ホスト）: smoke と 2 つの xcframework を新しい作業の場所に写して、5 つの変種を組み、各 app で: arm64＋x86_64、埋め込みが 2 つの framework だけ、埋め込んだ framework が link を保つ、framework が ad-hoc で Team なし、app 自身が Swift のライブラリに依存せず capi に依存、`MacLibrary` の Swift の記号を import しない、`codesign --verify --deep --strict`、実効の entitlement と runtime の印が変種のとおり（`disable-library-validation` は `-dlv` だけ）。記録（entitlement と署名の要約）を `records/` に残す
- **`interface`**（ホスト、組むだけ。12.5 の最後の行）: Xcode 26.3 で、dist の `MacLibrary.framework` の swiftinterface を arm64・x86_64 で型検査し、`InterfaceConsumer/consumer.swift`（1b の C7 の試作を写したもの）を組んでリンクする
- **`run`・`panel-share`**（VM だけ。`kern.hv_vmm_present` が 1 でなければ何もせず止まる）: 13.7

| 確かめ（この Mac。`dist/1.15.0/mac` に対して） | 結果 |
|---|---|
| `build`、Xcode 26.6 | 5 変種とも組めた。55 項目すべて PASS。警告 0 |
| `build`、Xcode 26.3 | 同じく 55 項目すべて PASS。警告 0 |
| `interface`、Xcode 26.3 | arm64・x86_64 とも interface の検査と利用側のビルドが PASS |

`hardened` の app の実効の値は runtime=1・`disable-library-validation` なし、`-dlv` は両方あり、sandbox は `app-sandbox` あり（ad-hoc なので Xcode が `get-task-allow` を足す）。同じ Team の正の例は組んでいない（13.8）。

### 13.5 照合と自己テスト（この Mac）

| 確かめ | 結果 |
|---|---|
| `check_mac_dist.py 1.15.0` | 19 項目すべて OK |
| `check_c_abi_contract_mac.py --require-compile --require-complete --library <dist の capi> --architectures arm64,x86_64` | FAIL 0（104 の記号、2 つの arch） |
| `check_ios_dist.py 1.15.0`・`check_windows_dist.py 1.15.0` | FAIL 0（iOS の paths の項目は 13.9 で足した） |
| `check_android_dist.py 1.15.0` | `manual: manual/1.15.0/index*.md` の 1 件だけ FAIL（マニュアルは段階 4 で作る。ほかは OK） |
| 自己テスト（`python3 -I -B -m unittest`） | `test_check_mac_dist` 39、`test_build_xcode26_library_xcframework` 14、`test_check_c_abi_contract_mac` 79、`test_check_ios_dist` 44、`test_check_android_dist` 27、`test_check_windows_dist` 15、`test_build_ios_library_xcframework` 9、`test_check_manual_c_examples_mac` 14。すべて OK（最も新しい dist が 1.15.0 になったので、iOS・Android・Windows の dist の自己テストも流した） |

### 13.6 `unity-native-plugin` の 4 つ（企画 2b の行。読むだけで確かめた）

この Mac の `unity-native-plugin` を読んだ（書き込み・コミット・push・依頼はしていない）。ブランチは `feature/UNT-15`。

| # | 頼んだこと | 状態 |
|---|---|---|
| 1 | macOS の xcframework を `VERSION.txt` で固定 | 済み（`cbdf82c`）。`Plugins/macOS/VERSION.txt` は `dist_version: 1.14.0`・`xcframeworks: unity-mac-native-toolkit-1.3.0.xcframework`。名前が無ければビルドを止める |
| 2 | 3 か所の探索を完全一致に | 済み（`cbdf82c`）。`PreBuildProcessor`・`PostBuildProcessor`・`MacFrameworkPatcher` とも `XcframeworkPin`（`VERSION.txt` の名前だけ）を使う |
| 3 | development で `-debug` が無ければ release を | 済み（`cbdf82c`）。Post と Patcher は共通の `MacXcodeProjectFrameworks`（`ResolvePresentIn`: Pre が置いた形） |
| 4 | 3 か所のコピーで symlink を保つ | 済み（`3a337d8`）。コピーは `ditto`（`MacBundleCopy`）、`PackageCache` で落ちた link は書き出しの写しで作り直す（`MacFrameworkLinks`）。向こうの記録（`artifact/topics/macos-c-abi-handoff/README.md`）に、試しの版付きの xcframework で dist → パッケージ → git の URL → 書き出し → `xcodebuild` を通し `codesign --verify --deep --strict` が通ったとある |

注意: 4 つとも `feature/UNT-15` のコミットで、この Mac の手元では向こうの既定のブランチに入っていない（リモートのブランチにも見当たらない）。向こうの記録の「残したこと」に、本物の 2.0.0（`mac-native-toolkit-2.0.0` と `-capi-2.0.0`）での通しは dist が置かれてから、とある。名前は `dist/1.15.0/mac` で確定したが、2c は利用者の指示で行わないので、知らせは送っていない。

### 13.7 VM で流すもの

この Mac では流さない（D-21 の見直し、D-23）。15 の VM（`ntk-macos-15-new`）と 26 の VM（`ntk-macos-26`）の両方で。

1. ホストで組む（済ませてよい。組むだけ）:
   ```bash
   DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer scripts/mac/run_mac_capi_smoke.sh build --dist dist/1.15.0/mac --work <新しい場所>/smoke-26.6
   DEVELOPER_DIR=/Applications/Xcode26.3.app/Contents/Developer scripts/mac/run_mac_capi_smoke.sh build --dist dist/1.15.0/mac --work <新しい場所>/smoke-26.3
   ```
2. 作業の場所とスクリプトを VM に渡す: `test_mac.sh` と同じ鍵と `ssh` で、`tar` を流す（`COPYFILE_DISABLE=1 tar -cf - -C <新しい場所> smoke-26.6 smoke-26.3 | ssh … "tar -xf - -C ~/ntk/smoke"`、`scripts/mac/run_mac_capi_smoke.sh` も同じく）。`scp -r` は framework の link を実体にするので使わない。VM は `--no-clipboard` で、`--dir` を付けずに起動したもの（資格の条件）
3. VM の中で、それぞれの作業の場所に `run`（arm64 と Rosetta の x86_64。既定の `--arch both`）。`NTK_HOST=vm` を渡す（スクリプトの関門 `vm_gate` は、VM の事実のあとに `NTK_HOST=vm` か `test_mac.sh` の印 `/private/tmp/ntk-vm-gate` を求める。smoke だけを流す VM には印が無いので、無いと関門で止まる（exit 96）。VM の係の知らせ、2026-12-01）:
   ```bash
   NTK_HOST=vm bash run_mac_capi_smoke.sh run --work ~/ntk/smoke/smoke-26.6
   NTK_HOST=vm bash run_mac_capi_smoke.sh run --work ~/ntk/smoke/smoke-26.3
   ```
   期待: `plain`・`hardened-dlv`・`sandbox`・`sandbox-hardened-dlv` は arch ごとに「loads」と「steps」が PASS（`SMOKE RESULT PASS failures=0`、`SMOKE INFO arch=` が頼んだ arch）。`hardened` は arch ごとに「refused by Library Validation」が PASS（dyld が Team ID の違いで拒む）。要約は `<work>/summary-run.txt`。アラートが出て自分で閉じる（約 1.5 秒）。通知は出さない（delegate を入れて受け手を登録するだけ）
4. sandbox のパネルと Share（人か UI テストが要る）: VM の中で `NTK_HOST=vm bash run_mac_capi_smoke.sh panel-share --work ~/ntk/smoke/smoke-26.6`（`--variant sandbox` が既定。関門は `run` と同じ）。開くパネルで VM の中の合成のファイルを 1 つ選び、共有のピッカーはサービスを選ばずに閉じる。期待: 「panel path read later」と「share」が PASS。computer use で VM の窓を見るときは、この Mac の画面が写るので利用者の許可を得る（device-testing.md）
5. 結果は、このファイルの VM の節（「TB-9 の VM」）に、OS・Xcode・変種・arch ごとの PASS/FAIL だけを書く（パスやログの写しは書かない）

確かめていないこと: `open --stdout` が sandbox の app の出力を受けられるか（受けられなければ「steps」が出力なしで FAIL になる。そのときは app の出力の場所を container の中にする直しが要る）。`open --arch x86_64` が Rosetta で起動するか（`SMOKE INFO arch=` で照らすので、効かなければ FAIL で分かる）。

### 13.8 残ったこと（親の決め、2026-11-30）

1. **同じ Team の正の例（Library Validation が効いたまま読み込める）**: app と 2 つの framework を同じ Team の証明書で署名する必要があり、鍵束と証明書を使うので組んでいない。**DoD の「確かめない範囲」の候補**とし、利用者に尋ねる（確かめるなら、利用者の許可を得てホストで 1 回だけ Apple Development の証明書で `hardened` を署名し直し、VM で `run` する。Team ID は記録に書かず「同じ Team: はい」だけを書く）。smoke の負の例（ad-hoc＋Hardened Runtime が拒まれる）と `disable-library-validation` の例は 13.7 で流す
2. **README の macOS のビルドの例**（`README.md`・`README.ja.md`・`README.ko.md` の `-m UnityMacPlugin -v 1.1.0`。0e から動かない）は、**段階 3 への申し送り**。ブリッジの記述と一緒に直す
3. **sandbox のパネルと Share の通し**（13.7 の 4）は**リリースの前**に回す。人か UI テストが要る（VM で computer use なら利用者の許可）
4. **`*.abi.json` と組んだ Mac のパス**: 13.9

### 13.9 配布物の中の組んだ Mac のパス（親の決め、2026-11-30）

- **照らしを共通にした**: `scripts/common/c_abi_contract_common.py` に `BUILDER_PATHS` と `builder_paths_in(folder)` を置いた。`/Users/<誰の名前でも>/`、`/private/tmp/`、`/var/folders/`、Windows の `X:\Users\<誰の名前でも>\`、それぞれの JSON のエスケープの形（`\/Users\/`、`X:\\Users\\`）を、全ファイルのバイト列で探す（バイナリは `strings` で見える文字列を含む）。AAR・JAR・nupkg などの zip は、中の項目を展開して入れ子まで読む。照合器に利用者名は書かず、落ちたときはファイル（と `<ファイル>!<項目>`）の名前だけを出し、見つけたパスは出さない。`check_mac_dist.py` の paths はこれを使う形に変えた
- **iOS**: `dist/1.15.0/ios` の写しから `IosLibrary` の `*.abi.json` を 3 つ消した（`dist/1.14.0` 以前には触れていない）。`check_ios_dist.py` に paths の項目を足した（`dist/1.15.0` は OK、`dist/1.14.0` は `*.abi.json` で FAIL になる）。自己テスト `test_check_ios_dist.py` に変異を 4 つ足した（`.abi.json` の `\/Users\/…`、どんな名前でも（3 つ × 2 つの形）、`.private.swiftinterface` の中、バイナリの中（`install_name_tool -add_rpath`））。次の iOS のビルドで戻らないよう、`build_ios_library_xcframework.sh` も `*.abi.json` を出力から消す
- **Android・Windows**: 同じ照らしで確かめると、**写した 2.0.0 の物にホームのパスがある**（どちらも `dist/1.12.0`〜`1.14.0` から同じ物）
  - Android: capi の AAR（と `m2/` の同じ AAR）の `prefab/modules/ntk/libs/android.{arm64-v8a,x86_64}/libntk.so`。デバッグ情報を持つ（strip していない）prefab の共有ライブラリが、ソースのパスを 1 つあたり 80 か所持つ。`jni/` の `libntk.so` には無い
  - Windows: `windows-native-toolkit-2.0.0.lib`、`windows-native-toolkit-capi-2.0.0.dll`、2 つの nupkg の中の `.lib`・`.dll`（Windows の `C:\Users\<名前>\` の形）
  - どちらも、その OS のツールで組み直さないと消せない（Android は prefab の `.so` を strip するか `-ffile-prefix-map`、Windows は `/PDBALTPATH`・`/pathmap` など）。**照合器（`check_android_dist.py`・`check_windows_dist.py`）には今は足していない**: 足すと、組み直すまでリリースの照合が落ち続け、TB-9 では直せないため。組み直しと照らしの追加を一緒にするのを推奨し、利用者に尋ねる事項として残す（`dist/1.14.0` 以前の扱いと一緒に）
- **確かめ**: `dist/1.15.0/` で、mac 0 件・iOS 0 件、Android 4 件（上の prefab の `.so`）、Windows 5 件（上の `.lib`・`.dll`）。`check_mac_dist.py`・`check_ios_dist.py`・`check_windows_dist.py` の 1.15.0 は FAIL 0。自己テストは `test_check_ios_dist` 48、`test_check_mac_dist` 39、`test_check_windows_dist` 15、`test_check_c_abi_contract_ios` 287、`test_check_c_abi_contract_mac` 79、`test_check_android_dist` 27、`test_build_ios_library_xcframework` 9 がすべて OK

### 13.10 Codex のレビュー v1 の指摘と直し（TB-9。A 3（致命的 3）・B 5・C 1。親も A の 3 件を致命的と判定。2026-11-30）

この Mac ではビルドはしていない（dist は組み直さず、直した照合器で照らし直した）。`mac/` の中（smoke の app を含む）には触れていない。

| 指摘 | 中身 | 直したこと |
|---|---|---|
| A-1 | `--build-dir mac` などで、ビルドの前にソースを消しうる | `build_mac_library_xcframework.sh` が消して作り直す先（ビルドの場所、xcframework、`include/NativeToolkitC`）を、何かを書く・消す前に物理パスで照らす。リポジトリ・それを含む場所・ホームとそれを含む場所は断る。リポジトリの中は `dist/` と `mac/Build/` の厳密に内側だけ。既にあるビルドの場所は、スクリプトの印（`.ntk-xcframework-build-root`）があるか、スクリプトが書く物（`DerivedData`・scheme の archive）だけを持つときだけ消す（作った後に印を書く）。既にある出力は xcframework（`Info.plist` を持つ、link でない）のときだけ。出力の名前は `.xcframework` で終わること。自己テストに 10 件（`--build-dir mac`、`.`、リポジトリ、それを含む場所、`mac` への link、`..` を通る道、`scripts`、`--output-dir mac`、`.xcframework` でない出力、ソースの中の出力、xcframework でない既存の出力、書いていない物を持つビルドの場所）と、前の回の場所を作り直して印が付く 1 件 |
| A-2 | ばらのヘッダーを絶対の symlink にしても通りうる | `c_abi_contract_common.link_problems`: dist を lstat で列挙し、絶対の link、dist の外を指す link、壊れた link を、どこにあっても落とす（宛先は出さない）。macOS は版付きの framework の決まった相対の link（`Versions/Current` → `A`、最上位 → `Versions/Current/<同じ名前>`）だけを許し（`links` の項目）、iOS は link を 1 つも許さない。ばらのヘッダー（`include/`・`NativeToolkitC/`・各 `.h`）は実体であること。link の宛先の文字列も paths で照らす。反例: macOS 4（絶対の link の `include/NativeToolkitC`、相対の link のヘッダー、外を指す link、壊れた link）、iOS 3 |
| A-3 | 表し方を変えたパス（`\u002f`、UTF-16、binary plist）を取り逃がす | `builder_paths_in` が読むもの: 生のバイト列（バイナリは `strings` の見え方）、UTF-16 LE・BE（BOM の有無、バイナリの中の UTF-16 の文字列）、`\/`・`\uXXXX`・二重の `\\` を戻した文字列（完全・混在のエスケープ）、JSON（UTF-8、BOM、UTF-16 BOM）と plist（XML・binary）の復号した文字列（キーと値）。zip の中も同じ判定。保証の範囲（gzip などほかの圧縮・暗号・ほかの文字の符号は外）を `c_abi_contract_common.py` と 2 つの照合器の説明に書いた。自己テスト（ビルド不要）: 完全・混在のエスケープ、UTF-16（LE・BE・BOM あり・なし）、UTF-16 の JSON、バイナリの中の UTF-16、binary plist（ASCII・非 ASCII 2 つ）、Windows の形、link の文字列、パスでない物、報告の伏せ。dist の写しでも UTF-16・binary plist・zip の資源 |
| B-1 | smoke の VM の確かめが hypervisor だけ | ランナーの関門を `VMGate` と同じ形以上にした: `kern.hv_vmm_present` が 1、`hw.model` が VirtualMac、かつ `NTK_HOST=vm` か `test_mac.sh` の印（`/private/tmp/ntk-vm-gate`。この利用者の普通のファイル、link でない、128 バイトまで、1 行 `ntk-vm-gate <回の id>`）。`vm-check` で関門だけを評価できる。自己テスト（この Mac で関門だけ）: 断ること、`NTK_HOST=vm` でも事実が 0 なら断ること、`run`・`panel-share` が関門で止まり何も作らないこと。**app 自身の関門（`main` の副作用の前）は入れていない**: `mac/` を変えることになり、VM の係が基準を取り直している間は変えない（親の指示）。VM の資格（個人のアカウントが無い等）はランナーでは確かめられず、`test_mac.sh` と同じく VM の係の確かめ |
| B-2 | zip の深さの上限で未検査のまま通る、自己テストが zip を通らない | 上限（4 段）を超えた zip と、展開の合計が 2 GiB を超える zip、読めない zip は FAIL。自己テスト: 圧縮した zip の中、入れ子、上限を超える入れ子、壊れた zip |
| B-3 | entitlement の値が false でも有効と見なす | `codesign -d --entitlements - --xml` の結果を plist として読み、値が boolean の true のときだけ有効とする（false・文字列・欠け・plist でないを区別する）。`codesign` の失敗と読めない plist は FAIL。`entitlement --plist --key` で読み方だけを出せる。自己テスト 3 件 |
| B-4 | 同じ Team の正の例をランナーで確かめられない | 13.8 の 1 のまま（利用者に尋ねる事項） |
| B-5 | paths 以外の失敗の文が見つけたパスを出す | 2 つの照合器は出力の前に全行を `redacted` に通す（照らした dist と木は `<dist>`・`<root>`、ほかの組んだ Mac のパスは置き換え）。rpath の変異で名前が出ないことを確かめる |
| C-1 | implicit module のコメントが版の書き換えと合わない | 「build 番号を上げず、xcframework を出さない。`MARKETING_VERSION` は上で両方に書く」に直した |

確かめ: `check_mac_dist.py 1.15.0` は 20 項目すべて OK、`check_ios_dist.py 1.15.0` も 20 項目 OK、`check_windows_dist.py 1.15.0` は FAIL 0。新しい照らしで `dist/1.15.0` は mac 0 件・iOS 0 件（パスも、許さない link も）、Android 4 件・Windows 5 件（13.9 のとおり、組み直し待ち）。自己テスト: `test_build_xcode26_library_xcframework` 26、`test_check_mac_dist` 60、`test_check_ios_dist` 52、`test_run_mac_capi_smoke` 8 と、共通の部品を使うほかの照合器の自己テストが OK。

残したこと（申し送り）:
- smoke の app の関門（B-1 の後半）。`mac/` を変えてよくなった後に、`main` の通知の install と AppKit の前に、ランナーと同じ関門（`VMGate` の写し）を入れるのを推奨する
- `build_ios_library_xcframework.sh` の `-o` も、出力を `rm -rf` で作り直す（A-1 と同じ種類。レビューの対象外）。同じ守りを入れるのを推奨する

### 13.11 13.10 の残り 2 つ（親の指示。2026-11-30）

- **smoke の app の関門**: `mac/MacLibraryCApiSmoke/MacLibraryCApiSmoke/VMGate.h`・`VMGate.c` を足し、`main` の最初（版の表示、`ntk_notification_install`、AppKit、引数の読みより前）で呼ぶ。VM でなければ 1 行を出して状態 3 で終わる（何もしない）。**`VMGate.swift` を byte で同じに入れることはしていない**: smoke は Swift のコードを持たない（第 2 部 12.4、企画 7 章。`build` の「needs no Swift library」もそれを照らす）ので、同じ規則の C の写しにした（事実の `kern.hv_vmm_present` が先で、1 でなければ印を開かない、`NTK_HOST=vm` か印、印は `O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` の 1 つの記述子で `fstat`（普通のファイル・この利用者・128 バイトまで）、最大 129 バイト読む、1 行 `ntk-vm-gate <yyyymmddThhmmssZ-xxxxxx>`、最後の LF は 1 つまで・CR は断る）。ランナーの自己テスト（`test_run_mac_capi_smoke.py` の `SmokeGateTest`）で、5 つの Swift の写しが byte で同じことと、C の写しの定数・読み方・確かめの順・`main` で最初に呼ぶことを Swift の写しと比べる（コンパイルも実行もしない）。ランナーは自分の関門を通った後、app に `NTK_HOST=vm` を渡す（`--load-only` は環境、`open` は `--env`）。VM の `run` の始めに、印が無ければ、`NTK_HOST` なしで app が状態 3 で断ることも確かめる（印があれば SKIP と書く）
- **`build_ios_library_xcframework.sh`**: A-1 と同じ守り。消して作り直す先（2 つの archive、xcframework、`include/NativeToolkitC`）を、書く・消す前に物理パスで照らす（リポジトリ・それを含む場所・ホームは断る、リポジトリの中は `dist/` と `ios/Build/` の厳密に内側だけ）。既にある archive と出力は、それであるとき（`Info.plist` を持つ、link でない）だけ消し、名前は `.xcarchive`・`.xcframework` で終わること。capi の依存の `IosLibrary` の archive も照らす。自己テストに 8 件
- 確かめ: smoke の `build` を 26.6 と 26.3 で組み直し、どちらも 55 項目すべて PASS、警告 0（app が `sysctlbyname` を import する）。自己テスト `test_run_mac_capi_smoke` 15、`test_build_ios_library_xcframework` 17 が OK
- VM で確かめること（13.7 に加えて）: `run` の始めの「the app's gate refuses without NTK_HOST」が PASS（印が無いとき）、`open --env` が効くこと（効かなければ「steps」が状態 3 で FAIL になる）

### 13.12 Codex の確かめ v2 の指摘と直し（TB-9。A 1・B 2。親の判定で A-3 は致命的でなく、直して v3 は回さずに閉じる。2026-11-30）

| 指摘 | 中身 | 直したこと |
|---|---|---|
| A-3 | BOM 付き UTF-16 の XML plist の文字参照（`&#47;`）でパスを隠せる | UTF-8・UTF-16（LE・BE、BOM の有無）の XML plist も plist のパーサーに渡す（キーと値の文字参照が戻る）。plist として読めない XML のテキストも、Latin-1 と（0 のバイトがあれば）UTF-16 LE・BE で読み、文字参照（`&#NN;`・`&#xNN;`・名前の参照）と JSON のエスケープを戻した文字列を照らす。保証の範囲の説明に足した。自己テストに Codex の例（BOM あり LE・BE、なし）、参照の 4 つの形、plist でない XML（UTF-8・UTF-16）、dist の写しの資源（macOS・iOS） |
| B-5 | 早期のエラーと処理されない例外がパスを出す。伏せは名前だけで残りを出す | 2 つの照合器は、照らしを 1 つずつ `run_checks` で走らせ、例外は役割と例外の種類だけで FAIL にする（文と traceback を出さない）。`main` も全体を受けて種類だけを出す。link の照らしを、ほかの読む照らしより前にした。早期のエラーは木を `<root>` と出す。`redacted` は組んだ Mac のパスを丸ごと（名前と残り）1 つの置き換えにする。自己テスト: ばらのヘッダーを壊れた link にして links と headers だけが落ち traceback もパスも出ないこと、早期のエラー、伏せが名前と残りを出さないこと |
| B-1 | smoke の関門が VM の資格の確かめとつながっていない | 運用で閉じる（親の判定）: **smoke の `run`・`panel-share` は、`test_mac.sh` の資格（VM の識別・OS・Xcode、共有なし、個人のアカウントなし）を通った VM でだけ流す**。`scripts/README.md` の smoke の行とランナーの説明に書いた。関門は「VM であることとランナーの言」を見るだけで、どの VM かは見ない |

確かめ: `check_mac_dist.py 1.15.0`・`check_ios_dist.py 1.15.0` とも 20 項目すべて OK。新しい照らしで `dist/1.15.0` は mac 0 件・iOS 0 件（Android 4 件・Windows 5 件は 13.9 のとおり）。

### 13.13 26 の VM の smoke の `run` の `hardened-dlv` の NOT_FOREGROUND（2026-11-30）

- **起きたこと**（VM の係の報告）: 26 の VM で、`hardened-dlv` の arm64 の「steps」が 2 回続けて `SMOKE FAIL dialog: completion 8`（NOT_FOREGROUND）。直前の `hardened` の拒否（dyld の abort、状態 134）の後に VM の中で Problem Reporter が開いており、次に開いた smoke が前面を取れず、アラートが NOT_FOREGROUND になった。ほかは PASS（26.6 の 1 回目と流し直し、26.3、Rosetta の x86_64、`hardened` の拒否、関門）
- **直し**（ランナーだけ。`mac/` は変えていない）: 段の順番を `step_plan` に決め、`plan` で出せるようにした。関門 → 走る変種ごとに load と steps → **`hardened` の拒否はすべての GUI の段の後**。GUI の段（`run` の steps と `panel-share`）の前に、system の報告の app（Problem Reporter、CrashReporter、Diagnostics Reporter）が動いている間は 10 秒まで待ち（`pgrep` で見るだけ。前面の app の名前は `lsappinfo` で読むだけ）、報告の窓が前か後にあった段の失敗は `FAIL` でなく `ENV`（環境）として記録する。`ENV` だけなら終わりの状態は 4（流し直す）、`FAIL` があれば 1。何も閉じない・押さない
- 自己テスト（`test_run_mac_capi_smoke.py` の `PlanTest`）: 拒否がすべての GUI の段の後で最後にまとまること（arch の 3 通り）、各変種の load が steps の前で `hardened` は拒否だけであること、知らない arch、GUI の段が待ってから開き `ENV` を持つこと、ランナーが何も閉じない（`killall`・`pkill`・`osascript` などを持たない）こと
- VM で確かめること: 26 の `run`（26.6 で組んだ物）で `hardened-dlv` arm64 の steps が PASS。Problem Reporter は `hardened` の拒否の後に開くので、続けて流す回の前には VM の係が片付ける（VM の中でも、閉じるのは smoke が起こした物だけ）

### 13.14 `dist/1.15.0/mac` の組み直し（2026-12-01。親の指示）

- 理由: 13.2 の dist（11-30 21:26）は、その後の `b0a5ad76`（22:45、`ClipboardReceiver.swift` の受け手の深さの管理と `.starting` の状態）を含まない。`MacLibrary` は変わっていない
- `7f783ed9` の木（`mac/MacLibrary` と `mac/MacLibraryCApi` は HEAD と差なし）で、13.2 と同じ命令（Xcode 26.6、`-v 2.0.0`、`--output-dir dist/1.15.0/mac`、ビルドの場所は scratchpad、`--keep-project-versions`）で組み直した。コンパイラーの警告 0
- HEAD のソースから組んだ印: capi のバイナリの両方の arch の `strings` に、`b0a5ad76` で足した状態の名前 `starting` がある（`b0a5ad76^` の `ClipboardReceiver.swift` には `case starting` が無い）
- 照合: `check_mac_dist.py 1.15.0` 20 項目すべて OK、`check_c_abi_contract_mac.py --require-compile --require-complete --library <dist の capi> --architectures arm64,x86_64` FAIL 0（104 の記号、2 つの arch）、組んだ Mac のパス 0 件・許さない link 0 件。smoke の `build`（26.6・26.3）55 項目すべて PASS・警告 0、`interface`（26.3）4 項目 PASS
- **決め: dist の mac のバイナリのファイルのモードは、ビルドの出力のまま（実行できる Mach-O は 100755）**。理由: `unity-native-plugin` の側も 100755 で持ち、向こうの記録の「ファイルのモードだけが違い木のハッシュが一致しない」を起こさないため（親の決め）

### 13.15 同じ Team の正の例（Library Validation が効いたまま読み込める。2026-12-01）

- 利用者が、この Mac の Apple Development の証明書を 1 回だけ使うことを許した（親から）。署名し直すのは scratchpad の写しだけで、`dist/` には触れない
- **ランナーに足したもの**: `team-sign --work <場所>`（ホストで 1 回、許可を得て）。`hardened` の app を変種 `hardened-team` に写し、中の 2 つの framework、次に app（Hardened Runtime、`disable-library-validation` なし）を、`NTK_SMOKE_SIGN_IDENTITY`（`security find-identity` の SHA-1 の 40 桁。名前は使わない）の証明書で署名し直す。鍵束の確認は利用者が答える（スクリプトは 10 分まで待ち、自分では答えない）。`codesign --verify --deep --strict` と、app と 2 つの framework が同じ Team を持つことを確かめ、記録には「同じ Team：はい／いいえ」と、署名の種類・Team の有無だけを書く（Team ID・証明書の名前・指紋は書かない）。`run` は `hardened-team` があれば、走る変種として load と steps を流す（拒否の段より前）。自己テスト 3 件（順番、識別の形と build の無い場所を断る、Team と証明書を書かない）
- **止まったこと**: この Mac の鍵束に、**有効な code signing の identity が無い**。`security find-identity -p codesigning` の 4 つはどれも Apple Development で、1 つは失効（revoked）、3 つは期限切れ（expired）。有効なものだけの一覧は 0 件。そのため署名し直しはしていない（鍵は使っていない）。作業の場所（`hardened` を含む 5 つの変種、26.6、`dist/1.15.0` に対して組んだ物。55 項目すべて PASS）は scratchpad にある
- 続けるには（利用者に尋ねる事項）: Xcode の Settings → Accounts で、利用者の Apple アカウントの Apple Development の証明書を作り直す（利用者の操作）。作り直した後は、次の手順で続けられる
  1. ホスト: `NTK_SMOKE_SIGN_IDENTITY=<有効な Apple Development の SHA-1> scripts/mac/run_mac_capi_smoke.sh team-sign --work <作業の場所>`（鍵束の確認が出たら利用者が「許可」を押す）。`summary-team-sign.txt` が「signed」「verify」「same Team: yes」「Hardened Runtime on, no disable-library-validation」の 4 つとも PASS
  2. 作業の場所を、`test_mac.sh` の資格を通った VM に `tar` を `ssh` に流す形で渡す（13.7 の 2）
  3. VM: `bash run_mac_capi_smoke.sh run --work <作業の場所>`。期待: `hardened-team` の arm64・x86_64 の「loads」と「steps」が PASS（同じ Team なので Library Validation が通す）、`hardened` の拒否も PASS。`plan --work <作業の場所>` で順番を先に見られる
- 確かめない場合は、DoD の「確かめない範囲」に「同じ Team の正の例（有効な証明書が無い）」と書く（13.8 の 1）

#### VM での確かめ（2026-12-01）

- **組んだ物**: 親がこの Mac で `team-sign` を済ませた作業の場所を使った（26.6 で組んだ物。`summary-team-sign.txt` は「signed」「verify」「same Team: yes」「Hardened Runtime on, no disable-library-validation」の 4 つとも PASS）。
- **流し方**:
  - 作業の場所を、VM に `tar` を `ssh` に流す形で渡した。
  - HEAD（`3f0f2fe0`）の `run_mac_capi_smoke.sh` で、`NTK_HOST=vm bash run_mac_capi_smoke.sh run --work <場所>`（`--arch both`）を流した。
  - 順番は `plan` のとおり: 関門 → 4 つの変種 → `hardened-team` → 最後に `hardened` の拒否。

| VM | 結果 |
|---|---|
| 26（26.6.2） | 23 項目すべて PASS（exit 0） |
| 15（15.8.3） | 23 項目すべて PASS（exit 0） |

- **`hardened-team`**: arm64 と Rosetta の x86_64 の両方で、「loads」と「steps」（16 steps）が PASS。Hardened Runtime と Library Validation が効いたまま、same Team: yes の framework を読み込めた。
- **最後の `hardened`（ad-hoc）**: arm64・x86_64 とも、Library Validation で拒まれた（status 134、期待どおり）。
- **ほかの項目**: 始めの「the app's gate refuses without NTK_HOST」と、`plain`・`hardened-dlv`・`sandbox`・`sandbox-hardened-dlv` の arch ごとの「loads」「steps」も PASS。
- `ENV` は出なかった。
- 記録と報告には、Team ID・証明書の名前・指紋は書いていない。VM から読んだのは PASS/FAIL の行だけ。
- **片づけ**:
  - smoke が起こした Problem Reporter を閉じ、smoke の crash の記録と、VM に渡した作業の場所を消した。
  - 26 は、片づけのスクリプトが無くなっていたため、一度止めた後にもう一度起動して片づけた。Problem Reporter は再起動で閉じていた。
  - `sync` の後に VM を 2 台とも止めた。
- **気づいたこと**: 15 の VM のディスクの空きは 5.2 GB（41 GB 中）。26 は 12 GB。

### 13.16 `dist/1.15.0/mac` の組み直し 2（2026-12-01。C ABI の宣言を iOS に揃えた後）

- 理由: `81e5a057`・`5025579f`・`5b6b43ff`・`52faf1e7` で、C ABI の宣言（ヘッダーの値・型・名前）を iOS に揃えた。`dist/1.15.0/mac`（`cc4221ac`）はその前の物
- `88d5b87e` の木で、13.14 と同じ命令（Xcode 26.6、`-v 2.0.0`、`--output-dir dist/1.15.0/mac`、ビルドの場所は scratchpad、`--keep-project-versions`）で組み直した。コンパイラーの警告 0。変わったのは、capi のバイナリ、4 つのヘッダー（`include/` と framework の中）と、`MacLibrary` のバイナリ（`MacLibrary` のソースは `cc4221ac` から変わっていない。Xcode のビルドは byte で同じにはならない）。ファイルのモードは変わっていない（13.14 の決めのとおり 100755）
- HEAD のソースから組んだ印: capi の両方の arch の `nm -gU` に `_ntk_clipboard_cancel_detection` があり、`_ntk_clipboard_cancel_load` が無い（`_ntk_*` は 104）
- 照合: `check_mac_dist.py 1.15.0` 20 項目すべて OK。`check_c_abi_contract_mac.py --require-compile --require-complete --library <dist の capi> --architectures arm64,x86_64` は FAIL 0・SKIP 0（35 項目。新しい `cross` は 590 の比べで OK、`symbols` は 104 の記号・2 つの arch）。組んだ Mac のパス 0 件・許さない link 0 件
- smoke の `build`（`dist/1.15.0/mac` に対して）: 26.6・26.3 とも 55 項目すべて PASS・警告 0。VM に渡す物は scratchpad の `smoke-dist4-26.6` と `smoke-dist4-26.3`（13.7 の手順で `run`）。同じ Team の正の例（`hardened-team`）は今回は組み直していない（13.15）

## 14. TB-3〜TB-5 のレビューの直し（Codex のレビュー v1。A 1（致命的 1）・B 2・C 1。2026-11-30）

対象は HEAD `2030efc3` の Clipboard・Dialog・通知の入力。B-1（受け口のログの監査）は別の係が `scripts/mac/check_c_abi_contract_mac.py` に足すので、ここでは触れていない。この Mac ではビルド・build-for-testing・照合・Python の自己テストだけ（Swift のテストは流していない）。`MacLibrary` のソースには触れていない。

### 14.1 A-1（第 1 部 5.7: release がコールバックと重ならない）

- **穴**: Clipboard の受け手（`ClipboardListener`）は `done_fn` とイベントの C のコールバックを深さの管理なしに直に呼び、解除の行（`finishRemoval`）は `.watching` なら `release` をすぐに呼んでいた。イベントのコールバックが自分の受け手を解除して run loop を回すと、main キューに積んだ解除がその中で走り、最外のコールバックが戻る前に `user_data` が解放されうる。イベントは main キューの block の外からも来る（`ClipboardChangeMonitor` のアプリの再活性化での追いつき `resumePolling → tick`。そこで回した run loop は main キューを流す）
- **直し**（`Clipboard/ClipboardReceiver.swift` の `ClipboardListener`）: 共通の `Registration.runCallback`・`deferReleaseIfInCallback` と同じ不変条件を受け手に入れた。`done_fn`（成功・失敗・`CANCELED` の 3 つ）とイベントの呼び出しを `runCallback`（深さ）で囲み、`releaseOnce` は深さが 0 でなければ印だけ残して、最外の呼び出しが戻ったときに 1 回呼ぶ。解除の印（`markRemoved`）と hub からの解除（`removeHandler`）は先にしてよいので、そのまま `finishRemoval` でする
- **状態を 1 つ足した**（`.starting`）: hub に登録した後、成功の `done_fn` を呼んでいる間。`finishRemoval` は `.starting` でも hub から外して終わらせ（`release` は `done_fn` が戻った後）、イベントは `.watching` だけが受ける（`done_fn` の中で回った run loop に来たイベントは配らない。前と同じ）。前の形では、成功の `done_fn` の中で解除の行が走ると状態が `.pending` のままなので何もせず、`release` が来ない穴になっていた。開始は main キューの block なので、今の道では `done_fn` の中で main キューは流れず起きないが、同じ深さの管理で塞いだ
- **通知の受け手**: `EventLedger` の `Registration.runCallback` を通る（`NotificationReceiver` の 2 つの帳簿）ので、同じ穴は無い。Dialog の help も `runCallback`、Share と各機能の完了は `Registration.complete` を通る。深さの管理を持たずに C のコールバックを呼ぶのは Clipboard の受け手だけだった
- **検出器**（`ClipboardTestSupport.swift` の `ClipboardProbe`）: probe の `onCall`（コールバックの中で試験が走らせるコード）の間の深さを数え、その間の `recordRelease` を `DURING-CALLBACK release` と記録して、コールバックの後の release と同じ数（`ProbeKeeper.callbacksAfterRelease`）に足す。`VMGatedTestCase` の前後の `TestProcess.check` で、その試験の失敗になる（最後の試験の後はプロセスの終わりの `NTK-LATE-CALLBACK`）。`onCall` の無い probe は数えない（別スレッドの記録と main の release が重なっても誤検出しない）
- **足した試験**:
  - `ClipboardListenerTests.testARemovalInsideAnEventWhoseCallbackRunsTheRunLoop`: 偽の hub のイベントを main の run loop の block（`FakeClipboard.sendFromRunLoopBlock`。`CFRunLoopPerformBlock`）から配り、コールバックの中で解除して、hub の解除（`remove`）が走るまで run loop を回す。中で解除が走ったこと（A-1 の場面ができたこと）、そのときの release が 0 回、戻った後に 1 回（main）、hub の登録が 0
  - `ClipboardListenerTests.testARemovalInsideANestedEventWaitsForTheOutermostCallback`: 外のイベントのコールバックが run loop を回し、その中の 2 つ目のイベントのコールバックが解除する。解除は外のコールバックの run の中で走り、release は外が戻った後に 1 回
  - `LateCallbackCheckTests.testAReleaseDuringAProbeCallbackIsFound`: 検出器そのもの。コールバックの中の release が 1 件として見つかり、戻った後の release は数えない

### 14.2 B-2（`detect_values` の JSON と 1.x のブリッジ）

- **1.x のブリッジの写し**（`MacLibraryCApiTests/ClipboardLegacyValuesJson.swift`）: ブリッジはビルドから外れている（D-22）ので、1.14.0 の `mac/UnityMacPlugin/UnityMacPlugin/Clipboard/UnityMacClipboardJsonParser.swift`（git の blob `f48d8ea9`。今の HEAD と同じ）から `ClipboardJson.DetectedValuesJson`、`encode`、`dateStyle`、`encodeDetectedValues` を名前とログの行のほかはそのまま写した。C ABI に合わせて直さない（1.x の出力の代わり）
- **足した試験**（`ClipboardValuesJsonTests.swift`。偽の Manager の上。貼り付け板は読まない）:
  - `testEveryFieldIsTheBridgesJson`: 11 の型のすべてに値があり、optional の有る・無し（`label`・住所の 5 欄・日時と time zone）、全サブフィールド、日時（UTC の秒まで）を持つ fixture で、ブリッジの写しの出力が golden の文字列と同じ、C ABI の出力がブリッジの出力と byte で同じ
  - `testEachFieldIsTheBridgesField`: 12 の鍵と各要素の欄を 1 つずつ比べる（違いが欄の名前で出る）。fixture の鍵がどれも空でないことも照らす
  - `testTheCABIsOwnDifferencesFromTheBridge`: C ABI だけの 2 つの差を別のケースに。有限でない数（`number` の NaN、`amount` の無限大）はブリッジでは JSON にならず、C ABI では `null`。U+0000 はブリッジでは `\u0000`、C ABI では U+FFFD で、ほかは同じ
  - `testTheAsyncCompletionGivesTheSameJson`: `ntk_clipboard_detect_values_async`（11 ビットすべて）の完了で golden と同じ JSON を `ntk_string` で受け、release が 1 回（main）。`FakeClipboard` に `detectValues` と `detectedValues` を足した
- golden の文字列は、ブリッジの写しの出力として VM で初めて照らす（この Mac では流していない）。違えば、golden を直す前にブリッジの写しとの差を見る

### 14.3 C-1（Dialog の「取り消しの後の遅い結果」）

- 前の `testACancelRightAfterTheID` の後半は、偽の Manager の取り消しが要求を消すので、遅い答えが受け口に届いていなかった。この試験の注釈を「偽物が自分で捨てる」に狭め、届く形の試験を足した
- `FakeDialogManager.deliverLate`: `show` に渡された完了を（取り消しと答えの後も）持っておき、main キューでもう一度呼ぶ。受け口に届いた数を `lateDeliveries` で数える
- **足した試験**（`DialogReceiverTests.swift`）:
  - `testALateAnswerAfterTheCancelReachesTheReceiverAndChangesNothing`: 取り消しの `CANCELED` と release の後、遅い成功（開くパネルの答え）と遅い `cancelled` が受け口に届き（`lateDeliveries` が 2）、C のコールバックも release も増えない。結果のハンドルは C のコールバックの引数でしか作らない（`Registration.complete` は RELEASED で何も触らない）ので、渡されないハンドルは作られない
  - `testALateAnswerAfterTheAnswerReachesTheReceiverAndChangesNothing`: 答えの後の 2 度目の答えも同じ

### 14.4 確かめたこと

| 確かめ | 結果 |
|---|---|
| Xcode 26.6 の build-for-testing（scheme `MacLibraryCApi`。arm64、ASan、TSan、x86_64） | 4 つともエラー 0、警告 0（TSan の試験の host の `duplicate -rpath` 1 件は認めた例外）。DerivedData は scratchpad の 1 か所を型ごとに使い、組んだ後に消した |
| `python3 scripts/mac/check_c_abi_contract_mac.py --require-compile --require-complete` | FAIL 0（symbols は `--library` が無いので SKIP）。初めは受け口のログの監査（別の係が足した logs）が `releaseOnce` の `self.isReleased`（public）を断ったので、その補間を消した |
| 自己テスト（`python3 -I -B -m unittest`） | `test_check_c_abi_contract_mac` 103 件 OK |

- ログの照らしの表（`names`）には足していない: `isReleased` の補間そのものを消したので要らず、別の係のスクリプトにも触れていない

### 14.5 VM で流すべきテスト

- `--capi`（15 と 26、4 つの型）の全件。とくに `ClipboardListenerTests`（新しい 2 件と、`.starting` を足した後の既存の 6.1 の行）、`ClipboardValuesJsonTests`（4 件）、`DialogReceiverTests`（新しい 2 件と `testACancelRightAfterTheID`）、`LateCallbackCheckTests`（新しい 1 件）、`ThreadContractTests.testAChangeListenerRemovedOffTheMainThreadAgainstChanges`。検出器が変わったので、`onCall` を使う既存の試験（`NotificationEventTests` の帳簿の差し替え・配る間の解除、`DialogReceiverTests` の完了・help の中の取り消し）に `DURING-CALLBACK` が出ないことも全件で確かめる

## TB-0 の VM（2026-11-30）

木は worktree（作業ツリーは使っていない）。単体テストは `git archive` を VM に写して `xcodebuild test`（`MacLibrary` のスキーム、`MacLibraryExample` のスキームの `MacLibraryExampleTests`）、UI テストはランナーの `--feature Share` と `--feature Notification`。基準（0g の後）と比べた。基準は取り直していない。

| 木 | VM | `MacLibraryTests` | `MacLibraryExampleTests` | Share（基準との差） | Notification（基準との差） |
|---|---|---|---|---|---|
| `d74c9469`（TB-0） | 15 | 506 件すべて通った | 20 件すべて | 52 件すべて（changed 0、added 3） | 65 件中 2 件が落ちた（N7・N22、下） |
| `fb42bfeb`（TB-0 のレビューの直し） | 15 | 511 件すべて | 20 件すべて | 52 件すべて（changed 0、added 3） | 65 件中 1 件が落ちた（N22、下） |
| `fb42bfeb` | 26 | 511 件すべて | 20 件すべて | 56 件すべて（changed 0、added 3） | 65 件すべて（changed 0、added 1） |

- **足した試験が流れたこと**（xcresult の名。1b の締めの fixture の 498 件と比べた。15・26 とも）: `d74c9469` の 8 件（`NotificationOperationTests` の `isValidIsFalseOnlyForTheTriggersTheSystemRaisesFor`（引数 11）・`theRemovalsCompleteOnceOnMainAfterTheCall`・`theRemovalsWithoutAnAppBundleFailWithTheirCompletion`・`theRepositoryRefusesAnInvalidTriggerBeforeTheCenter`、`NotificationDelegateInstallerTests/theInstalledFlagIsKeptInTheGivenState`、`ShareRequestTests` の `aNamedServiceGoesThroughTheQueueAndCompletes`・`aNamedServiceIsRefusedWhileAShareIsInProgress`・`aNamedServiceWithoutItemsFailsOnce`）が通った。`fb42bfeb` では、B-1 の 3 件（`aNamedServiceForTheForegroundInTheBackgroundIsNotPerformed`・`aNamedServiceForApplicationModalHasNoPresenter`・`aStartedNamedServiceLetsADialogRunButNotAnotherShare`）、B-2 の `aRemovalFromTheBackgroundCompletesOnMainOnlyAfterItsCallReturned`（引数 4）、B-3 の exit test `NotificationInstallProcessStateTests/theLibraryInstallerSetsTheStateThePublicQueryReads`、関数参照のコンパイルの確かめ `theOneXRemovalsKeepTheirFunctionTypes` も流れて通った（`d74c9469` の `theRemovalsCompleteOnceOnMainAfterTheCall` は直しで置き換わった）。消えた試験は無い
- **B-3 の exit test**: 15 の VM で、この試験だけを `-only-testing` で流しながら 0.1 秒ごとにプロセスを見た。`xctest` が 2 つ（別の pid、どちらも xcodebuild の子）動き、結果にも 2 つの pid（`passed on 'My Mac - xctest (11547)'` と `(11551)`）で通ったと出た。子のプロセスを起こせ、試験の本体は別のプロセスで動いた（隔離されている）
- **15 の落ちたもの**:
  - N7（`d74c9469` の回、`notificationRoot`: Updated Notification の根が 10 秒で出ない）: その時刻に NotificationCenter の `canDisplayWhileCenterIsClosed: false`。バナーを出さない OS の揺れ（0d の 34 章）。`fb42bfeb` の回では通った
  - N22（両方の回、`overlay`: 本文を押した後の読みを見分けられない）: 揺れ。原因は、押した直後の 1 回の読みが「根が消え、根の強調の付いた枠（`(658,36,350,77)`）の identifier の無い group だけが残る」形だったこと。これは 26 で見た閉じていく根の形で、15 の規則（`highlightLayerStep` は根が残っている形だけ、`closingRoot` は 26 だけ）が通さない。再現: `fb42bfeb` の N22 だけを 15 で 7 回流して 6 回落ちた（読みを失敗の文に足した写しでも同じ形）。1b の木（`b02955f6`）でも 3 回中 1 回落ちたので、TB-0 の誤りではなく、15 の OS がこの形を出すことが増えた揺れと読む。直し方の案: Support の 15 の規則に、本文の押下に限って `closingRoot` の形（根が消え、強調の付いた枠の group が 1 つ、親が同じ）を通す。Support の変更なので、ハッシュの固定し直しと Codex の確かめが要る

## TM-1（2026-11-30、26 の VM、26.6.2・Xcode 26.6。木は `fb42bfeb`）

試作: `results/probes/2-tm1-notification/`（`UNUserNotificationCenter` を直に。bundle id は MM-13 の UI テストで権限に答えるため `dev.ntkprobe.mm13`）、`results/probes/2-tm1-named-share/`（`MacShareManager.shareViaService(content:serviceName:presenter:)` の後に待つ Dialog）、G2-3 は 1b の `results/probes/1b-category-readback/` を `fb42bfeb` で流し直した。権限の状態は、未決は `ncreset.sh`（26 の形）で戻し、拒否と許可は MM-13 の UI テストで問い合わせに答えて作った。15 では流していない（下の結果は 1b で 15 と 26 が同じだった項目の性質で、比べが要る差は出ていない）。

### G2-1（MP2-13）: 権限が無いときの `add`

| 権限 | 即時 | 5 秒後 | 同じ id でもう一度（更新） | すぐの pending / delivered | 8 秒後 |
|---|---|---|---|---|---|
| 未決（`notDetermined`） | 成功（エラー無し） | 成功 | 成功 | pending `tm1-5s`、delivered `tm1-now` | pending 無し、delivered `tm1-5s`・`tm1-now` |
| 拒否（`denied`） | 成功 | 成功 | 成功 | 同じ | 同じ |
| 許可（`authorized`、比べ） | 成功 | 成功 | 成功 | 同じ | 同じ |

- **権限が未決でも拒否でも、`add` は黙って成功する**。予約は pending に入り、時刻に発火して delivered の一覧にも載る（許可のときと区別がつかない）。利用者に見える表示（バナー）は、拒否では出ない見込みだが、この測りでは見ていない
- **MP2-13: 決め直しが要る**。設計の 707 行の条件（「黙って成功すると分かる」）に当たる。iOS P2-10 の形（受け口が先に状態を確かめて `PERMISSION_DENIED`）にする

### G2-4（MP2-10）: 削除の直後の予約を 20 回

- 許可の状態で 20 回: (1) id X を 60 秒で予約 → `removePendingNotificationRequests(withIdentifiers: [X])` → すぐ X をもう一度 `add`、(2) `removeAllPendingNotificationRequests()` → すぐ Y を `add`。どちらも 20 回とも、`add` の完了の時点と 0.5 秒後の両方で X・Y が pending に残った（削除が後から効いて予約を消すことは無かった）
- **MP2-10: 推奨のままでよい**（完了は system の削除の呼び出しが戻った後に main で 1 回。macOS では呼び出しの順がそのまま効いた）

### MP2-21: 落ちる trigger（`UNTimeIntervalNotificationTrigger` の初期化）

| 入力 | 結果 |
|---|---|
| NaN、0、-1 | `NSInternalInconsistencyException`（`time interval must be greater than 0`）でプロセスが終わった（終わりの状態 134） |
| 30 秒・59.9 秒で繰り返し | `NSInternalInconsistencyException`（`time interval must be at least 60 if repeating`）で終わった |
| 60 秒で繰り返し、0.001 秒、+∞（繰り返しあり・なし）、1e300 | 落ちなかった |

- **MP2-21: 推奨のままでよい**。`NotificationTrigger.isValid`（`seconds > 0 && (!repeats || seconds >= 60)`）は、macOS で落ちる入力とちょうど一致した（なお、`Task { @MainActor }` の中でこの例外が起きると、AppKit の event loop が例外を吸い込み、プロセスは落ちずに main の仕事が止まった。最初の回はその形で止まり、main の上で直に作る形に直して測った）

### G2-3（MP2-16 の (4)・MP2-23）: category の読み直し

- `fb42bfeb` で 7 つの category（サンプルと同じ形、ふつうの action、文字入力の placeholder が nil・空、Unicode と絵文字、前後の空白、action 無し）を `registerCategory` で登録し、7 つとも成功、system から直に読んだ値も書いたとおりだった（1b の 26・15 の測りと同じ）。OS が値を整えることは無かった
- **MP2-16 の (4)・MP2-23: 推奨のままでよい**（`notReadBack` は値の整えでは起きない。本当に反映されないときだけの見分けとして足す）

### G2-2（Share の枠）: 名指しのサービスで枠を返した後

- **Mail**（`com.apple.share.Mail.compose`）: `shareViaService` の 0.3 秒後に Dialog を頼んだ。サービスが始まった時点で枠が返り、アラートが開いた（1.25 秒）。同じころ Mail が前に出てアプリが後ろに回り、アラート（layer 8 → 0）は Mail の作成の window の下に隠れた。共有は 2.2 秒で `completed: true`。アラートは 8 秒後の run loop の `abortModal` で閉じた（`cancelledBySystem`）。Mail の作成の window はそのまま残った（閉じる・入力が失われるは無し）
- **Messages**（`com.apple.share.Messages.compose`）: VM では `serviceUnavailable` で始まらなかった（アカウントが無いため）。待っていた Dialog はすぐ開いた
- 1b の B-1（ピッカーの後）と同じ形で、壊れないが、アラートがサービスのアプリの下に隠れうる
- **Share の枠: 推奨のままでよい**（1b の B-1 と同じく、前後の重なりは OS に任せる。C の契約（完了は 1 回、2 つ目は `SHOW_FAILED`）は変わらない）

## TB-2 の VM（2026-11-30、`--capi`。木は `4a6b63f8` の worktree。`cd07efd0` の直しを含む）

### 26（26.6.2、Xcode 26.6）

| 型 | ビルド | 結果 |
|---|---|---|
| 通常 | 通った（警告 0） | 159 件中 158 件が通り、1 件が落ちた |
| ASan | 通った（警告 0） | 同じ 1 件だけが落ちた。ASan の報告は無い |
| TSan | 通った（警告 1） | 同じ 1 件だけが落ちた。TSan の報告は無い |
| x86_64（Rosetta） | 通った（警告 0） | 試験が始まらず止まった（下）。0 件 |

- **落ちた 1 件**（3 つの型で同じ、揺れではない）: `MacLibraryCApiTests` の `RegistryTests/testCancelClosesTheBoxInsideTheCallFromAnotherThread`（`XCTAssertEqual failed: ("Optional(false)") is not equal to ("Optional(true)")`: 別のスレッドからの `Registry.cancel` の呼び出しの中で、箱が閉じていない）。読み: `Registry.cancel` は `entry.closeRequestBox()` で `CancellableKind.closeBox` に箱を閉じさせるが、試験の種類 `TestKinds.dialog`・`TestKinds.load`（`RegistryTestSupport.swift`）の `closeBox` は `{ _ in }` で何もしない。種類が箱を閉じる責任を持つ形（`testACancelBeforeTheStartClosesTheBox` は自分の種類で閉じた回数を数える）なので、**試験の誤り**（試験の種類が箱を閉じない）と読む。直すのはコードの係
- **Rosetta の x86_64**: 26 の VM には Rosetta が入っていない（`arch -x86_64 /usr/bin/true` が `Bad CPU type in executable`）。ビルドは通るが、`xcodebuild test-without-building`（`arch=x86_64`）は `Package reference com.apple.pkg.RosettaUpdateAuto ...` を出したまま 8 分以上進まなかった（画面に問い合わせは無かった）。ランナーの上限（3600 秒）を待たず、VM の中のその xcodebuild を止めた。ランナーは `FAIL x86_64: 0 tests (exit summary)` と、型どうしの数の違い（`[0, 159]`）を記録した（**ランナーの誤りではない**）。入れるには VM の中で `softwareupdate --install-rosetta --agree-to-license`（sudo とネットワーク。数分）。VM の状態を変える（資格の項目には無いが、15 と 26 の両方に入れることになる）ので、入れるかは親の判断。入れていない
- **TSan のときの host app**: 起動した（`MacLibraryCApiTestHost` の版の行が出て、host で動く試験が通った）
- **`NotificationInstallTests`**: 7 件すべて通った（`testOnTheMainThreadTheDelegateIsInstalledBeforeItReturns`・`testCallAfterTheHostReplacedTheDelegateInstallsItAgain` などで、VM の本物の通知センターに delegate を入れられた。権限は求めていない）。`HostlessProcessTests` の 4 件も通った
- **版の行**: プロセスごとに 1 行（`[VersionCheck] MacLibrary is 1.3.0 and MacLibraryCApi is 2.0.0: use the two frameworks of the same version`）。host（`MacLibraryCApiTestHost`）と hostless（`xctest`）でそれぞれ 1 行、3 つの型で同じ。今の版の組では不一致の行になる
- **`MacLibraryCApiUITestApp`**: Xcode 26.6 で組めて（警告 3）、`open` で起動し、6 秒後も動いていた（版の行が 1 行出た）。落ちた記録は無い

### 15（15.8.3）

- **4 つの型ともビルドで落ちた**（`FAIL <型>: 0 tests (build)`、エラーの行 0）。`--keep-vm-run` で流し直して VM のビルドのログを読んだ: ランナーは `DEVELOPER_DIR=/Applications/Xcode26.6.app/...` を選んでいるが、15 の VM の Xcode 26.6 は初回の起動（`xcodebuild -runFirstLaunch`）をしておらず、system 側の `DVTDownloads.framework` が 26.3 のままで、26.6 の `IDESimulatorFoundation` の plug-in が読めず `xcodebuild failed to load a required plug-in ... run 'xcodebuild -runFirstLaunch'` で止まった。**試験やランナーの誤りではなく、15 の VM の Xcode 26.6 の準備の不足**
- 15 の VM には `/Applications/Xcode26.6.app`（26.6）と `/Applications/Xcode26.3.app` が入っている（`/Applications/Xcode.app` は無い）。既定（`xcode-select`）は 26.3
- `-runFirstLaunch` は system の共有の部品（`/Library/Developer/PrivateFrameworks`）を 26.6 のものに入れ替えるので、15 の基準に使う Xcode 26.3 のビルドに影響しうる。流すかは親の判断。流していない
- 15 も Rosetta は入っていない

## VM の準備（2026-11-30。親の判断で）

- **Rosetta**: 26 と 15 の VM で `sudo softwareupdate --install-rosetta --agree-to-license` を流し、どちらも `Install of Rosetta 2 finished successfully`。その後 `arch -x86_64 /usr/bin/true` が通った（VM の中だけの変更）
- **15 の Xcode 26.6 の初回の起動**: `DEVELOPER_DIR=/Applications/Xcode26.6.app/Contents/Developer` で `xcodebuild -runFirstLaunch`（`Install Succeeded`）。`xcode-select` は `/Applications/Xcode26.3.app/...` のまま、既定の `xcodebuild -version` は 26.3
- **26.3 が壊れていないこと**（`e75e49c1` の木）: 26.3 で `MacLibrary` と `MacLibraryExample` の build-for-testing がどちらも通った（エラー 0、警告 0、plug-in の読み込みの失敗 0）。ランナーの `--where vm --feature Dialog`（26.3 で組む）も 55 件すべて通り、基準との差は changed=0、added=4（D18〜D21）

### `e75e49c1` での `--where vm26 --capi`（Rosetta を入れた後）

- 4 つの型ともビルドが通り、194 件を流した（x86_64 も Rosetta で流れた）。どの型でも 3 件が落ちた: `RegistryTests/testCancelClosesTheBoxInsideTheCallFromAnotherThread`（試験の種類の誤り。TB-4 で直った）、Clipboard の `testAppendWithTheCopysChangeCountAndAfterAnotherWrite`（`the main thread did not get there`）、`testReadReadDataSnapshotAndClear`（読んだ値が `hello\nsecond` で、期待は `hello`）。ASan ではさらに `testTheValuesJsonOfNothingFound` が host の `abort()` で落ち、`heap-use-after-free` が 2 回（`ClipboardProbe.record(_:)` の中。`probeDone` の C の callback が、`removePasteboard` の完了から呼ばれた時点で、もう解放された probe を読んだ）。TSan では同じ `ClipboardProbe.record` の `Array.append` で SEGV（`swift_isUniquelyReferenced_nonNull_native`）が 2 回。どれも試験側の probe の寿命（完了が来る前に probe を手放す）による見込み（試験の誤り。コードの係へ）

## TB-4 の VM（2026-11-30、木は `8565a7b6` の worktree）

### `--capi`（15 と 26、4 つの型）

| VM | 型 | 件数 | 通った | 落ちた |
|---|---|---|---|---|
| 15（C ABI は Xcode 26.6、既定は 26.3） | 通常・ASan・TSan・x86_64 | 222 | 219 | 3（どの型も同じ） |
| 26（26.6） | 通常・ASan・TSan・x86_64 | 222 | 219 | 3（どの型も同じ） |

- 4 つの型とも両方の VM で組めて流れた（15 は `-runFirstLaunch` の後、x86_64 は Rosetta で）
- **`RegistryTests/testCancelClosesTheBoxInsideTheCallFromAnotherThread` は通った**（`TestKinds` の直し）。`RegistryTests` は 38 件すべて通った
- **TB-4 の試験**: `DialogEntryTests` 13 件・`DialogManagerTests` 4 件はすべて通った。`DialogReceiverTests` は 11 件中 10 件が通り、`testNoHelpCallbackIsNoHelpButton` が落ちた。ただし落ち方は host の `abort()` で、落ちた所は Clipboard の試験の `ClipboardProbe.record(_:)`（前の Clipboard の試験の遅い完了が、この試験の間に解放済みの probe に書いた）。Dialog の試験そのものの誤りではない
- 落ちた 3 件（両方の VM、4 つの型で同じ）: Clipboard の `testAppendWithTheCopysChangeCountAndAfterAnotherWrite`（`the main thread did not get there`）、`testReadReadDataSnapshotAndClear`（読んだ値が `hello\nsecond`）、上の `testNoHelpCallbackIsNoHelpButton`。ASan は `ClipboardProbe.record` の `heap-use-after-free` を 3 回、TSan は `ClipboardProbe.record` の `Array.append`・`objc_retain` で SEGV を報告した。`e75e49c1` の回と同じ Clipboard の試験側の probe の寿命の問題（試験の誤り。コードの係へ）
- **x86_64**: 15・26 とも 222 件が流れ、落ちたのは同じ 3 件だけ

### C ABI の Dialog の UI テスト CD1〜CD8（26、参考の結果）

親の連絡（capi の UI テストの基底とアプリが VM の確かめをせずに動く作りで、直し中）より前に流してしまったので、結果は参考としてだけ残す（Support の確かめが弱いままの結果で、使えない）。流し方: VM の中で他のアプリの通知の記録を消し（残り 0）、Xcode 26.6 で `MacLibraryCApiUITestApp` のスキームを組み（警告 0）、`TEST_RUNNER_NTK_HOST=vm`・`TEST_RUNNER_NTK_ALLOW=panels` で `DialogCApiUITests` を流した。

- 通った: CD1・CD4・CD5・CD6・CD8
- 落ちた: CD2（`NTK-STEP:overlay help button is not hittable`）、CD3（`the red symbol is mostly red` の比べが 0.0。アイコンの色を読む所で赤が 1 つも数えられず、大きさの比べには届いていない。`NSAlert` がアイコンを拡大する形かどうかは、この回では分けられなかった）、CD7（`NTK-STEP:overlay ntk-capi-choose.txt is not hittable`）

## `--capi-ui` の VM（2026-11-30、木は `7a3815de` の worktree。基準は取っていない）

### 26（26.6.2）

- **ふつうの回**（2 回の xcodebuild）: 13 件中 10 件が通った。`CApiSupportRuleTests` の CS1〜CS3、CD1・CD2・CD4・CD5・CD6、ランナーの `#buttonCoverage`（10 行のボタンの網羅）と `#fixture`（fixture の照合）が通った。落ちたのは CD3・CD7・CD8（下）。要約はサンプルと同じ形（`[enumeration] 11 UI tests match ...`、`[select]`、`[binary]`、`[summary] 13 results`、`results.jsonl` の 1 行 1 件）で出た。基準のファイルが無いので `[baseline] none (test_mac.capi-ui.baseline.vm26-26.6.2.json)`
- **Xcode の版の記録**: `NTK-VM ui xcode 26.6`、`[vm] building the C ABI's UI tests (vm26: the VM's default Xcode 26.6; the C ABI's Xcode 26.6, ad-hoc)`、`environment.json` の `xcode` は `26.6`
- **1 回に 1 つ**（`--name-each-test`）: 11 回の xcodebuild で流れ、結果は同じ（13 件中 10 件、落ちたのは同じ 3 件）
- **CD3**（`the red symbol is mostly red` が 0.0）: VM の写しだけで `iconColorShares` に読みの出力を足し、CD3 だけを流して読んだ。アイコンの要素は正しく取れていた（label `Circle alert`、`(401,169,66,66)`、アラートの中）。その 66×66 の画像は白と灰色と黒だけで、色の付いた画素は 0（上位の色は `1.0,1.0,1.0` が 700、`0.9,0.9,0.9` が 313、`0.2,0.2,0.2` が 17 …）。赤・青・小さい（12 pt）の 3 つのアラートで、画像の読みがまったく同じだった。**要素の取り方の問題ではなく、描き方の問題**: 渡した色と大きさがアラートのアイコンの描画に届いていない（記号が黒の単色で、同じ大きさで描かれている）。`NSAlert` がアイコンを 66 の枠に収めるので、大きさは画素の数でしか比べられないが、その数も 3 つで同じだった
- **CD7**: `NTK-STEP:overlay fixture item a.txt is covered by another owner's window or no window takes the click (noWindow)`。開くパネルの中の fixture の項目に、押す前の確かめが窓を見つけられない（パネルが別のプロセスの窓で描かれている形の見込み。押していないので安全側の止まり）
- **CD8**: 保存のパネルの結果の `directory` と `save` が `/tmp/ntk-uitest-...` で返り、試験の期待は `/private/tmp/ntk-uitest-...`（同じ場所の、symlink を解いた形と解かない形の違い）。試験の期待か、C ABI が返す path の形（解くか解かないか）のどちらに合わせるかはコードの係の判断
- **予期しない割り込み**（1 回）: `--name-each-test` の回で CD1 が始まった直後に、VM の中で TextEdit を開いて前に出した（閉じずに残した）。CD1 は `NTK-STEP:launch the app did not come to the foreground`、CD3・CD5・CD7 は `NTK-STEP:overlay ... covered by another owner's window ... (blocked)`、CD2 は XCTest の割り込みの扱いの後に `dialog.alertHelp` が無効になって押せなかった（押していない）。どの試験も押す前に止まり、試験ごとに失敗として記録され、回は最後まで進んだ（`#buttonCoverage` も、押されなかったボタンがあるので `NTK-RUNNER:buttonCoverage` で落ちた）。終わった後に TextEdit を閉じた

### 15（15.8.3）

- **ふつうの回**: 13 件中 11 件が通った。CS1〜CS3、CD1・CD2・CD4・CD5・CD6・**CD7**、`#buttonCoverage`、`#fixture` が通った。落ちたのは CD3（26 と同じ `0.0`）と CD8（26 と同じ `/tmp` と `/private/tmp` の違い）。CD7 の `noWindow` は 15 では出なかった
- **Xcode の版の記録**: `[vm] building the C ABI's UI tests (vm: the VM's default Xcode 26.3; the C ABI's Xcode 26.6, ad-hoc)`、`NTK-VM ui xcode 26.6`（既定の 26.3 と、C ABI に使った 26.6 の両方を記録した）
- **1 回に 1 つ**: 11 回の xcodebuild で流れ、結果は同じ（13 件中 11 件、落ちたのは CD3・CD8）
- 両方の VM の回のフォルダーと失敗の結果の束は、読んだ後に消した。VM は止めた

## `--capi` と CD3・CD7 の切り分け（2026-11-30、木は `20e495fd` の worktree。`7dce9611`・`d7612ad2` を含む）

### `--capi`（26、4 つの型）

- 4 つの型とも 245 件中 243 件が通った（x86_64 も同じ）。ASan・TSan の報告は無かった（前回の `ClipboardProbe.record` の use-after-free と SEGV は出ない）
- **`LateCallbackCheckTests`**: 4 件すべて通った。4 つの型のログで `NTK-LATE-CALLBACK` は 0 行、`AFTER-RELEASE` も 0 行（遅れた callback は無い）
- **前回の 3 件**: `DialogReceiverTests/testNoHelpCallbackIsNoHelpButton` は通った。Clipboard の 2 件（`ClipboardPasteboardTests` の `testAppendWithTheCopysChangeCountAndAfterAnotherWrite`・`testReadReadDataSnapshotAndClear`）は、4 つの型とも `the main thread did not get there` で落ちた。落ちた所はどちらも `ClipboardPasteboardTests.swift:29`、つまり `tearDown` の中の、試験が作った名前付きの貼り付け板を消す `ntk_clipboard_remove_pasteboard_async` の release を 10 秒待つ所。`AFTER-RELEASE` が 0 なので、その削除の完了と release は 10 秒の後にも、プロセスの間にも来ていない（遅れたのではなく、来ない）。試験の本体（append・read）の後の片づけで止まっている。直すのはコードの係

### `--capi`（15、4 つの型）

- 26 と同じ: 4 つの型とも 245 件中 243 件が通り、落ちたのは同じ Clipboard の 2 件（`ClipboardPasteboardTests.swift:29` の片づけの待ち）。`LateCallbackCheckTests` 4 件は通り、`NTK-LATE-CALLBACK` も `AFTER-RELEASE` も 0 行、sanitizer の報告も無い。x86_64 も同じ

### CD3（26）

| 読み方 | 赤の画素 / 色の付いた画素 |
|---|---|
| ライブラリの画像（`isTemplate=false`、60 pt で 74×64、12 pt で 15×14）を (a) ふつうの窓の `NSImageView` の描画（`cacheDisplay`） | 60 pt: 2277 / 2277、12 pt: 105 / 105。手で同じ設定で作った画像も同じ |
| 同じ画像を (b) `NSAlert.icon` に置き、アラートの中の `NSImageView`（64×86。`sameImage=true`、`isTemplate=false`、`contentTintColor=nil`）の描画 | 60 pt: 1745 / 1745、12 pt: 1923 / 1923（`NSAlert` は 12 pt の画像も同じ枠に大きくして描く） |
| ライブラリの 1.x の `showDialog`（palette #FF0000、60 pt）を開いたまま、XCUITest の screenshot で CD3 と同じ読み方 | `circle.fill`: 2231 / 2281、`exclamationmark.triangle.fill`: 1620 / 1652（要素の label は `Circle alert`・`warning alert`、66×66） |
| `screencapture -l`（窓の server の合成） | VM では画面の収録の許可が無く、撮れなかった（`exit=1`） |

- C ABI の UI テストのアプリでも、ライブラリまでは正しく届いていた（debug のログ: `[icon] pointer: provided` の後、`Applying size: 60.0`・`Parsed HEX color: #FF0000`・`Applying palette rendering mode with colors: [... 1 0 0 1]`。青と 12 pt も同じ）
- **原因は撮る時刻**: CD3 の `iconColorShares` は `alert.waitShown()` の直後に screenshot を撮る。VM の写しだけで screenshot の前に 1 秒待つ形にすると、**CD3 は通った**（大きさの比べも含めて）。アラートが現れる途中（描き終わる前）の画像を読んでいた。色・大きさの描き方の問題でも、要素の取り方の問題でもない。直し方の案: screenshot の前に、アイコンの画像が安定する（続けて 2 回同じ）まで読み直す。直すのはコードの係
- サンプルの 1.x の色付きアイコン（上の 3 行目、同じライブラリの 1.x の口）は、同じ読み方で色が出た

### CD7（26、`--capi-ui` を 3 回）

- 3 回とも CD7 は通った（`noWindow` は出なかった）。3 回とも落ちたのは CD3（上の撮る時刻）と CD8（`/tmp` と `/private/tmp`）の 2 件だけで、13 件中 11 件が通った。前回（`7a3815de`）の 1 回の `noWindow` は、4 回中 1 回のまれな形と読む。出たときの読み（窓の一覧）は、この 3 回では取れなかった

## TB-6 の VM（2026-11-30。TB-7 の分も足した。基準は取っていない）

木は 2 つ。初めは `b8a252a9` の worktree で 26 の `--capi` と `--capi-ui` 1 回を流した。TB-7（`81d8f9fb`）と `d6ae51bc` が入った後は、`dcee70e7` の worktree で 26（`--capi` と `--capi-ui` 3 回）と 15（`--capi` と `--capi-ui` 1 回）を流し直した。VM は 1 台ずつ、`--no-graphics --no-clipboard` で動かした。

### `--capi`（4 つの型）

- **26・`b8a252a9`**: 4 つの型とも 287 件すべて通った。
- **26・`dcee70e7`**: 4 つの型とも 293 件すべて通った。
- **15・`dcee70e7`**: 4 つの型とも 293 件すべて通った。Xcode は VM の既定が 26.3、C ABI に使ったのが 26.6。
- **型ごとの確かめ**:
  - Rosetta の x86_64 も、ASan・TSan も同じ結果。sanitizer の報告は無い。
  - `LateCallbackCheckTests` は 4 件通った。4 つの型のログで `NTK-LATE-CALLBACK` は 0 行、`AFTER-RELEASE` も 0 行。
- **Clipboard の 2 件**: `ClipboardPasteboardTests` の `testAppendWithTheCopysChangeCountAndAfterAnotherWrite`・`testReadReadDataSnapshotAndClear` は、15・26 の両方で 4 つの型とも通った。前回の片づけの待ちは出ない。
- **suite ごと**（ふつうの型。どれもすべて通った）:

| suite | 件数 |
|---|---|
| `NotificationOperationTests` | 21 |
| `NotificationEventTests` | 18 |
| `NotificationInputTests` | 11 |
| `NotificationInstallTests` | 8 |
| `NotificationContentBuilderTests` | 6 |
| `ClipboardPasteboardTests` | 5 |
| `ClipboardEntryTests` | 19 |
| `ClipboardListenerTests` | 12 |
| `ShareTests`（`dcee70e7` のみ） | 6 |

### `--capi-ui`

| VM・木 | 回数 | 列挙 | 結果 |
|---|---|---|---|
| 26・`b8a252a9` | 1 | 21 件（xcodebuild 11 回）。ボタンの網羅は 21 行 | 23 件中 22 件が通った |
| 26・`dcee70e7` | 3 | 25 件（xcodebuild 12 回）。ボタンの網羅は 24 行 | 3 回とも 27 件中 26 件が通った |
| 15・`dcee70e7` | 1 | 25 件のうち CH1 を `osOnly` で除いた 24 件（xcodebuild 12 回） | 26 件中 25 件が通った |

- **どの回も落ちたのは CP1 の 1 件だけ**。
- **通った試験**: CN0〜CN5、CP2、CC1、CS1〜CS4、CD1〜CD8、CH1〜CH4（15 では CH1 は除く）、`#buttonCoverage`、`#fixture`。
- **CD3**: 撮り直しの形で、26 の 4 回（新しい木の 3 回と古い木の 1 回）と 15 の 1 回で、すべて通った。CD7 と CD8 も、どの回も通った。
- **ランナーの記録**:
  - `[vm] notification UI restarts: 3`
  - `NTK-VM ui xcode 26.6`
  - `[baseline] none (...)`

#### 回の印（`/private/tmp/ntk-vm-gate`）

host から 5 秒おきに VM の中を見た。

- **26・`dcee70e7` の 3 回、15 の 1 回**:
  - 回の始めには無かった。最初の試験の頃から印が現れ、中身は `ntk-vm-gate <回の id>` だった。
  - CC1 の間（通知から止まったアプリを起こす）を含め、回の間はずっとあった。
  - ランナーが終わった直後の確かめで消えていた（`after-exit ... absent`）。
- **26・`b8a252a9` の 1 回**: 回の間ずっとあり、今は無いことを確かめた。ただし見張りが先に止まったので、消えた時刻は取れていない。

#### CP1（ライブラリの誤り。15・26 で毎回）

- **何が起きたか**:
  - 試験の失敗は `NotificationPermissionCApiUITests.swift:64: XCTAssertEqual failed: ("requestPermission error=20 granted=0") is not equal to ("requestPermission error=0 granted=0")`。
  - 「許可しない」は押せていた。`granted=0` で返り、CP2 も通るので、問い合わせの扱いと設定の戻しは正しい。
- **VM のログ**（15・26 とも同じ）: `[NotificationRepositoryImpl] [requestAuthorization] failed: UNErrorDomain 1`
- **原因**:
  - system は拒否を `granted=false` と `UNErrorDomain` 1（`Notifications are not allowed for this application`）の組で返す。これは 1b の前の MM-13（`2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章、表の「拒否」の行）で測ったとおり。
  - `NotificationRepositoryImpl.requestAuthorization` は error を先に見て `permissionRequestFailed` にする。そのため SW-26 の新しい口（`requestPermission(options:presenter:completion:)`）の `.permissionDenied` → `.success(false)` の写しに届かず、C では `AUTHORIZATION_FAILED`（20）になる。
- **判断**:
  - 試験の期待（拒否は `NONE`・`granted=0`）は設計（SW-26、第 2 部の「拒否は `NONE` で `granted` = 0」）どおりで、OS の揺れでもない。直すのはコードの係。
  - 今の口（拒否を失敗にする口）で `UNErrorDomain` 1 を `permissionDenied` と `permissionRequestFailed` のどちらにするかも、合わせて決める必要がある。
  - CP1 は 64 行で止まるので、その先（`status=1`、拒否の後の `showImmediate` が `error=10`）はまだ確かめられていない。

#### UI テストのアプリの窓（1000×520）と VM の画面

- **測り方**: VM の画面は 15・26 とも 1024×768。VM の中で `CGWindowListCopyWindowInfo` で窓の枠を 5 秒おきに読んだ（VM にだけ置いた使い捨ての道具）。
- **ふだんの窓**: 枠は 26 が (12,62) から 1000×552、15 が (12,59) から 1000×548（題の帯を含む）。右端は 1012、下端は 614 前後で、画面に収まる。
- **画面からはみ出した時**: 両方の VM のどの回でも、回の始めから約 2 分の頃に 1〜3 回、窓の幅が 1167〜1200 に広がっていた。
  - 右端は 1179〜1212 で、画面の右端（1024）を越える。すぐ 1000 に戻った。
  - 26 の 1 回目の終わり近くに 1 回、996×550 があった。
- **見込みの原因**:
  - 結果の行（`ResultLine.field`）は幅の決まりの無い 1 行の label で、窓の contentView の `NSStackView` に入っている。そのため長い結果の文字列が窓を広げる。
  - 時刻から見て Dialog の試験の頃（CD7・CD8 のパスの長い結果か）。どの試験の時かは 5 秒おきの見張りでは特定できていない。
- **影響**: 広がっている間も試験は通った（ボタンの網羅も通る）。右の列（Share）の行が画面の外に出る時があり得るので、結果の行の幅を決めるかはコードの係の判断。

### 片づけ

- 両方の VM で、回のフォルダーと失敗の結果の束は読んだ後に消した。
- 窓を読む道具は 15 から消した。26 の `~/ntk-tools/winlist` は VM を止めた後なので残っている（VM の中だけ）。
- VM は 2 台とも止めた。

## CP1 の直しの VM（2026-11-30、木は `18a1526a` の worktree。`9de385d4`・`fcab186f` を含む。基準は取っていない）

26 → 15 の順に流した。VM は 1 台ずつ、`--no-graphics --no-clipboard` で動かした。

### `--capi-ui`

| VM | 回数 | 列挙 | 結果 |
|---|---|---|---|
| 26（26.6.2） | 2 | 27 件（xcodebuild 12 回） | 1 回目は 29 件中 27 件（CC1・CH1 が落ちた）。2 回目は 29 件中 28 件（CC1 が落ちた） |
| 15（15.8.3） | 1 | 27 件のうち CH1 を `osOnly` で除いた 26 件（xcodebuild 12 回） | 28 件すべて通った |

- 2 回目の 26 は、落ちた結果の束を残して読むために流した。
- 通知の UI の再起動は、26 が 3 回、15 が 2 回。

#### CP1

- 26 の 2 回と 15 の 1 回で、すべて通った。試験は 64 行の後も止まらずに最後まで進んだ。つまり次のところまで、すべて期待どおりだった:
  - `requestPermission error=0 granted=0`
  - `status error=0 status=1 has=0 hasError=0`
  - 拒否の後の `showImmediate error=10`、banner が出ないこと、余分な完了が無いこと
- CP2 も、どの回も通った。

#### 窓（前と同じ 5 秒おきの見張り。画面は 15・26 とも 1024×768）

- **26**: 2 回とも、窓はずっと (12,62) から 1000×552（題の帯を含む）で、画面に収まっていた。前回の 1167〜1200 の広がりは出なかった。2 回目に 990×546 と 980×540 が 1 回ずつあった。いずれも 1000 より小さく、窓が開く・閉じるときの動きの途中と読む。
- **15**: 窓はずっと (12,59) から 1000×548 だった。

#### 回の印（`/private/tmp/ntk-vm-gate`）

どの回も、回の間はあり、ランナーが終わった直後には消えていた（`after-exit ... absent`）。

#### 26 で落ちたもの

- **CC1**（試験・Support の誤り。26 で 2 回中 2 回、15 では通った）:
  - 失敗は `CApiApp.swift:313: NTK-STEP:launchCopy expected exactly one capi.launchCopy, found 0`。
  - XCTest の記録によると、止める前の確かめ（`before the stop`）では `capi.launchCopy` が見つかっていた。落ちたのは起こした後（`after the wake`）。
  - 次のことが同じ秒の中で起きていた: 通知の本文を押す（t=18.19 s）→ アプリが `Running Foreground` になる（t=18.71 s）→ `capi.launchCopy` を数えて 0。
  - その 0.2 秒後の tearDown では、窓の要素（`capi.result`）が見つかった。
  - `adoptWokenProcess` は、前面になった直後、窓を待つ（`waitForExactlyOne(app.windows ...)`）より前に `checkLaunchCopy` を呼んでいる。起こした写しの窓がまだできていない時に数えていると読む。
  - CC1 のこの確かめは `a59d4ac1` で足したもので、VM で流したのは今回が初めて。直し方の案: 窓を待った後に読む、または `capi.launchCopy` が 1 つになるまで待つ。直すのはコードの係。
- **CH1**（26 で 2 回中 1 回。原因は特定できていない）:
  - 失敗は `CApiApp.swift:683: NTK-STEP:copyMissing the share picker has no Copy`。picker は出ていたが、その時点で Copy のボタンが見つからなかった（押していない）。
  - 2 回目は通った。前の木（`dcee70e7`）では 26 の 3 回とも通っていた。
  - 1 回目の結果の束は、読む前に消していたので、そのときの picker の中身は取れていない。
  - 窓の固定（`fcab186f`）との関係は分からない。今の時点では、まれな揺れの候補として残す。

### `MacLibraryTests` の `NotificationOperationTests`

- **流し方**: `git archive 18a1526a mac` を VM に置いた。その上で `xcodebuild test -workspace MacWorkspace.xcworkspace -scheme MacLibrary -only-testing:MacLibraryTests/NotificationOperationTests` を ad-hoc の署名で流した。Xcode は VM の既定で、26 は 26.6、15 は 26.3。
- **結果**: 26 も 15 も、21 件すべて通った（`** TEST SUCCEEDED **`）。直しの試験 3 件も、両方の VM で通った:
  - `theNewPermissionRequestAnswersFalseForADenial`
  - `theSystemsDenialIsFalseOnlyForTheNewRequest`
  - `theOneXPermissionRequestKeepsTheDenialAsAFailure`

### 片づけ

- 回のフォルダー、失敗の結果の束、VM に置いた写しは、読んだ後に消した。
- 窓を読む道具は 15 から消した。26 の `~/ntk-tools/winlist` は残っている（VM の中だけ）。
- VM は 2 台とも止めた。

## CC1・CH1 の直しの VM（2026-11-30、木は `70120aaf` の worktree。26 の VM（26.6.2）。基準は取っていない）

`--capi-ui` を 2 回流した。落ちた結果の束を残す形にしたが、落ちたものは無かった。

- **結果**: 2 回とも 27 件の列挙（xcodebuild 12 回）で、29 件すべて通った。通知の UI の再起動は 2 回とも 2 回。
- **CC1**: 2 回とも通った（27.7 秒）。前回の `NTK-STEP:launchCopy ... found 0`（起こした直後に、窓より先に写しの印を読んでいた）は出なかった。
- **CH1**: 2 回とも通った（7.2 秒、6.8 秒）。Copy が無い形は出なかったので、ピッカーのボタンの一覧はまだ取れていない。
- **CP1**: 2 回とも通った。
- **窓**: 2 回とも (12,62) から 1000×552 で、画面に収まっていた。2 回目に 980×540 が 1 回あり、窓が開く・閉じる途中と読む。
- **回の印**: 回の間はあり、終わった直後には消えていた。
- **片づけ**: 前の回の残り（`~/ntk/failed` の CC1 の束 1 つ）は、始める前に消した。26 の窓を読む道具（`~/ntk-tools`）も消した。VM は止めた。

## 2b の最後の全件と基準（2026-11-30、木は `2030efc3` の worktree。途中で止めた。基準は保存していない）

親の指示で途中で止めた。理由は 3 つある:

- `LibraryLogAuditTests` が既知の誤りで落ちる（`9de385d4` の `granted`）。
- C ABI の直しがまだ入る。
- ホストのディスクの空きが少なくなっていた。

直しが全部入った後に、全部を流し直す。

### 流し終えたもの

- **smoke の `build`**（ホスト。組むだけで、テストは流していない）: `run_mac_capi_smoke.sh build --dist dist/1.15.0/mac` を、Xcode 26.6 と 26.3 の両方で、scratchpad の新しい場所に組んだ。どちらも 55 項目すべて PASS。VM の `run` には進んでいない。組んだ物は、ディスクの空きのため消した。

### 26 の `--where vm26 --baseline`（途中まで。13:16 UTC に始め、13:44 UTC 頃に止めた）

- **計画**: UI の列挙は 135 件。流すのは 128 件で、7 件を除く（xcodebuild 38 回）。
- **進んだところ**: 単体（`[unit] 0`、`[unit] 1`）を終え、UI の 38 回のうち 28 回目（`[ui 27]`、N21）の途中で止めた。
- **ここまでに落ちたもの 3 件**:
  - **`MacLibraryTests/LibraryLogAuditTests/noValueReachesTheLogVerbatim`**: 既知の誤り。揺れではない。
    - 失敗の文: `offenders → ["Notification/NotificationRepositoryImpl.swift:97 granted, privacy: .public (public but not a count, a flag or a case name)"]`
    - CP1 の直し（`9de385d4`）が入れたログの値で、`granted` が試験の許しの一覧に無い。直しは `924cac46` で入った。
  - **`MacLibraryExampleUITests/SupportRuleTests/testCenterLayoutAfterTheClickTellsWhatItCanAndRefusesTheRest`**: 試験の誤り。揺れではない。
    - 失敗の文: `SupportRuleTests.swift:527: XCTAssertEqual failed: ("clear") is not equal to ("cannotTell")`
    - 527 行は `after(others + [banner], others + [lit], press: .body, os: 15)` に `.cannotTell` を期待している。ところが `6de3b529` が、15 の本文の押しで「光った枠だけの閉じかけの root」を `.clear` と読む形に `NotificationRules` を変えた。この行が、その変更に合わせて直されていない。
    - OS によらず決まった結果なので、15 でも落ちる見込み。直すのはコードの係。
  - **`MacLibraryExampleUITests/NotificationEventUITests/testN20_categoryAddsOptions`**: OS の揺れ（既知の形）。
    - 失敗の文: `NTK-STEP:notificationRoot no root of 10s Notification in 22.1s`
    - VM の通知センターのログでは、N20 の通知（13:42:26 UTC）は `canDisplayWhileCenterIsClosed: false` で入っていた。通知センターが banner を出さないと決めた形。その少し前に通知センターが再起動していた（pid が変わった）。

### 片づけ

- 止めた後に、VM の中で走っていたランナーの残り（`--in-vm` の bash）を止め、VM の回のフォルダーと失敗の結果の束を消した。
- worktree を消した。
- 26 の VM は止めた。15 には触れていない。

### 2 回目（2026-11-30〜12-01、木は `30a6a18c` と `6474110c` の worktree）

`--capi` と `--capi-ui` は `30a6a18c` で流した。サンプルの `--baseline` と smoke は、止めて直した後の `6474110c` で流し直した。`mac/` は `30a6a18c` から変わっていない。VM は 1 台ずつ、26 → 15 の順。

#### 保存した基準（作業の木の `scripts/` に写した）

| ファイル | 中身 |
|---|---|
| `test_mac.baseline.vm26-26.6.2.json` | 新しい基準。11-29 の基準は `test_mac.baseline.vm26-26.6.2.2026-11-29.json` に改名して残した |
| `test_mac.baseline.vm-15.8.3.json` | 新しい基準。11-29 の基準は `test_mac.baseline.vm-15.8.3.2026-11-29.json` に改名して残した |
| `test_mac.capi-ui.baseline.vm26-26.6.2.json` | 新しくできた（capi-ui の基準は初めて） |
| `test_mac.capi-ui.baseline.vm-15.8.3.json` | **保存できていない**（下の CD1） |

- 2 つの改名したファイルは、HEAD の基準と byte で同じことを確かめた。
- 基準の中に、この Mac の名前やパスは無い。

#### サンプルと MacLibrary の全件（`--baseline`）

| VM・木 | 結果 | 前の基準（11-29、head `6ea81ea2`）との差 | 基準 |
|---|---|---|---|
| 26・`30a6a18c` | 665 件中 664 件 | changed 1（D8）、added 197、removed 10 | 保存されない（失敗と lost） |
| 26・`6474110c` | 665 件すべて通った | changed 0、added 197、removed 10（10 件とも `removed allowed`） | 保存した（38 回の xcodebuild、除外 7） |
| 15・`6474110c` | 662 件すべて通った | changed 0、added 197、removed 10（10 件とも `removed allowed`） | 保存した（40 回の xcodebuild、除外 10） |

- **`removed allowed` の 10 件**（`6474110c` の許しの表）:
  - 名前を変えたもの: `ClipboardErrorTests/noBridgeCollision`
  - 移したもの: `ClipboardLogAuditTests` の 3 件（今は `LibraryLogAuditTests`）
  - 消したもの: `NotificationDomainErrorTests` の 5 件、`ShareErrorTests/unknownHasCode1499`
- **新しい基準の数**:

  | VM | 対象 | 実行 | 除外 | MacLibraryTests | MacLibraryExampleTests | UI の内訳（Common / Notification / Dialog / Clipboard / Share） |
  |---|---|---|---|---|---|---|
  | 26 | 128 | 128 | 2 | 657 runs・514 passed | 21 runs・20 passed | 35 / 29 / 21 / 23 / 20 |
  | 15 | 125 | 125 | 5 | 同じ | 同じ | 33 / 31 / 21 / 22 / 18 |

- **26・`30a6a18c` の回**（保存されなかった回）:
  - 前の基準の 10 件が今の木に無く、ランナーが lost として断った（`tests that passed in the previous baseline did not pass now`）。ランナーの直し（許しの表）は `6474110c` で入った。
  - **D8**（`DialogUITests/testD8_showFileDialogChoosesAFile`）: 返った `directoryURL` が fixture でなく `/Users/admin/Documents` だった（`filePaths` は fixture の `a.txt` で正しい）。`6474110c` の回では通ったので、2 回中 1 回のまれな形と読む。パネルが fixture に移った後も、`directoryURL` が移る前の場所のままだった形。

#### `--capi`（4 つの型、`30a6a18c`）

- 26・15 とも、4 つの型で 309 件すべて通った。Xcode は C ABI が 26.6、VM の既定は 26 が 26.6、15 が 26.3。
- `NTK-LATE-CALLBACK` と `AFTER-RELEASE` は 0 行で、sanitizer の報告も無い。
- `LateCallbackCheckTests` 5 件（`testAReleaseDuringAProbeCallbackIsFound` を含む）と、Clipboard の 2 件は通った。

#### `--capi-ui --baseline`（`30a6a18c`）

- **26**: 29 件すべて通り、基準を保存した（27 件、除外 0、xcodebuild 12 回）。
- **15**: 2 回続けて、28 件中 27 件だった。決まりどおり、ここで止めた。
  - 落ちたのは 2 回とも `DialogCApiUITests/testCD1_alertButtonAndSuppression`。失敗は `DialogCApiUITests.swift:36: ... suppression=0 ... is not equal to ... suppression=1`。
  - XCTest の記録では、アラートを見つけた直後（約 0.1 秒後）に抑止のチェックボックスを押していて、押しが効いていない。
  - CD3 と同じく、アラートが現れる途中に触っている形と読む。試験・Support の待ちの問題。
  - 前の木（`dcee70e7`、`18a1526a`）の 15 では通っていて、その後の Support の変更にアラートの扱いは無い。
  - 2 回目の回の間は、前の smoke が起こした Problem Reporter.app が開いたままだった（後で閉じた）。1 回目はその前に流している。
  - 直し方の案: 抑止のチェックボックスを押した後に、値が 1 になったことを確かめる。または、アラートが落ち着くのを待ってから押す。直すのはコードの係。

#### smoke の `run`（13.7・13.11、`--arch both`）

| VM・木 | 26.6 で組んだ物 | 26.3 で組んだ物 |
|---|---|---|
| 26・`30a6a18c` | 2 回とも `hardened-dlv` の arm64 の steps だけが FAIL（`dialog: completion 8`、NOT_FOREGROUND）。ほかは PASS | すべて PASS |
| 26・`6474110c` | 19 項目すべて PASS | 19 項目すべて PASS |
| 15・`6474110c` | 19 項目すべて PASS | 19 項目すべて PASS |

- **`30a6a18c` の FAIL の原因**: 直前の `hardened` の拒否（abort、134）で開いた Problem Reporter.app が、次の GUI の app から前面を取っていた。`d2a2b41e` で拒否の確かめが最後に回り、通った。
- **`6474110c` の確かめ**:
  - 始めの「the app's gate refuses without NTK_HOST」は PASS。
  - 拒否の確かめ（`hardened` が Library Validation で拒まれ、status 134）が最後に来た。
  - `ENV` は出なかった。
- **`run` の渡し方**: VM の中で `NTK_HOST=vm bash run_mac_capi_smoke.sh run --work <作業の場所>` とした。13.7 の手順には `NTK_HOST=vm` が無く、無いとランナーの関門で止まる（exit 96）。
- **数えなかった回**: 1 回目は `NTK_HOST=vm` を渡し忘れた回。もう 1 回は、私が logs フォルダーを消したために壊れた回。
- **片づけ**: 終わった後に、smoke が起こした Problem Reporter（smoke の crash と同じ時刻に起動したもの）だけを閉じ、smoke の crash の記録を消した。

#### C ABI の XCTest の変異（26、`30a6a18c`。パッチは `2030efc3` で作ったもの）

6 つとも `git apply --check` で当たった。変異は scratchpad の worktree の中だけに当て、終わるたびに `git checkout -- mac` で戻した（`diff --stat` は空）。

| パッチ | 流し方 | 確実の欄の試験 | 結果 |
|---|---|---|---|
| `01-release-twice` | `--capi` の全件（通常の型） | `RegistryTests.testFromMainNothingRunsInsideTheCall`、`RegistryTests.testTryReleaseWorksOnceAndOnlyFromTheExpectedState`、`DialogReceiverTests.testACancelRightAfterTheID`、`NotificationOperationTests.testThePermissionRequest` | **4 件とも落ちた**（ほかに 133 件が巻き込まれて落ちた）。その後、`ThreadContractTests.testCancelsFromEightThreadsAgainstTheMainThreadsCompletions` で止まり、60 分の上限で打ち切られた（時間切れ）。ASan も同じ所で止まったので、回ごと止めた |
| `02-no-completion` | VM の中で直に、確実の欄だけ（上限 10 分） | `NotificationOperationTests` の 2 件 | **2 件とも落ちた**（`the main thread did not get there`、release と完了が 0） |
| `03-error-number` | 同じ | `ShareTests.testTheTableOfErrors` | **落ちた**（`("19") is not equal to ("6") - 1410`） |
| `04-cancel-not-to-library` | 同じ | `DialogReceiverTests` の 3 件 | **3 件とも落ちた** |
| `05-no-wrong-thread` | 同じ | `NotificationInstallTests.testOffTheMainThreadItReturnsWrongThreadAtOnceAndChangesNothing`、`HostlessProcessTests.testInstallOffTheMainThreadIsWrongThread` | **2 件とも crash で落ちた**（`Crash: MacLibraryCApiTestHost` と `Crash: xctest`。xcodebuild は `Restarting after unexpected exit` で続けた） |
| `06-null-reader-zero` | 同じ | `DialogEntryTests.testNullAndAnotherHandle` | **落ちた**（`("0") is not equal to ("-1")`） |

- **02〜06 の流し方**: ランナーの `--capi` は `-only-testing` を取らないので、VM の中で Xcode 26.6 を使い、`build-for-testing -scheme MacLibraryCApi`（ad-hoc）の後に `test-without-building` を流した。`TEST_RUNNER_NTK_HOST=vm`、`-only-testing` で確実の欄だけ、上限 600 秒。
- **対照**: 変異の無い木で同じ 11 件を同じ流し方で流し、すべて通った。
- **まとめ**: 6 つの変異のどれでも、確実の欄の試験が落ちた。試験の穴は見つからなかった。

#### 片づけと気づき

- 両方の VM で、回のフォルダー、失敗の結果の束、smoke と変異の作業の場所、smoke と変異の crash の記録を消した。
- 前の回で消したはずの VM の中の物（15 の `~/ntk-cp1`・`~/ntk-tools`、26 の `~/ntk-tools`）が残っていた。消した直後に `tart stop` で止めたため、消した分がディスクに書かれていなかったと読む。今回は `sync` の後に止めた。
- VM は 2 台とも止めた。

### 3 回目: CD1 の直しの後の `--capi-ui --baseline`（2026-12-01、木は `19a412fe` の worktree。26 → 15）

| VM | 結果 | 基準 |
|---|---|---|
| 26 | 29 件すべて通った（27 件、除外 0、xcodebuild 12 回） | 取り直して保存した。`30a6a18c` の基準は `test_mac.capi-ui.baseline.vm26-26.6.2.2026-11-30.json` に改名して残った（HEAD の物と byte で同じ）。前の基準との差は changed 0、added 0、removed 0 |
| 15 | 28 件すべて通った（26 件、除外は CH1 の 1 件、xcodebuild 12 回） | 新しく保存した（`test_mac.capi-ui.baseline.vm-15.8.3.json`） |

- 3 つのファイルを作業の木の `scripts/` に写した。
- **CD1**: 両方の VM で、1 回目に通った。試験は抑止の値が 1 の行（`suppression=1`）を期待していて、それと一致した（26 は 7.7 秒、15 は 7.3 秒）。流し直しは要らなかった。
- **回の時間**: 回の id の時刻から、ログが終わった時刻までで比べた。

  | VM | 前（`30a6a18c`） | 今回 | 延び |
  |---|---|---|---|
  | 26 | 6 分 09 秒 | 6 分 51 秒 | 約 42 秒 |
  | 15 | 6 分 05 秒と 6 分 02 秒（どちらも CD1 で落ちた回） | 6 分 06 秒 | ほぼ同じ |

  - 26 の試験の秒の和は、263.8 秒から 274.6 秒になった（+10.8 秒）。延びが大きかったのは次の 6 件:

    | 試験 | 延び |
    |---|---|
    | CD7 | +2.4 秒 |
    | CP1 | +1.5 秒 |
    | CH1 | +1.4 秒 |
    | CD2 | +1.0 秒 |
    | CD1 | +0.9 秒 |
    | CD5 | +0.7 秒 |

  - 回の時間の残りの延びは、xcodebuild の呼び出しやランナーの準備の時間の揺れと読む。
- **`waitSettled` の `NTK-STEP`**: 26 の Liquid Glass のボタンを含め、出なかった。
- **片づけ**: VM の回のフォルダーと失敗の結果の束は空。Problem Reporter も開いていない。`sync` の後に VM を 2 台とも止め、worktree を消した。

## 15. 2b を閉じる（2026-12-01）

照らしたもの: 企画（`plans/2026-11-22-macos-c-abi-plan.md`）の 2a・2b の行と 7.3、DoD（`plans/2026-11-22-macos-c-abi-dod.md`）の段階 2、第 2 部の 13 章の完了の条件と 15 章、この記録、`reviews/` の 11-30 の記録。DoD の段階 2 の行はこの照らしで書き換えた（済みは `[x]`、済まない行は理由と行き先）。

### 15.1 済んだこと

**第 2 部 13 章の完了の条件**

| ID | 状態 | 根拠 |
|---|---|---|
| TM-1 | 済み | `e75e49c1`、MP2-13 の決め直し `d916e946`（「TM-1」、第 2 部 17.2） |
| TB-0 | 済み | `d74c9469`・`fb42bfeb`。両 VM の `MacLibraryTests` 511 件（「TB-0 の VM」）。`reviews/...-unit-audit-review-v6.md` |
| TB-0b | 済み | `921551dc`・`eb848d00`（12.1・12.5）。`reviews/...-unit-audit-review-v8.md`。`MacLibraryTests` の全件は最後の基準の回で通った（下） |
| TA-1・TA-2 | 済み | `9997ff97`・`e0ff4ebb`・`48ed796a`（2 章）。`reviews/...-stage2a-review.md` |
| TB-1 | 済み | `93d4f4cc`（3 章） |
| TB-2 | 済み | `cd28703e`・`8e4ed978`・`cd07efd0`（4 章、「TB-4 の VM」の `RegistryTests` 38 件）。`reviews/...-unit-audit-review-v7.md` |
| TB-3〜TB-5 | 済み | `2e6e7d4d`・`8565a7b6`・`c60e8e19`、レビューの直し `b0a5ad76`（5・6・8・14 章）。`reviews/2026-11-30-macos-c-abi-stage2b-tb345-tb9-review.md`（v2 で A・B・C 0） |
| TB-6 | 済み | `d79ba3e9`・`cc66887b`・`1253e7e3`、CP1 `9de385d4`、CC1 `70120aaf`（9・12.6・12.7 章）。`reviews/...-unit-audit-review-v9.md`・`-v10.md` |
| TB-7 | 済み | `81d8f9fb`・`a59d4ac1`・`c69ba72d`（10・12.7 章） |
| TB-8 | 済み | `fa9e0e71`（11 章）。`ThreadContractTests` を含む `--capi` の全件が両 VM で通った（下） |
| TB-9 | 済み（dist の組み直しを除く。15.2 の 1） | `39e080df`・`67e5be6c`・`0c9b8d90`、レビューの直し `8d16a089`・`30a6a18c`・`6df46382`・`d2a2b41e`（13 章）。`reviews/2026-11-30-macos-c-abi-stage2b-tb345-tb9-review.md` |
| TC-1 | 済み（2026-12-05） | 2c の申し送り。2026-12-01 に利用者の指示で依頼し、12-05 に向こうから完了の報告（「ヘッダーの説明の書き足し」の節） |

**最後の回（「2b の最後の全件と基準」の 2 回目・3 回目）**

| もの | 結果 |
|---|---|
| サンプルと `MacLibrary` の全件と基準（`6474110c`、`b624eed0`） | 26 は 665 件、15 は 662 件すべて通った。11-29 の基準との changed 0、added 197、意図して消した 10 件は許しの表（`6474110c`）。基準を取り直した |
| `--capi`（`30a6a18c`、両 VM、通常・ASan・TSan・Rosetta の x86_64） | 4 つの型とも 309 件すべて通った。sanitizer の報告・`NTK-LATE-CALLBACK`・`AFTER-RELEASE` は 0 |
| C ABI の XCTest の変異（26、6 つ） | どれも確実の欄の試験が落ちた。対照の木では同じ 11 件が通った |
| `--capi-ui` と基準（`19a412fe`、`7f783ed9`） | 26 は 29 件、15 は 28 件（CH1 は 26 だけ）すべて通り、両 VM の基準を初めて取った |
| smoke（`6474110c`、`dist/1.15.0`） | 両 VM で、26.6 と 26.3 で組んだ物とも 19 項目すべて PASS（`hardened` は Library Validation で拒まれるのが期待どおり） |
| 照合（この Mac、2026-12-01 に取り直した） | `check_mac_dist.py 1.15.0` は 20 項目すべて OK、`check_c_abi_contract_mac.py --require-compile --require-complete --library`（dist の capi）は FAIL 0（`logs` は 28 ファイル・452 値、`objc` も OK。`a4564cf3`）、`test_check_mac_dist` は 67 件 OK |

**第 2 部 15 章**

| 項目 | 状態 |
|---|---|
| 15.1 43 の操作と 10 章、11 章の写し | 済み（`--require-complete`、`--capi` の 11 章の表の試験） |
| 15.2 12.1・12.2 が両 VM で通る | 済み（上の表） |
| 15.2 12.3 の照合と自己テスト | 済み |
| 15.2 エラー・警告 0 | 済み。例外は 2 つ: TSan の試験の host の `duplicate -rpath`（4.3）と、dist のビルドの `appintentsmetadataprocessor` の「Metadata extraction skipped」2 件（コンパイラーの警告ではないので「警告 0」の例外とした。親の決め、2026-12-01） |
| 15.3 `check_mac_dist.py` が最後の dist で通る、smoke が 26.6・26.3・arm64・x86_64 で通る | `dist/1.15.0` では済み。最後の dist にするには組み直しが要る（15.2 の 1） |
| 15.3 C ABI の Doxygen が付録 A の宣言から作れる | 未・2b の外。ヘッダーに Doxygen はある（3.1・9.12・10.5）。生成と `publish_docs.sh` は段階 4 |

**企画の 2b の行のほかのもの**: ビルドのスクリプトの capi・`include/`・symlink・署名（D-18）・Xcode（D-16）・版の書き換えの範囲（13.2）、`dist/1.15.0`（全 OS をそろえた。13.1）、`unity-native-plugin` の 4 つ（13.6）、リリースのワークフローに `check_mac_dist.py`（`cff294ec`）は済み。

### 15.2 2b の外に残るもの・利用者に尋ねる事項

1. **dist の組み直し（済み）**: `b0a5ad76` の前に組んだ `dist/1.15.0/mac` は、2026-12-01 に `7f783ed9` の木で組み直した（13.14）。`check_mac_dist.py` は 20 項目すべて OK、`--library` は 104 の記号で FAIL 0、capi の `strings` に `b0a5ad76` の状態の名前がある。smoke は 26.6・26.3 で組んで 55 項目 PASS、両 VM の `run` も 19 項目すべて PASS（「2b の最後の全件と基準」の 4 回目）
2. **2c（`unity-native-plugin` への依頼、TC-1）**: 利用者の指示で行わない。依頼も、dist の名前（`dist/1.15.0/mac` の `mac-native-toolkit-2.0.0`・`-capi-2.0.0`）の知らせも送っていない。企画では 2c の成功がリリースの条件 → **その後**: 2026-12-01 に利用者の指示で依頼を送り、12-05 に完了の報告を受けた（「ヘッダーの説明の書き足し」の節、DoD の C ABI の最後の 2 行）
3. **段階 3・段階 4・リリース**: 段階 3 は `UnityMacPlugin` の削除。段階 4 はマニュアルの macOS の C ABI の節（3 言語）、2.0.0 の移行ガイド、C ABI の Doxygen と DocC（`check_android_dist.py 1.15.0` の `manual` の FAIL と、`check_manual_c_examples_mac.py` の SKIP もここで解ける）、確かめていない範囲（15.0〜15.8.2）と macOS 27 の記述。リリースはその後
4. **dist の組んだ人のパス（13.9）**: `dist/1.15.0` に写した Android の prefab の `libntk.so`（4 件）と Windows の `.lib`・`.dll`・nupkg の中身（5 件）に組んだ人のパスがある。`dist/1.12.0`〜`1.14.0` と同じ物。その OS のツールで組み直さないと消えない。組み直しと照合器（`check_android_dist.py`・`check_windows_dist.py`）への照らしの追加を一緒にするのを推奨。`dist/1.14.0` 以前（iOS の `*.abi.json` を含む）の扱いも尋ねる → **利用者が決めた（2026-12-01）**: 既にある dist（1.0.0〜1.14.0）はそのまま残す（組んだ Mac のパスは、名前が bundle id などで公開されていることもあり、残しても大きな問題は無いとした）。`dist/1.15.0` の Android・Windows は 1.14.0 の写しのまま置く（組み直さない）。mac は組み直して 0 件、iOS の写しは `*.abi.json` を消して 0 件、これから組む iOS・mac はビルドのスクリプトが `*.abi.json` を出さない
5. **同じ Team の署名の正の例（13.8 の 1、TB-9 のレビューの B-4）**: 鍵束と証明書を使うので確かめていない。DoD の「確かめないと決めたもの」に足すか、利用者の許可を得てホストで 1 回だけ Apple Development の証明書で署名し直して VM で `run` するかを尋ねる（確かめるなら Team ID は記録に書かない） → **済み（2026-12-01）**: 利用者が許し、証明書を作り直してもらって、写しを 1 回だけ署名し直した。両 VM で `hardened-team` が PASS（13.15）
6. **panel・Share の人の手での通し（13.7 の 4、決定 8.6）**: リリースの前に回した。VM の中で `NTK_HOST=vm bash run_mac_capi_smoke.sh panel-share` を流し、合成のファイルを選んでピッカーを閉じる。VM を computer use で見るなら、この Mac の画面が写るので利用者の許可を得る
7. **`unity-native-plugin` の 4 つ（13.6）**: 向こうの `feature/UNT-15` の `cbdf82c`・`3a337d8` にだけ入っていて、向こうの既定のブランチには無い。企画の「dist を置く前に済んでいる」をこれで満たすとしてよいかを尋ねる。2c をしないので、こちらからは頼まない → **利用者の決め（2026-12-01、見直し）: 4 つは向こうの `feature/UNT-15` の上で 2c と一緒に向こうの main に入る（向こうの利用者の決定）。順番は iOS の 1.14.0 と同じく、2c が済んで向こうから合図が来たら、こちらの main とタグ `1.15.0` を先に入れ、すぐに向こうが続く（向こうのリリースの照合は `VERSION.txt` の版のタグが要る）。その間に向こうの main が `dist/1.15.0` を拾うのは隣に並べて組む開発の場合だけで、mac はエラーを出して 1.3.0 のまま進む（向こうの説明）**。2c の依頼は 2026-12-01 に利用者の指示で送った
8. **`dist/1.15.0/` は未コミット**（コミットは親が行う）。コミットすると mac の 2 つのバイナリは実行の bit つき（100755）で入る。`dist/1.14.0/mac` は 100644 で、`unity-native-plugin` 側が違いに気づいていた（README の「次にすること」の 2 の最後。「2b で dist を作るときに扱いを決める」）。扱いはまだ決めていない → **親が決めた**: mac のバイナリのモードはビルドの出力のまま 100755（`unity-native-plugin` 側と揃う。13.14）。4 が決まったので `dist/1.15.0/` をコミットした
9. **DoD の段階 1 の行のうち 2b の分が済んだもの**（行の書き換えは 1b の分と合わせて親が決める）: `swiftinterface` を 26.3 で読む（13.4 の `interface` が `dist/1.15.0` で PASS。`MacLibrary` は dist の後に変わっていない）、ログに秘密の値が出ない（C の受け口は `a4564cf3` の `logs`）、bundle の無いプロセス（`HostlessProcessTests`）、前の delegate への転送とコールドスタート（CN4・CC1）、Dialog の間の配送（2b の後の C の入口。`DialogReceiverTests`・`ThreadContractTests`・CD4〜CD6）。「0e〜0g と 1b の前後で、サンプルの UI テストの結果が変わらない」も、11-29（1b の前）の基準と最後の基準の差が changed 0 だった

### 15.3 段階 3 への申し送り

- **CD1 の直しの Codex の B 2 件**（`19a412fe` に対して。A 0・B 2・C 0。全文は scratchpad の `review/cd1-codex-v1.md`）:
  - B-1: `CApiApp.waitSettled` が、アラートでは押す要素でなくアラート全体の画像を読む（パネルの項目・OK・Cancel と Copy は押す要素だけ）。押す要素を取ってから、その要素で待つ形に直す
  - B-2: 5 秒の期限の後に読み終わった画像が前と一致しても成功になる（一致の判定が期限の確かめより先）。読み終わった後、成功にする前に単調な時計で期限を確かめる（11-29 の settle のレビュー v1 と同じ扱い）
  - どちらも、偽の成功や私物に触れる道は見つかっていない。直したら `CAPI_TRUSTED_FILES` を固定し直し、`--capi-ui` を流す
- **README の macOS のビルドの例**（`README.md`・`README.ja.md`・`README.ko.md` の `-m UnityMacPlugin -v 1.1.0`。0e から動かない）: ブリッジの記述と一緒に直す（13.8 の 2）
- **`build_ios_library_xcframework.sh` の守りの扱い**: 出力の物理パスの守り（`30a6a18c`）と `*.abi.json` を出力から消す処理（`67e5be6c`）は自己テストだけで、本物の iOS のビルドでは流していない。`dist/1.15.0/ios` は `dist/1.14.0` の写しから `*.abi.json` を手で消した物（13.9）。次に iOS を組むときに確かめる
- **dist の Android・Windows の組み直し**: 15.2 の 4。組み直すと決めたら、照合器に組んだ人のパスの照らしを足す
- **panel・Share の通し**: 15.2 の 6（リリースの前）
- **同じ Team の署名**: 15.2 の 5（利用者の答え待ち） → 済んだ（2026-12-01、13.15）
- **`unity-native-plugin` の 4 つは向こうの feature ブランチだけにある**: 15.2 の 7。2c は利用者の指示で行わない → その後 2c は済み（2026-12-05）。4 つは決めた順番どおり、こちらのタグの後に向こうの main に入る（「段階 4 とリリースの前の確かめ」）

### 4 回目（組み直した dist の smoke。2026-12-01）

- **組んだ物**: Clipboard の受け手の直し（`b0a5ad76`）の後の HEAD で組み直した `dist/1.15.0/mac`（`check_mac_dist.py` 20 項目 OK）に対して、親が組んだ smoke を使った。26.6 で組んだ物と 26.3 で組んだ物の 2 つで、どちらも `build` は 55 項目 PASS。
- **流し方**: VM に `tar` で渡し、HEAD（`7f783ed9`）の `run_mac_capi_smoke.sh` で `NTK_HOST=vm bash run_mac_capi_smoke.sh run --work <作業の場所>`（`--arch both`。arm64 と Rosetta の x86_64）を流した。

| VM | 26.6 で組んだ物 | 26.3 で組んだ物 |
|---|---|---|
| 26（26.6.2） | 19 項目すべて PASS | 19 項目すべて PASS |
| 15（15.8.3） | 19 項目すべて PASS | 19 項目すべて PASS |

- **19 項目の内訳**:
  - 始めの「the app's gate refuses without NTK_HOST」
  - `plain`・`hardened-dlv`・`sandbox`・`sandbox-hardened-dlv` の、arch ごとの「loads」と「steps」（16 steps）
  - 最後の、`hardened` が Library Validation で拒まれること（arm64・x86_64 とも status 134）
- `ENV` は出なかった。
- **片づけ**:
  - smoke を始めた時刻より後に起動した Problem Reporter（smoke が起こした物）だけを閉じた。26・15 とも 1 つずつ。始める前は、どちらの VM にも Problem Reporter と smoke の crash の記録は無かった。
  - smoke の crash の記録（26・15 とも 4 つずつ）と作業の場所を消した。
  - `sync` の後に VM を 2 台とも止めた。

## 16. iOS と同じ名前の宣言を揃える（2026-12-01）

利用者の決め。macOS の C ABI の公開の宣言のうち、iOS の C ABI と同じ名前なのに値・型・意味が違うものを iOS に合わせた（AP-5「同じ名前は同じ意味」、MP2-24「同じ名前は OS で同じ型」。リリースの前で main に入っていない）。木は HEAD `774fd45e` の作業ツリー。この Mac ではテストを流していない（ビルド・照合・Python の自己テストだけ）。`mac/MacLibrary/` と `dist/` には触れていない。設計は第 2 部 17.5（表）・16 章・12.3・6.1〜6.4・MP2-21・付録 A と第 1 部 1.4。

### 16.1 探し方

- 親が両 OS のヘッダーで確かめた 4 つ（trigger の値、4 つの typedef の符号、`ntk_dialog_button`、`ntk_dialog_result_button`）のほかを、`c_abi_contract_common.declarations` で macOS・iOS・Android・Windows の公開ヘッダーを読み、同じ名前の宣言の種類・値・typedef・関数の宣言を総当たりで比べた。列挙は、同じ接頭辞の列挙の同じ値の名前も比べた
- 同じ名前で宣言の文字が同じ関数は、iOS と macOS のヘッダーの説明（Doxygen）を並べて読み、意味の違いを探した
- 設計書（第 2 部の本文と付録 A、第 1 部）の値・名前の記述も、直した名前と値で探し直した

### 16.2 見つけたものと扱い

| # | 見つけたもの | 扱い |
|---|---|---|
| 1 | `NTK_NOTIFICATION_TRIGGER_*` の値（親の 1） | iOS の値（`TIME_INTERVAL` 0・`CALENDAR` 1）。`IMMEDIATE` は iOS の `LOCATION`（2）と重ならない 3 |
| 2 | 4 つの typedef が `uint32_t`（親の 2） | `int32_t`。macOS だけの列挙 8 つも同じ規則で `int32_t`（ビットの組は `uint32_t` のまま）。0 が値になる読み取りの `NULL`（`UINT32_MAX` だった 2 つ）は -1 |
| 3 | `ntk_dialog_button`（親の 3） | `ntk_dialog_alert_button` |
| 4 | `ntk_dialog_result_button`（親の 4） | `ntk_dialog_result_button_index` |
| 5 | `ntk_clipboard_content`: macOS は構造体、Android は読んだ内容の不透明なハンドル | `ntk_clipboard_write_content`（iOS の書き込みの内容と同じ名前） |
| 6 | `NTK_CLIPBOARD_PATTERN_*`: 同じ `ntk_clipboard_patterns` で、名前（`LINKS`/`LINK` など）と順が違い、1<<4 が iOS は電子メール、macOS は電話番号 | iOS の 11 の名前とビットに合わせた |
| 7 | `NTK_NOTIFICATION_STATUS_UNSUPPORTED` = 4: iOS の同じ型で 4 は `EPHEMERAL` | 6（iOS の 0〜5 と重ならない） |
| 8 | `NTK_DIALOG_ANSWER_OPEN_PANEL` = 1: Android の `NTK_DIALOG_ANSWER_*` で 1 は `DISMISSED` | `OPEN_PANEL` 2・`SAVE_PANEL` 3（`BUTTON` 0 は同じ名前で同じ意味） |
| 9 | `ntk_clipboard_snapshot_type_count`・`_type_at`: macOS は項目ごと（`item` を取る）、iOS は最初の項目（`item` を取らない） | iOS の項目ごとの名前 `ntk_clipboard_snapshot_item_type_count`・`_item_type_at` に。`ntk_clipboard_read_result_type_*` も iOS の `_item_type_*` に揃えた |
| 10 | `ntk_notification_interaction_is_launch`・`ntk_share_result_completed` が `int`（iOS は `int32_t`） | `int32_t`。macOS だけの真偽値（`_suppression_checked`、2 つの `_bool_fn` の値）も `int32_t` |
| 11 | 第 1 部 1.4 の `ntk_notification_error_t` | `ntk_notification_error` |
| 12 | 同じ名前で引数・欄が違う関数・コールバック・構造体（iOS と 12 の関数、2 つのコールバック、7 つの構造体） | 直さない。設計（v2 の Claude C-1、Android の AP-5・RP-5）どおり OS ごとに宣言する物で、第 2 部 16 章の表に書いた |
| 13 | 同じ名前・同じ宣言で振る舞いの約束が違うもの: `_list_date_millis_at` の予約の値、`_content_set_badge` の -1、`_remove_category_async` の `""`、`_update_async` の id、`_user_info_json` の中身、`cancel_load` の取り消す相手、`check_foreground_change_async` | 最初は直さず親に尋ねた。親の決め（揃える）で 16.8 のとおり直した |
| 14 | Android・Windows との違い（`ntk_notification_content_create`・`_open_settings_async`・`ntk_clipboard_change_fn` の引数、`_interaction_notification_id` の戻り値、Windows のエラーの番号） | 直さない。iOS と Android（または Windows）が既に違い、macOS は iOS と同じ |

### 16.3 照合（`cross`）

- `c_abi_contract_common.shared_name_problems` と、`check_c_abi_contract_ios.py` の `check_shared_names`・表の `CROSS_OS`（iOS は `None`、macOS は iOS・Android・Windows の公開ヘッダー）を足した。照らすのは、同じ名前の宣言の種類、定数の値、typedef の型、関数とコールバックの戻り値の型、同じ接頭辞の列挙の同じ値の名前。他の OS どうしが違うところは、iOS・Android・Windows の順で最初に宣言する OS に従う。違ってよい名前の表は作っていない
- 関数の引数と構造体の欄は照らしていない（12 の物が OS ごとの宣言のため。照らすと iOS とだけで 12 の関数と 2 つのコールバックが落ちる）
- 直す前の木では 24 件で落ちた（親の 4 つと 5〜8・10。9 は引数の違いなので照らしに当たらず、説明を読み比べて見つけた）。直した後は 588 件の比べで通る
- 自己テストに変異の試験 8 つ（13 の壊し方: 値、同じ値の別の名前（trigger・status・answer）、ビットの入れ替え、typedef、構造体と typedef・ハンドル、戻り値、iOS に従わない Windows のエラーの番号、他の OS のヘッダーが無い・読めない）と、小さなヘッダーの読み取りの試験 2 件を足した

### 16.4 実装と試験の直し

- 受け口: 改名した型と関数（`@c @implementation` の宣言）、`ClipboardMapping.patternBits` を iOS のビットの順に、`_change_scope_kind`・`_answer_kind` の `NULL` を -1 に。trigger の読み方は変えていない（0 は `TIME_INTERVAL` として秒数 0 で断られ、`NULL` は `IMMEDIATE`）
- C ABI の試験: 0 で埋めた trigger が show・update・schedule の入口で `INVALID_PARAMETER`、`IMMEDIATE` が 3、種類 2・4・-1 は断る、`UNSUPPORTED` が 6、answer の値 0・2・3、int32 の読み取りの `NULL`（-1 と 0）、パターンのビットが iOS の名前と順。結果の文字の `kind=` を 2・3 に。`StructLayoutTests`・`ThreadContractTests`（104 関数の表）の名前
- UI テストのアプリ（`DialogRows`・`NotificationRows`）と UI テスト（`DialogCApiUITests` の `kind=2`・`kind=3`。固定の Support のファイルには触れていない）、smoke（`Smoke.c` の名前と `kind %d`）

### 16.5 結果（この Mac。テストは流していない）

| 確かめ | 結果 |
|---|---|
| `check_c_abi_contract_mac.py --require-compile --require-complete` | FAIL 0（`cross` は 588 件の比べ。`symbols` は SKIP） |
| 同じ照合に scratchpad に組んだ capi を `--library` で | `symbols` OK（104、2 つの arch） |
| iOS・Android・Windows の照合 | 出力が直す前と同じ（`diff` で差 0） |
| 照合の自己テスト（4 つの OS。`python3 -I -B -m unittest`） | 509 件 OK（macOS は 113 件） |
| `test_check_manual_c_examples_mac`・`test_run_mac_capi_smoke`・`test_check_design_consistency` | OK |
| `test_check_mac_dist` | `dist/1.15.0/mac`（直す前の物）を素材にすると 46 件落ちる（記号と headers の違いだけ）。scratchpad に組んだ物を `NTK_MAC_DIST` で渡すと 67 件 OK。`dist/` の組み直しは親が別に頼む |
| Xcode 26.6 の build-for-testing（`MacLibraryCApi`。arm64・ASan・TSan・x86_64） | 4 つともエラー 0、警告 0（TSan の試験の host の `duplicate -rpath` 1 件は認めた例外。`appintentsmetadataprocessor` の行は 15.1 の例外） |
| UI のスキーム（`MacLibraryCApiUITestApp`）の build-for-testing | エラー 0、警告 0 |
| Release の build（`MacLibraryCApi`） | エラー 0、警告 0 |
| scratchpad への配布物（`build_mac_library_xcframework.sh --keep-project-versions --output-dir`）と `check_mac_dist.py --dist` | 組めた。20 項目 OK |
| `run_mac_capi_smoke.sh build`（上の配布物、26.6） | 55 項目 PASS、FAIL 0 |

### 16.6 VM で流すもの

- `MacLibraryCApiTests`（通常・ASan・TSan、arm64。x86_64 は Rosetta のある 15 で）と `MacLibraryCApiHostlessTests` を 15 と 26 の VM で全件。特に `NotificationInputTests`・`NotificationOperationTests`・`DialogEntryTests`・`DialogReceiverTests`・`ClipboardEntryTests`・`ClipboardPasteboardTests`・`ThreadContractTests`・`StructLayoutTests`・`ShareTests`
- `--capi-ui`（15 と 26）。`DialogCApiUITests` の開く・保存のパネルの `kind=` が変わった。基準の名前は変わらない
- 組み直した `dist` で `check_mac_dist.py`（`--library` を含む）と smoke の `build`（26.6・26.3）と両 VM の `run`（arm64・x86_64）

### 16.7 作業の前からあった変更

作業を始めたとき作業ツリーにあった `xcuserdata` の 3 つ、2 つの UI テストのアプリの `.xcscheme`、`MacLibraryExample` の `project.pbxproj` は、22:38:10 に一斉に HEAD と同じ内容に戻っていた（この作業の最初の編集とビルドより前。この作業では触れていない）。`android/.idea` には触れていない。

### 16.8 振る舞いの約束を揃える（2026-12-01、親の決め。`81e5a057` の後）

親の決め: 同じ名前の関数で振る舞いの約束だけが違った 7 項目も iOS に揃える（AP-5）。関数の引数は照合で照らさない（理由を照合の説明に 1 行書いた）。受け口の中だけで直し、`mac/MacLibrary/` は変えていない。設計は第 2 部 17.6・16 章・6.3・17.3・付録 A。

| 関数 | 直したこと | 試験 |
|---|---|---|
| `ntk_notification_list_date_millis_at` | 予約・範囲外・`NULL`・`int64_t` に入らない日時は 0、1970 年より前は負（前は -1） | `NotificationOperationTests` の一覧の 3 つ、`HostlessProcessTests` |
| `ntk_notification_content_set_badge` | -1 は「設定しない」（前の値を取り消す）、-2 以下は `INVALID_PARAMETER` | `NotificationContentBuilderTests.testMinusOneIsABadgeNotSet` ほか |
| `ntk_notification_remove_category_async` | `""` はライブラリに渡さず完了で `NONE` | `testRemovingTheEmptyCategoryIsNone`（入口の拒否の表から外した） |
| `ntk_notification_update_async` | content の id を `identifier` にして `MacLibrary` の `update` に渡す（`identifier` の通知を置き換える） | `testTheUpdateGivesTheContentItsIdentifier`、事前の確かめの表の `update old old immediate` |
| `ntk_notification_interaction_user_info_json` | 説明だけ（同じ意味。macOS のライブラリは文字列の値だけを書く） | - |
| `ntk_clipboard_check_foreground_change_async` | 説明を実際の意味に直した。**揃えられない**: 最初の確かめは macOS 1・iOS 0（`MacLibrary` の `ClipboardChangeTracker` が決める。変化の監視と共有で、受け口から「最初」を見分けられない） | - |
| `ntk_clipboard_cancel_load` | **揃えられない**: iOS が取り消す `load_item_async` は macOS に無い | - |

結果（この Mac。テストは流していない）: `check_c_abi_contract_mac.py --require-compile --require-complete`（scratchpad の capi を `--library` で渡して）は FAIL 0。iOS・Android・Windows の照合の出力は直す前と同じ。照合の自己テストは 509 件 OK。Xcode 26.6 の build-for-testing（arm64・ASan・TSan・x86_64）、UI のスキーム、Release はエラー 0・警告 0（TSan の `duplicate -rpath` 1 件は認めた例外）。scratchpad に組み直した配布物は `check_mac_dist.py --dist` で 20 項目 OK、smoke の `build` は 55 項目 PASS。VM では 16.6 のものに加え、`NotificationContentBuilderTests`・`NotificationOperationTests`・`HostlessProcessTests` の新しい試験を流す。

### 16.9 `cancel_load` の改名と段階 3 への申し送り（2026-12-01、親の決め。`5025579f` の後）

- `ntk_clipboard_cancel_load` を `ntk_clipboard_cancel_detection` に改名した（iOS の同じ名前は `load_item_async` の読み込みを取り消し、macOS は検出を取り消す。AP-5）。名前は他の OS の `ntk_<機能>_cancel_<相手>` に倣った。宣言と振る舞いは変えていない。ヘッダー・受け口・`ClipboardListenerTests`・`ThreadContractTests`（104 関数の表）・`test_check_manual_c_examples_mac.py` の素材・第 2 部（8.1、5 章の表、16 章、17.6、付録 A）。smoke と番号の表は名前を持たないので変わらない
- **段階 3 への申し送り**: `ntk_clipboard_check_foreground_change_async` の scope の最初の確かめは macOS 1・iOS 0（`MacLibrary` の `ClipboardChangeTracker.hasChanged` の決め。変化の監視と共有）。揃えるには `MacLibrary` を変える（監査表の取り直しが要る）ので、今は第 2 部 16 章の違いに残す

### 16.10 Codex のレビュー v1 の直し（2026-12-01、`5b6b43ff` の後。親の判定: A-1 は致命的でない、直して閉じる）

- **A-1（通知の入力の約束の違い）**: `ntk_notification_content_set_category(content, "")` を、iOS と同じく category を外して `NONE` にした（試験 `testTheEmptyCategoryTakesItOff`）。`MacLibrary` が持つ入力の制限（題の空と長さ、id の文字種と長さ、本文の長さ、category の id の 65 文字以上、`remove_category_async` の 65 文字以上）は揃えずに残し、第 2 部 16 章の新しい節「同じ名前で同じ意味だが、入力の制限が OS で違うもの」の表（macOS と iOS の値）・公開ヘッダーの Doxygen・17.6 に書いた。16 章の「揃えた」の言い切りはこの節を指す形に直した。今ある拒否の試験には「macOS の制限として残す」の注を付けた
- **B-1（照合の穴）**: `check_shared_names` が OS ごとの必須の公開ヘッダーの一覧（表の `CROSS_OS` の 3 つ目。iOS 5、Android 6、Windows 4）を持ち、1 つでも欠ける・読めなければ `cross` が落ちる。自己テストに Windows の `Dialog.h` だけ・iOS の `Share.h` だけを欠けさせる壊し方を足した

### 16.11 共有の VM の排他（2026-12-01、親の依頼。unity-native-plugin からの連絡）

unity-native-plugin も 2 台の VM（`ntk-macos-15-new`・`ntk-macos-26`）を自分の実行役（`verify_unity_mac.sh`）で使い始める。`test_mac.sh` は `tart ip` で乗り、VM の xcodebuild を `pkill -x` で止め、自分のアプリ以外の通知の記録を消すので、両方が同時に乗ると互いを壊す。そこで、この Mac に共有の排他を 1 つ置いた。英語の同じ仕様が `scripts/README.md` の「The lock of the shared VMs」にある（向こうへはそれを送る）。

| 項目 | 決まり |
|---|---|
| 名前と置き場所 | `~/.tart/ntk-vm.lock`（`~` はアカウントのホーム（`pwd`）。`$HOME` ではない）。最初に持つ側が `0600` で作る（フォルダーは `0700`） |
| 排他 | そのファイルへの `flock(2)` の `LOCK_EX \| LOCK_NB`。VM を使う間ずっと、1 つのプロセスが持つ。macOS に `flock(1)` は無いが、Python の `fcntl.flock` と Perl の `flock` は `flock(2)` |
| 中身 | 排他を持った後に持ち主が書く、JSON の 1 行: `{"pid": 123, "repo": "native-toolkit", "runId": "20261201T140000Z-a1b2c3", "started": "2026-12-01T14:00:00Z", "version": 1}`。`repo` は名前（`[A-Za-z0-9._-]{1,64}`）でパスではない。`runId` は `[A-Za-z0-9._:-]{1,80}`、`started` は UTC。手放すときに空にする |
| 誰が持つか | `flock` だけで決まる。中身は、断られた側に持ち主を見せるためだけで、判断には使わない |
| 古い持ち主 | 生じない: 持つプロセスがどう終わっても（exit・シグナル・`kill -9`）カーネルが `flock` を外す。`-9` で死んだ持ち主の中身は残るが意味が無く、次の持ち主が上書きする |
| 断られたら | VM を起こさず・乗らず・止めず、持ち主（中身）を出して止まる |
| 持つ範囲 | 最初の `tart`・`ssh` の前から、VM の後始末（finish）の後まで（`--capi`・`--capi-ui`・単体・UI・基準、この Mac の回も VM で列挙するので含む）。どう終わっても EXIT の trap で手放す |

持ち方（シェル。bash 3.2 でよい）: `scripts/mac/ntk_vm_lock.py`（Python 3 の標準ライブラリだけ。そのまま写してよい）を裏で起こす。

1. `python3 -I -B ntk_vm_lock.py hold --repo <名前> --run-id <id> --pid $$ --answer <file> --stop <file> &`
2. 答えのファイルが中身を持つまで待つ（期限つき）。`held` なら進む。`busy` なら `wait` して止まる（持ち主は補助が stderr に出す。終了コード 75）
3. EXIT の trap で、VM の後始末の後に停止のファイルを作り、`wait` する（PID の番号にシグナルを送らない。`test_mac.sh` はこの Mac で番号にシグナルを送らない決まりがある）
4. trap が走らずにシェルが死んでも、補助は `--pid` のプロセスが消えたこと（または親が変わったこと）に 0.5 秒以内に気づいて手放す。補助が死ねばカーネルが外す

ほかの口: `status`（`free` で 0、持ち主の中身で 75）、Python の `with ntk_vm_lock.held("unity-native-plugin", run_id): ...`（持てなければ `ntk_vm_lock.Busy`、`.owner` が中身）。Python が無ければ Perl の `flock($fh, LOCK_EX | LOCK_NB)` を回の間ずっと開いたまま持てば同じ排他（同じ中身を書く）。`--lock <file>` は自己テストのためだけ。

`test_mac.sh` の変更: `vm_lock_take`（`main` で、選択肢の確かめと EXIT の trap の後、どの道（`run_vm_capi`・`run_vm`・`run_mac`）より前）と `vm_lock_release`（`on_exit` で VM の finish の後、私的なフォルダーを消す前）。自己テスト `scripts/mac/tests/test_ntk_vm_lock.py`（9 件）: 持てたら進む、持てなければ止まって持ち主を出す、古い持ち主（`-9` で死んだ持ち主・手で書いた中身）は取り上げる、異常で終わっても手放す（`set -e` の失敗で trap、`kill -9 $$` で trap なし）、`test_mac.sh` の中の順（trap の後・どの道より前に持ち、finish の後に手放す）。どれも一時フォルダーの排他で、本物の `~/.tart/ntk-vm.lock` には触れない。`mac_ui_runner_mutations.py` は VM の中だけで動く決まりなので、次の VM の回で流す。

### 16.12 基準の取り直しの改名（2026-12-02、親の依頼）

26 の `--capi-ui --baseline` は 29 件すべて通り、前の基準との差も 0 だった。ところが、前の基準を `.<createdAt の日付>.json` に改名するとき、同じ日に取り直した `test_mac.capi-ui.baseline.vm26-26.6.2.2026-11-30.json` が既にあり、`exists; not overwriting an earlier baseline` で止まって保存されなかった。そこで `mac_ui_runner.py` の `dated_baseline_name` を直し、改名先に createdAt の UTC の時刻を秒まで入れた（例 `.2026-11-30T184501Z.json`）。サンプルの組と capi の組は同じ道を通る。時刻まで同じ名前があれば、今までどおり止まって上書きしない。既にある日付だけの名前はそのまま残る（`latest_baseline` は版の数字だけの名前しか候補にしないので、どちらの形も読まない）。自己テスト: 同じ日の 2 回目が保存できる（日付だけの名前は残る）こと、時刻まで同じなら止まること（両方の組で）と、名前の作り（UTC への変換、読めない createdAt は `undated`、`latest_baseline` が読まないこと）。

## 宣言の揃えの VM（2026-12-01〜02、木は `88d5b87e` と `36687c09` の worktree。26 → 15）

`--capi` は `88d5b87e` で流した。`--capi-ui --baseline` と smoke は、基準の改名の直しが入った後の `36687c09` で流した。`mac/` は 2 つの木で同じ。VM の起動・片づけ・停止の間は、私が共有の排他（repo `native-toolkit`、run-id `vmcheck-…`・`vmsmoke-…`）を持った。`test_mac.sh` の回の間だけ手放して、ランナーに持たせた。始める前は、VM は 2 台とも stopped で、排他は free（0）だった。

### `--capi`（4 つの型）

| VM | 結果 |
|---|---|
| 26 | 1 回目は通常の型と x86_64 がビルドで落ちた（`0 tests (build)`。ASan・TSan は 314 件すべて通った）。流し直しは 4 つの型とも 314 件すべて通った |
| 15 | 4 つの型とも 314 件すべて通った |

- **`ThreadContractTests` 7 件は、両方の VM で通った**: `testTheTableIsEveryFunction`（104 関数の表）、`testNoFunctionWaitsForTheMainThread`、`testEightThreadsTimesTwentyFiveCalls`、`testCancelsFromEightThreadsAgainstTheMainThreadsCompletions` ほか。
- `NTK-LATE-CALLBACK`・`AFTER-RELEASE`・`DURING-CALLBACK` は 0 行で、sanitizer の報告も無い。suite で落ちたものは 0。
- **26 の 1 回目のビルドの落ち**: 流し直しでは、同じ木が 4 つの型とも警告 0 で組めた（`appintentsmetadataprocessor` の注意と、TSan の `duplicate -rpath` の警告 1 だけ）。そのため、コードの誤りではなく、そのときの VM の中の環境によるものと読む。
  - 1 回目のビルドのログは読めていない。続けて流した `--capi-ui` が始めに前の回のフォルダーを消したため（こちらの順番の誤り）。そのため原因は分からない。
  - 流し直しの回からは、`--capi` の直後に回のフォルダーを読んでから消す順に直した。

### `--capi-ui --baseline`（`36687c09`）

| VM | 結果 | 基準 |
|---|---|---|
| 26 | 29 件すべて通った（27 件、除外 0、xcodebuild 12 回） | 保存した。前の基準は `test_mac.capi-ui.baseline.vm26-26.6.2.2026-11-30T184501Z.json` として控えられた |
| 15 | 28 件すべて通った（26 件、除外は CH1 の 1 件、xcodebuild 12 回） | 保存した。前の基準は `test_mac.capi-ui.baseline.vm-15.8.3.2026-11-30T185403Z.json` として控えられた |

- 前の基準との差は、両方とも changed 0・added 0・removed 0。
- 控えの 2 つは、HEAD の基準と byte で同じことを確かめた。4 つのファイルを作業の木の `scripts/` に写した。
- **`88d5b87e` での 26 の 1 回目**: 29 件すべて通ったが、基準は保存されなかった（`test_mac.capi-ui.baseline.vm26-26.6.2.2026-11-30.json exists; not overwriting an earlier baseline`）。同じ日の基準を 2 回取り直す道が無かったため。改名の名前に UTC の時刻を入れる直し（`36687c09`）の後に流し直した。

### smoke の `run`（組み直した dist（`88d5b87e`、未コミット）に対する組んだ物。`NTK_HOST=vm`、`--arch both`）

| VM | 26.6 で組んだ物 | 26.3 で組んだ物 |
|---|---|---|
| 26 | 19 項目すべて PASS | 19 項目すべて PASS |
| 15 | 19 項目すべて PASS | 19 項目すべて PASS |

- 始めの関門、4 つの変種の arm64・x86_64 の「loads」「steps」、最後の `hardened` の拒否（status 134）が、すべて PASS。`ENV` は出なかった。
- smoke の回の間も排他を持った。
- smoke の crash の記録（26 は 3 つ、15 は 4 つ）と作業の場所を消した。どちらの VM でも、片づけの時に Problem Reporter は開いていなかった。

### 排他の確かめ

`test_mac.sh` の回の間、別のプロセスから 20 秒おきに `python3 -I -B scripts/mac/ntk_vm_lock.py status` を見た。

- 回の間は 75（持たれている）だった:

  | 回 | 見た回数（すべて 75） |
  |---|---|
  | 26 の `--capi` | 25 |
  | 26 の `--capi-ui` | 21 |
  | 15 の `--capi` | 20 |
  | 15 の `--capi-ui` | 18 |

- どの回でも、回の始めの前の 2 回と、回の後は 0（free）だった。
- smoke の回では、私が持った直後に 75 を返した。
- 全部が終わった後も 0（free）。
- 最初の 26 の回では、見張りが `status` の終了コードの代わりに `date` の終了コードを記録していて、使えなかった。直した形で、上の回で確かめ直した。

### 申し送り（段階 3）: ランナーの変異の仕組み

`scripts/mac/tests/mac_ui_runner_mutations.py` を 26 の VM の中で `36687c09` の写しから流すと、変異の無い最初の回（baseline）が `BASELINE FAILED` になった（自己テスト 240 件中、失敗 2・エラー 3）。仕組みが写すファイルの一覧（`COPIED`）が古く、今の自己テストが読む次の 3 つが、写しの中に無いため。

- `mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj`: FileNotFoundError。
- capi の UI テストのアプリの `*Rows.swift`: `CApiUIProfile.test_the_rows_of_the_app_are_the_rows_the_tests_press` が `[] != ['DialogRows.swift', 'NotificationRows.swift', 'ShareRows.swift']`。
- 消した試験の許しの表: `RemovedTests.test_the_committed_table_is_well_formed` が `0 != 10`。

親の決めで、今回は流さない（今回の止める所に要るのは C ABI の確かめだけで、unity-native-plugin も VM を待っているため）。写す一覧を直したうえで、全件（変異 271 個、1 つ約 30 秒で約 2 時間 15 分）を段階 3 で流す。

### 片づけ

- 両方の VM で、回のフォルダー、失敗の結果の束、smoke と変異の仕組みの作業の場所、smoke の crash の記録を消した。
- `sync` の後に VM を 2 台とも止め、排他を手放した（`status` は free）。

### 段階 3 への申し送りの追加（2026-12-02、unity-native-plugin からの報告）

- **1.x のブリッジの message の NULL**: `UnityMacPlugin` の `UnityMacDialogManagerBridge.m` の `[NSString stringWithUTF8String:message]` が NULL を確かめず、`showFileDialog` に message の NULL を渡すと落ちる（unity-native-plugin が 15 の VM で実測）。UnityMacPlugin は段階 3 で消すので 1.x は直さない（パッチ版も出さない）と判断し、向こうに伝えた。2.0.0 の C ABI は message を `CApiString.optional` で読み、NULL は「message なし」で落ちない（`DialogMapping.swift` の 89・195・201 行）
- **Dialog.h の message の NULL の説明**: ヘッダーに「NULL は message なし」が書かれていない。段階 3 でヘッダーを変えるときに書き足す（宣言と振る舞いは変わらない）

## Dialog の icon の weight の負の値（2026-12-02、unity-native-plugin からのバグの連絡）

- **連絡**: unity-native-plugin の Codex の設計のレビュー（静的な読み。実機では再現していない）で見つかった。`ntk_dialog_show_alert_async` に負の `ntk_dialog_icon.weight` を渡すと、アプリが落ちる。
- **原因**: `DialogMapping.weight(_:)` は 0 を既定（nil）にし、上の端（`Int(value) <= weights.count`）しか照らしていなかった。そのため -1 が `weights[Int(value) - 1]`（`weights[-2]`）に届き、Swift の配列の範囲外で trap していた。Dialog.h の「範囲の外の値は受け口で INVALID_PARAMETER」に反する。
- **直し**: `guard (1...weights.count).contains(Int(value))` で両端を照らしてから添字にする。`DialogEntryTests.testTheRangesOfTheAlert` の断る icon に、weight = -1 と `Int32.min` を足した。公開ヘッダーは変わらない。
- **同じ形の探し**: ios・mac で、C から来た整数を添字にする形を検索した。この 1 か所だけだった。
- **Codex のレビュー**: A 0・B 0・C 1。
  - int32 のどの値でも正しい。ほかの機能（Notification・Clipboard・Share・Common）にも、呼ぶ側の整数で trap する道は無い。
  - C-1（1 → ULTRALIGHT、9 → BLACK の成功の試験を足す）は足さなかった。VM で流した試験と木がずれるため。既定の 0、有効な 7、断る 10・-1・`Int32.min` は試験にある。
- **15 の VM の `--capi`**: 4 つの型（通常・ASan・TSan・x86_64）とも 314 件すべて通った。ランナーは作業の木（`git ls-files -co`）を渡すので、未コミットの直しを含む。
  - 1 回目は ssh の時間切れ（exit 255）で、何も流れずに止まった。VM を起動しないまま流したため（`tart ip` が止まった VM の古い番地を返した）。
  - 起動（`--no-graphics --no-clipboard`）してから流し直した。この起動は排他を持たずにした。unity-native-plugin には使うことを先に知らせ、向こうは 1 時間以上 VM を使わないと返していた。smoke の回からは、起動・片づけ・停止の間も排他を持った。
- **`dist/1.15.0/mac` の組み直し 3**: 13.16 と同じ命令（Xcode 26.6、`-v 2.0.0`、`--keep-project-versions`）で、scratchpad に組んでから写した。
  - コンパイラーの警告は 0。変わったのは、capi と `MacLibrary` の 2 つのバイナリだけ（ヘッダーは byte で同じ、モードも同じ）。
  - `check_mac_dist.py 1.15.0` は 20 項目すべて OK。`check_c_abi_contract_mac.py --require-compile --require-complete --library <capi> --architectures arm64,x86_64` は FAIL 0・SKIP 0。
- **smoke**: `build` は 26.6・26.3 とも 55 項目 PASS。`run`（`NTK_HOST=vm`、`--arch both`）の結果:

  | VM | 26.6 で組んだ物 | 26.3 で組んだ物 |
  |---|---|---|
  | 15 | 19 項目すべて PASS | 19 項目すべて PASS |
  | 26 | FAIL 0（PASS 以外の行なし） | FAIL 0（PASS 以外の行なし） |

  - 26 は PASS の行を数えずに表示を絞ったので、件数は控えていない。
- **片づけ**: smoke の作業の場所と crash の記録を消し、`sync` の後に VM を 2 台とも止めた。排他は free。

## Clipboard の読み出しの結果の型の名前と data（2026-12-02、unity-native-plugin からのバグの連絡）

- **連絡**: unity-native-plugin がコードを読んで見つけた（実機では起こせていない）。
  - `ntk_clipboard_read_result_item_type_at` は、型の名前を `CApiString.outputUTF8` で出す。U+0000 は U+FFFD になる。
  - 一方、`ntk_clipboard_read_result_data` は、呼ぶ側の名前で元の名前の辞書を引いていた。
  - そのため、結果が自分で列挙した型の data が NULL になりうる。Clipboard.h の「その型を持たないときだけ NULL」と食い違う。
- **起こりうるか**: 起こりうるものとして扱った。型の名前は、ほかのアプリが `NSPasteboard` に渡す任意の文字列だから。pboard が U+0000 を通すかは確かめていない（この Mac では貼り付け板を使わない）。対になっていないサロゲートを含む名前も U+FFFD になり、元の鍵と一致するかは Swift の橋渡し次第だった。
- **直し**（`ClipboardHandles.swift` の `ClipboardReadResultHandle`）:
  - 型は、元の名前を並べた順に、出す名前で全部を出す。置き換えで同じ名前になっても外さない（iOS と同じ件数。AP-5）。
  - data は、出す名前を鍵にして持つ。名前が重なったときは、元の名前がその名前とちょうど同じ型の data を返す（`ntk_clipboard_read_data_async` がその名前で読む物と同じ）。そういう型が無ければ、並べた順の先の型の data を返す。
  - 公開ヘッダーは変えない。iOS には名前で data を引く関数が無いので、iOS の側は変えない。
- **試験**: `ClipboardEntryTests.testEveryListedTypeFindsItsData`。偽の読み出しの結果（貼り付け板は使わない）の 3 つの item で、列挙したどの型もその名前で data が返ること、名前が U+0000 で切れないことを確かめる。
  1. U+0000 を含む名前と、対になっていないサロゲートを含む名前だけを持つ item。
  2. 元の名前がちょうど同じ型が勝つ重なりの item。
  3. どちらの元の名前も同じにならない重なりの item（並べた順の先が勝つ）。
- **Codex のレビュー**:
  - v1 は A 0・B 2・C 1。
    - B（iOS との揃え）: 最初の直しは重なりを 1 つにまとめていた。全部を出す形に直した。
    - B（型を指定して読む関数との食い違い）: 重なりで返す data を揃えた。U+0000 を含む型を `ntk_clipboard_read_data_async` で名前で読めないことは、限界として残す（C の文字列で U+0000 を渡せない）。
    - C（U+0000 だけの item）: 足した。
  - v2 は A 0・B 0・C 1（どちらもちょうど同じにならない重なりの試験）。足して閉じた。
- **段階 3 への申し送り**（Codex の条件付きの B。どちらも、ライブラリの外で作られた U+0000 入りの値が来たときだけの仮説）:
  - 通知の ID: ライブラリの外で作られた U+0000 入りの ID は、出した名前で消す・直すことができない。
  - Share のサービスの題: U+0000 入りの題は、除外の比べ（元の題で比べる）を抜ける。
  - Clipboard.h の `_item_type_at` と `_read_result_data` に、U+0000 の置き換えと名前の重なりの規則を書き足す（宣言と振る舞いは変わらない）。
- **15 の VM の `--capi`**:
  - 1 回目は、通常の型だけがビルドで落ちた（`0 tests (build)`）。ASan・TSan・x86_64 は 315 件すべて通った。回のフォルダーが消されていて、ログは読めなかった。同じソースでほかの 3 つの型が組めたので、26 の前例と同じく、VM の中の環境によるものと読む。
  - `--keep-vm-run` を付けた流し直しでは、4 つの型とも 315 件すべて通った。
  - VM の起動の間は、私が排他（`vmboot-…`）を持ち、起動の後に手放して `test_mac.sh` に持たせた。
- **`dist/1.15.0/mac` の組み直し 4**: 13.16 と同じ命令で、scratchpad に組んでから写した。
  - コンパイラーの警告は 0。変わったのは 2 つのバイナリだけ（ヘッダーは同じ）。
  - `check_mac_dist.py 1.15.0` は 20 項目 OK。契約の照らし（`--library`、arm64・x86_64）は FAIL 0・SKIP 0。
- **smoke**: `build` は 26.6・26.3 とも 55 項目 PASS。`run` の結果:
  - 15: 26.6・26.3 とも FAIL 0。PASS 以外の行が無いことだけを見て、件数は控えていない。
  - 26: 26.6・26.3 とも 19 項目すべて PASS（計 38）。
- **片づけ**: smoke の作業の場所、残した回のフォルダー、crash の記録を消し、`sync` の後に VM を 2 台とも止めた。排他は free。

## Notification.h の userInfo の空のキー（2026-12-02、unity-native-plugin からの報告）

- **報告**: `ntk_notification_content_add_user_info` のヘッダーの説明は「A key the library uses is INVALID_PARAMETER」だけ。一方、`NotificationContentBuilder.addUserInfo` は空のキーも INVALID_PARAMETER で断る。unity-native-plugin の設計レビューで見つかり、向こうがコードで確かめた。
- **決め（推奨で決めた）**: 振る舞いは変えない。空のキーは INVALID_PARAMETER のまま。
  - 受け口のコメントが前から「The key must not be empty」と言っている。
  - unity-native-plugin も、空のキーを 1101 の失敗にする設計にしている。
  - 設計書（第 2 部の表の `_add_user_info`）に、空のキーを書き足した。
- **段階 3 への申し送り**: Notification.h の `_add_user_info` の説明に「空のキー」を書き足す。Dialog.h の message の NULL、Clipboard.h の型の名前の規則と一緒に、ヘッダーを変える直しとしてまとめる。宣言と振る舞いは変わらず、dist の組み直しはそのときに 1 回する。

## ヘッダーの説明の書き足し（2026-12-05、利用者の決め）

- **決め**: unity-native-plugin の 2c の終わりの報告を受けて、利用者が「ヘッダーの文だけ足す」と決めた。2 つのバイナリは `a9e44211` のまま変えず、`dist/1.15.0/mac` のヘッダーだけを置き換える。1.15.0 のタグはリリースの時に打つ。
- **足した説明**（宣言・振る舞いは変えていない。段階 3 への申し送りの 3 つ）:
  - `Notification.h` の `ntk_notification_content_add_user_info`: 空のキーも INVALID_PARAMETER。
  - `Dialog.h` の 3 つの要求の `message`: `NULL: none.`（iOS の Dialog.h と同じ書き方）。
  - `Clipboard.h` の `_read_result_item_type_at`・`_read_result_data`・`_snapshot_item_type_at`: U+0000 は U+FFFD で出ること、名前が重なっても両方を並べること、重なったときに名前が引く data の規則、U+0000 を含む型は `ntk_clipboard_read_data_async` で名前で読めないこと。
- **Codex のレビュー**: A 0・B 0・C 1（「sorted order」を Swift の `String.<` と書く案。誤りではないので直さず閉じた）。iOS の同じ名前と食い違う所は無い（AP-5）。
- **dist**: 組み直さず、`include/NativeToolkitC/` と capi の framework の `Headers/NativeToolkitC/` の 3 つずつを置き換えた。capi の framework には `_CodeSignature` が無く、署名は linker-signed なので、ヘッダーは署名に入らない。2 つのバイナリは `a9e44211` とバイト単位で同じ。
  - `check_mac_dist.py 1.15.0` は 20 項目 OK（ヘッダーの 3 か所が同じことを含む）。契約の照らし（`--require-compile --require-complete --library`、arm64・x86_64）は FAIL 0・SKIP 0。
  - バイナリが変わらず、ヘッダーはコメントだけなので、VM の `--capi` と smoke は流していない。
- **残る申し送り**（段階 3）: 通知の ID と Share の題の U+0000（仮説）、CD1 の B 2 件、README の macOS のビルドの例、build_ios の守り、`check_foreground_change` の最初の値、ランナーの変異の仕組みの写す一覧。

## 段階 3（2026-12-05、利用者の指示で始めた）

- **作業の分け方**: `UnityMacPlugin` の削除（26 ファイルと、それを指す README・ルール・スクリプト・自己テスト）と、申し送りのコードの直し（CD1 の B-1・B-2、変異の仕組みの `COPIED`）を、別々のサブエージェントに任せた。VM の確かめ（両 VM の `--capi-ui`、26 の VM の変異の全件）は親が流す。
- **申し送りの決め（推奨で決めた）**:
  - `ntk_clipboard_check_foreground_change_async` の scope の最初の確かめ（macOS 1・iOS 0）: 揃えない。第 2 部 16 章の違いとして残す。揃えるには `MacLibrary` の振る舞い（`ClipboardChangeTracker.hasChanged`）を変え、監査表を取り直すことになり、リリースの直前には危ないため。
  - 通知の ID と Share の題の U+0000（Codex の条件付きの B）: コードは変えない。ライブラリの外で作られた値でだけ起きる仮説で、確かめた例が無い。段階 4 のマニュアルに限界として書く。
  - `build_ios_library_xcframework.sh` の守り: 次に iOS を組むときに確かめる（今は iOS を組まない）。
  - dist の Android・Windows: 利用者の決め（2026-12-01、写しのまま）で済み。
- **`UnityMacPlugin` の削除**: `mac/UnityMacPlugin` の 26 ファイルを消した（`MacWorkspace.xcworkspace` は 0e から参照していない）。直した参照: README 3 言語（モジュールの説明を `MacLibraryCApi` に、ビルドの例を `-c release -m MacLibrary -m MacLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/mac`）、`agent-rules/coding-rules/{mac,common}.md`、`device-testing.md`、`workflows/{implement-sample-app,write-manual,design-feature}`、`generate_docc.sh`、`publish_docs.sh`、2 つのビルドのスクリプトと自己テスト（知らないモジュールとして `UnityMacPlugin` を断る守りは残した）、`check_design_consistency.py`（macOS の Clipboard の根を `MacLibraryCApi` に）、`scripts/README.md`、Swift の 3 ファイル。
  - 残した参照: README の「Distributables (1.14.0)」の `unity-mac-native-toolkit-1.3.0.xcframework`（出した版の事実。1.15.0 のリリースで一覧を替える）、`check_mac_dist.py` の「新しい dist に `unity-mac-native-toolkit-*` があれば失敗」の守り、歴史の記述（`ClipboardValuesJson.swift`、`ClipboardLegacyValuesJson.swift` の出どころ、`ClipboardDocumentationTests.swift`）。`ClipboardDocumentationTests.swift` は `AUDIT_TREE_PATHS` の中なので変えていない。
  - 判断（推奨で決めた）: ST-06（`ClipboardSampleTests`）の確かめる対象を `import UnityMacPlugin` から `import MacLibraryCApi` に替えた（iOS と同じ。common.md の依存の表も同時に）。Codex の B で、import の宣言の行だけを正規表現で見る形にした。`mac.md` の適用の対象に `MacLibraryCApi` の受け口を入れ、iOS と同じ除外（ハンドルの読み取り・`_free`・`ntk_version`・`ntk_last_system_code`）を書いた（Codex の B）。`MacLibrary` の DocC に残る「for the Unity bridge」（`MacClipboardManager.swift` の 15 か所ほか）は段階 4 で監査の取り直しと一緒に直す。ワークフローの一般語の「Bridge」は変えない。
  - `.claude/settings.json` の `UnityMacPlugin` のビルドの許可の 1 行は、利用者の設定なので触っていない（利用者に伝えた）。
  - 設計の照合（`check_design_consistency.py`）の失敗は、macOS の Clipboard の設計書 v9 で 0→8、サンプルの設計書 v5 で 1→6 に増えた。1.x の設計書（記録）が消したブリッジの記号を名指ししているため。iOS の段階 3 と同じ扱い。
  - Codex のレビュー: A 0・B 2・C 0（上の 2 つ。直して閉じた）。
- **CD1 の B-1・B-2（`CApiApp.swift`）**: アラートの 4 つの操作は、押す要素を先に取り、その要素で待つ。期限は共通の `ReadLimit`（読みの前から測る `systemUptime`。読み終わった後、成功にする前に確かめる）で、`waitSettled`・`waitUntil`・`settledIcon`・Copy の出現待ち・`checkBeforePress` の `.clear`（覆いの期限の内だけ。通知センター 10 秒、ほか 5 秒）に揃えた。`CAPI_TRUSTED_FILES` を `e40174b0…` に固定し直した。Codex v1 は A 1（期限の後の成功を受け入れる道が 4 つ残る。前からのもの）・B 2、直して v2 は A 0・B 2（新しい自己テストの相対パスと止め方。直して閉じた）。
- **変異の仕組み**: `COPIED` に capi の 5 つのフォルダー・capi の pbxproj・`scripts/mac/baselines/test_mac.baseline.removed.json` を足した。同じずれを捕まえる自己テスト `scripts/mac/tests/test_mac_ui_runner_mutations.py` を足した（子のプロセスで `test_mac_ui_runner` を流し、audit hook で開いたリポジトリのパスがすべて `COPIED` の下にあることを照らす。子を起こす 1 回だけ本物の `Popen` を使い、時間切れには自分の子のグループだけを止める）。古い `COPIED` では 63 パス足りないと出て落ちる。
- **自己テストの全件の事実**（直さず残す。今回の変更とは別）: リポジトリの根の `python3 -m unittest discover -s scripts/tests` は HEAD でも失敗が約 520 件ある。モジュールを 1 つずつ流すと通る（`test_mac_ui_runner` などのガードが、同じプロセスのほかのモジュールの subprocess を断る）。`android/build/m2` がある木では `test_check_android_dist` の 27 件も同じ理由で落ちる。`scripts/README.md` の「1335 cases」も今の件数（968）と合わない。
- **VM の確かめ**:
  - 26（26.6.2）の `--capi-ui`: 29 件すべて通った。基準との差は changed 0・added 0・removed 0。
  - 26 の変異の仕組みの「baseline: no mutation」: SURVIVED（ok）、問題 0。
  - 26 の変異の仕組みの全件: 264 件を捕まえた。ほかに 6 件が BROKEN（変える文が今のコードに無い・2 か所にある）だった。段階 3 の前（ab37b833・a9e44211）でも同じ 6 件で、今回の変更によるものではない（N4 の見張りの確かめ、VM の写しと runner の写しの確かめ、通知センターの読みの 2 つ、26 の VM のリセット）。文を今のコードに合わせ、`run_vm_capi` に重複した写しと runner の確かめにも変異を 2 つ足した。そのうち「C ABI の VM の runner の写しを比べない」は SURVIVED で、自己テストが `run_vm_capi` の `runner-hashes-match` の行と失敗の文を見ていなかった。`vm_enumeration` と同じ確かめを足し、直した 8 件と基準の回を流し直して問題 0（97d0bc48）。
  - 15（15.8.3）の `--capi-ui`: 28 件すべて通った（CH1 は 26 だけ）。基準との差は changed 0。
  - 15 のサンプルの全件（1 回目、dad98a69 の前）: 662 件中 658 件が通った。N7・N12・N21・N25 が `notificationRoot`（通知の根が 10 秒で出ない）で落ちた。段階 3 はサンプルの通知のテストにも、それが使う部分にも手を入れていない。`--feature Notification` を流し直すと、見張りの N4 が同じ形で落ちて残りが止まった。VM を止めて起こし直すと 65 件すべて通り、changed 0。15 の VM の通知センターが banner を出さなくなる既知の揺れ。
  - ST-06 の改名: 旧名 `sampleDoesNotDependOnTheUnityPlugin` は、基準から消えたテストとして数えられる。`scripts/mac/baselines/test_mac.baseline.removed.json` に renamed（a54f61ab、置き換えは `sampleDoesNotDependOnTheCApi`）として足し、表の自己テストを 11 件・`MacLibraryExampleTests/` も可に合わせた（dad98a69）。この表は `--baseline` のときだけ読まれるので、両 VM の基準を取り直した。
  - 15 の基準（dad98a69）: 662 件すべて通った。changed 0、改名の 1 件は removed allowed。前の基準は `test_mac.baseline.vm-15.8.3.2026-11-30T181032Z.json` に残した。
  - 26 の基準（dad98a69）: 1 回目は NP3 が `notificationRoot` で落ちて保存されなかった（0g の 26 の基準の 1 回目と同じ既知の揺れ）。その回は基準にせず、新しい回を最初から流した。2 回目は 665 件すべて通り、changed 0、改名の 1 件は removed allowed で保存した。前の基準は `test_mac.baseline.vm26-26.6.2.2026-11-30T172930Z.json` に残した。
  - VM に残した失敗の結果のバンドルは、失敗の文を書き留めてから消した。両 VM を止めた。
- **段階 3 の終わり**: ここまでで段階 3 を閉じる。残りは段階 4（マニュアル 3 言語、2.0.0 の移行の手引き、C ABI の Doxygen、`MacLibrary` の DocC の「for the Unity bridge」と監査の取り直し、U+0000 の限界）、DoD の照合、サンドボックスのパネルから Share への確かめ、リリース。

## 段階 4 とリリースの前の確かめ（2026-12-05、利用者の指示で始めた）

- **始め方**: 利用者の「8 まで進めて」（段階 4 のマニュアル・移行の手引き・Doxygen・DocC と監査、DoD の照合、sandbox のパネルと Share、unity の準備の確かめ）。マニュアルは `manual/1.14.0` を `manual/1.15.0` に写した（8d81c274）。API の文書（Doxygen・DocC・監査）と英語のマニュアルは別々のサブエージェントに任せた。
- **dist の API の文の方針（推奨で決めた）**: `MacLibrary` の配る framework の `.swiftdoc`（Xcode のクイックヘルプの元）に、消したブリッジの文（「Unity」26 か所）が入っている。`.swiftinterface` には文が無い。バイナリは a9e44211 のまま（2026-12-05 の利用者の決め）にして、文を直した後に `.swiftdoc` と見出しの文だけを差し替える（ab37b833 と同じ形）。
- **sandbox のパネルと Share（決定の文書 8.6、13.7 の 4）**: 利用者の決め（2026-12-05）で、VM の窓で利用者が手で操作した。この Mac で `dist/1.15.0/mac`（ab37b833）から Xcode 26.6 で smoke を組み（`build` はすべて PASS）、26 の VM（26.6.2）を窓つき・`--no-clipboard` で起こして共有の VM のロックを通して持ち、`~/Documents` に合成のファイルを 1 つ置いて `NTK_HOST=vm bash run_mac_capi_smoke.sh panel-share --work ~/ntk/smoke/smoke-26.6`（変種 `sandbox`、arm64）を流した。利用者がパネルで合成のファイルを選び、共有のピッカーをサービスを選ばずに閉じた。結果: `SMOKE RESULT PASS failures=0`、11 段すべて PASS（開くパネルの完了 0・1 パス、完了の 2 秒後の読み直しで読めた（56 バイト）、Share の完了 0・service none、通知の受け手・パネル・Share の完了と release がどれも決まった回数で main スレッド）。終わりに VM の smoke と合成のファイルを消し、VM を止めてロックを返した。
- **unity の準備（DoD の C ABI の 9 行目の前半）**: 向こうのリポジトリを読むだけで確かめた（2026-12-05、`git fetch` の後）。版の固定（`cbdf82c`）と symlink を保つコピー（`3a337d8`）は `origin/feature/UNT-15` にあり、`origin/main`・`origin/develop` には無い。利用者の決め（2026-12-01）のとおり、こちらの main とタグ `1.15.0` が先に入り、向こうが 2c と一緒に main に入れる順番なので、今の状態は予定どおり。向こうの `VERSION.txt` は `9edebfd`（ab37b833 を取り込んだ）。
- **API の文書（Doxygen・DocC）**: C ABI のヘッダーに Doxygen の文を書き、`MacLibrary` の DocC から「for the Unity bridge」を外した（`85444b6d`）。監査は v11（`dddce72f`）と v12（`85ee9487`、Codex で A・B・C とも 0）で取り直した。`docs/1.15.0` の生成（`publish_docs.sh 1.15.0 --os all`）はリリースの前に別のコミットで行う（1.14.0 の `d4091ca1` と同じ形）。
- **見つかった不具合と dist の組み直し（利用者の決め「今直して dist を組み直す」）**: Clipboard の completion が nil の呼び出しが何もしない不具合を直した（`71b844c5`）。直す前の木で試験が落ち、直した後に通ることを両 VM で確かめた。dist は `6eda1a40` で組み直した。同じコミットで「通知の識別子の末尾の改行を通す」も直したつもりだったが、1.x の `^...$` も 15.8.3 と 26.6 で "abc\n" を初めから断っていて、不具合は実在しなかった（`1dd737d5` でコメントと監査の理由を直した。`\A...\z` は害が無いので残した）。unity への連絡では、改行の件を不具合の直しとして書かない。
- **dist の組み直しの後の確かめ（`6eda1a40`、2026-12-05）**: この Mac で `check_mac_dist.py 1.15.0` は 20 項目すべて OK、`check_c_abi_contract_mac.py --library`（dist の capi）は 104 の記号・2 つのアーキテクチャで FAIL 0（2026-12-06 にも取り直した）。smoke は `6eda1a40` から 26.6 と 26.3 で 5 変種を組み、`build` は 110 項目（55 × 2）すべて PASS、`interface` は Xcode 26.3 で 4 項目 PASS。両 VM で（mac の木の hash `40b8b85c`、`71b844c5` の後）: `--capi` は 4 つの型とも 315 件すべて通った（15 `20261205T082922Z-14bbd6`、26 `20261205T112024Z-29313c`。26 の 1 回目は下の SIGPIPE）。`--capi-ui` は 15 が 28 件（`20261205T083920Z-7655c3`）、26 が 29 件（`20261205T095644Z-ce1c91`）すべて通り changed 0。smoke の `run` は 26.6・26.3 で組んだ物とも 19 項目すべて PASS。サンプルの全件は 15 が 668 件中 1 件・26 が 671 件中 3 件、どれも `notificationRoot` の揺れで、`--feature Notification` の流し直しで 65 件すべて通った（基準は更新のテストの後に取り直した。下）。sandbox のパネルから Share（`panel-share`）は `ab37b833` の dist で流したきりで、`6eda1a40` では流していない（DoD の行を開いた。利用者の決め（2026-12-06）で、差分がパネルと Share の道に触れないので流し直さず済みとした）。
- **VM の C ABI の組み立ての段が黙って止まる件**: `set -euo pipefail` の下の `xcodebuild -version | head -1` が SIGPIPE で段を終えていた（26 の VM で 40 回中 3 回、「0 tests (build)」）。`sed -n 1p` に替え、自己テストで `| head` が戻らないことを見る（`39fc36f4`）。
- **マニュアル 3 言語**: 英語（`a3a5a1b9`）、日本語と韓国語（`c3be5aac`）を書き、Codex と Claude のレビューで直した（`5a521af9`。`reviews/2026-12-05-macos-c-abi-stage4-manual-review.md`・`…-manual-translation-review.md`・`…-docs-review.md`）。1.14.0 から残っていた index の Android の画像の道の誤りは 1.15.0 だけ直した。新しい節の画像は付けていない（撮れるのは VM の中だけ。付けるかは未定）。
- **更新のテスト（DoD の行。利用者の決め「作って流す」「絞って作る」）**: 設計 `designs/2026-12-05-macos-c-abi-upgrade-test-design.md`（v2 → レビュー → v3・v3.1 → 前提の確かめで v4）。
  - 前提: ad-hoc の 1.x を別の ad-hoc の 2.0.0 に置き換えると、予約と表示中の通知が 2.0.0 から見えなかった（許可と category は残る）。`usernoted` は 1.x が登録したときの署名の要件で見せるかを決める。自己署名の証明書は AMFI が拒み、信頼の設定は ssh から入らない（利用者の決め「VM で一時的に信頼させる」は行えなかった）。1.x を識別子だけの要件で当て直す形にして、両 VM で 4 つとも残った（`33657285`・`8c58ccf4`）。DB の行を直に消すと `usernoted` が DB を作り直すことがある（R-10）。
  - 実装: worktree のサブエージェント（`f5d528ee`〜`356aff35`）。途中で、コールドスタートの応答がサンプルの通知の画面に出ない既存の不具合を見つけ、`onAppear` で読み直す 2 行で直した（`4e403034`。設計の UG-7 の例外として私が条件をつけて認めた）。
  - レビュー: Codex A 4・B 1（VM の中の後片付けと戻しの甘さ、変異の判定の緩さ）、Claude A 0・B 2・C 11。すべて直した（`d5e405d7`〜`b7ec36e5`。`reviews/2026-12-06-macos-c-abi-upgrade-test-review.md`）。
  - 最後の回: 15 の VM `20261205T192506Z-f52b19`、26 の VM `20261205T182846Z-4f31ae`。どちらも 27 件すべて通り、組 A・B・C とも PASS。変異 UM-1〜UM-5 は 15 で 5 つとも CAUGHT。発火までの余裕は 38〜55 秒。DoD の行を閉じた（`d20a7400`）。
- **移行の手引きの署名の段落**: 署名の要件が変わる更新では 1.x の予約と表示中の通知が見えないことを 3 言語で足し、Codex の A（言い過ぎ）を受けて保存された要件に絞った（`7317f89e`・`49552583`）。
- **両 VM の基準の取り直し（UG-14）**: `b7ec36e5` の木で、15 は 672 件（`20261205T214307Z-0c327e`。1 回目は N25 が知られた揺れ `notificationRoot` で落ちて保存されず、VM を起こし直して流し直した）、26 は 675 件（`20261205T210343Z-99e35f`）すべて通り、changed 0（`91cb724f`）。26 の VM の `~/ntk/failed/20261205T183840Z-5b7ead`（N21・N22 の揺れの手がかり）は、次に 26 の VM を起こすときに消す。
- **残り**: `docs/1.15.0` の生成と README の dist の一覧、DoD の全行の照合、unity への dist（`6eda1a40`）の連絡（利用者の許可が要る）、リリース（main への取り込み・タグ・`/release`。利用者の許可が要る）。（2026-12-06 の後の経過: docs と README は `765f7cb1`、照合は `503c1d98`、panel-share の決めは `e307944a`、unity は下の 2 行（`ab3f5d46`）。残るのはリリースだけ。記録の漏れの洗い出しと終わりの記録は `results/2026-12-06-macos-c-abi-closing.md`）
- **unity への連絡**: 利用者の許可（2026-12-06）を得て、`unity-native-plugin-87` に `6eda1a40` の違い（`MacLibrary` の nil の completion の直し、capi はソースが同じ、ヘッダーは文だけ、swiftinterface は同じ）を送り、軽い確かめ直し・git の URL の形の `.app` の symlink（DoD の unity の行の (3)）・向こうの README の取り込み元の直しを頼んだ。改行の件は不具合の直しとして書いていない。
- **unity の確かめ直しの結果（2026-12-06）**: 3 点とも問題なし。取り込み（向こうの `04cfbc4`）の木のハッシュは `6eda1a40` の dist と同じ、コメントを除くヘッダーと書き出す記号は前と同じ、EditMode 1861/1862（1 件は前からの skip）、VM のハーネスは 15 の Mono 122 項目・26 の IL2CPP 123 項目で門を通った。git の URL の形（6000.4.2f1・6000.0.44f1）の最後の `.app` で 2 つの framework の symlink 3 つが残り、`codesign --verify` が通り、15 の VM で起動した（DoD の unity の行の (3) が済んだ）。向こうの README と `VERSION.txt` は `6eda1a40` に直った（`26e5a05`）。向こうの頼み: 1.15.0 のタグを打つときに、`6eda1a40` から `dist/1.15.0/mac` が変わっていないかを知らせる（2026-12-06 の時点で差分 0）。
- **リリース（2026-12-06、利用者の `/release`）**: PR #34（`develop`、`42bfd051`）と PR #35（`main`、`4eca7e3f`）を merge commit で入れ、タグ `1.15.0` = `4eca7e3f` と GitHub Release を作った。`dist/1.15.0/mac` は `6eda1a40` から変わっていない（差分 0 行）ことを `unity-native-plugin-87` に知らせた。記録は終わりの記録の 6 章
