# 1b の前の測りの段取り（1a の残りと、条件付きの決めを確定する測り）

- 日付: 2026-11-30（段取りと試作。まだ VM で流していない）
- 根拠: Swift の API の設計書（`designs/2026-11-30-macos-c-abi-swift-api-design.md`。以下「Swift の設計書」）15.2 の T2 と 14 章、C ABI の第 1 部（`designs/2026-11-30-macos-c-abi-c-abi-design-part1.md`。以下「第 1 部」）4.4 の G-1 と基本情報の「条件付き」の行、決定の文書 8.2
- 試作: `results/probes/1b-pre/`（ライブラリは変えていない。組み立ての物はリポジトリに入れない）
- 流す人: VM の側のサブエージェント（親が渡す）。この Mac では組めることと、画面を使わない静的な確かめ（区分 1）だけを行った（4 章）

## 1. 何を測るか（項目と、確定する決め）

| # | 項目 | 確定する決め | 時期（設計書） | 試作 | どこで |
|---|---|---|---|---|---|
| 1 | **MM-12** `isFinishedLaunching` と `NSApp.isRunning` の値（`main`・`willFinishLaunching`・`didFinishLaunching` の中・その次の回・最初の `didBecomeActive` の後・遅い時点）、install の時期ごとのコールドスタートの分類、起動の後の install で最初のクリックが起動と誤られないこと、後ろで起動したプロセス | SW-18、第 1 部 MP1-5・DM-7 | C5 の前（SW-18 を確定する前） | `mm12-launch-state/`（`run.sh` と `uitest/Mm12ColdStartTests.swift`） | 15・26 の VM |
| 2 | **MM-3** 自分のアラートの上にホストのアラートがあるときの取り消し: 完了を取り消しの時点で返し、`CFRunLoopObserver`（beforeWaiting、modal panel と common modes）でホストが閉じた直後に自分を閉じる。ホストが先に閉じた場合（(b) の道） | SW-4 の (c)、第 1 部 MP1-14 | C2 の前 | `mm2-mm4-modal/` | 15・26 の VM |
| 3 | **MM-2** 列の 2 つ目が 1 つ目の `runModal` の戻りの後に始まること。別のスレッドから受け付けたとき・run loop が眠っているときの、受け付けから始まりまでの時間（`CFRunLoopWakeUp` の効き） | SW-3 | C2 の前 | `mm2-mm4-modal/` | 15・26 の VM |
| 4 | **MM-4** alert・`NSOpenPanel`・`NSSavePanel` の `runModal` の戻り値を、自分の `abortModal`・ホストの `abortModal`・`stopModal`・`stopModal(withCode:)`・window を閉じる、で閉じたときに記録 | SW-5、Swift の設計書 8.1.5 の表、第 1 部 5.13.1 | C2 の前 | `mm2-mm4-modal/` | 15・26 の VM |
| 5 | **MM-5** 同じ回（と 0.3 秒の間）に 2 つの共有のピッカーを出したとき、見える popover の数と、どちらに `didChoose(nil)` が来るか | SW-13、第 1 部 MP1-15 | C3 の前 | `mm5-mm11-share-order/` | 15・26 の VM |
| 6 | **MM-11** ピッカーが開いている間にアラートを出すとピッカーが閉じて取り消しになるか（逆向きを「待つ」にした理由の確かめ）、アラートの間に出したピッカーの基点がアラートの window になるか | SW-13 | C3 の前 | `mm5-mm11-share-order/` | 15・26 の VM |
| 7 | **MM-13** アプリが後ろにいるときに未決の通知の権限を要求したとき、問い合わせが通知センターに出て答えられるか。答えの後に options を足してもう一度要求したとき | SW-26、第 1 部 MP1-12 | C6 の前 | `mm13-permission-background/`（`uitest/Mm13PermissionTests.swift`） | 15・26 の VM |
| 8 | **1a-11** 一般の貼り付け板の確認: 別のプロセスが書いた合成の値を、`accessBehavior`・`detectPatterns`・`detectMetadata`・`detectValues`・`string(forType:)` で読むとき、確認が出るか、許可・拒否・5 秒保留の間の main の応答（50 ms の Timer の最長の間）、完了までの時間 | 第 1 部 MP1-17 の表（5.15）、SW-15 | C4 の前 | `1a11-clipboard-privacy/`（`build.sh` と `uitest/Clip1a11Tests.swift`） | 15・26 の VM |
| 9 | **1a-5** bundle の無いプロセスの見分け方（`Bundle.main.bundleIdentifier`、`bundleURL` の拡張子、`CFBundlePackageType`）と、`UNUserNotificationCenter.current()` で止まること（コマンドラインのツールと `.app` の中の実行ファイル） | 第 1 部 MP1-7 の確かめ方、Swift の設計書 8.5.4・SW-25 | 1b の前 | `1a5-bundleless/` | 15・26 の VM |
| 10 | **1a-4** 署名しない 2 つの framework を埋め込んだアプリが、署名の組（ad-hoc、ad-hoc＋Hardened Runtime、それに `disable-library-validation`、sandbox、sandbox＋Hardened Runtime）で起動するか。sandbox で `NSOpenPanel` で選んだファイルが、すぐ・次の回・5 秒後・入れ直しの後（bookmark なし）に読めるか | 第 1 部 MP1-16、D-18 | 1b の前 | `1a4-signing-sandbox/`（`run.sh` と `uitest/Sign1a4Tests.swift`） | 15・26 の VM |
| 11 | **1a-1** 公開ヘッダーの置き場と利用者の include の形 | 第 1 部 MP1-3 | 2b の前（安いので今） | `1a1-1a3-headers-rpath/check.sh` | **静的な部分はこの Mac で済んだ**（4 章） |
| 12 | **1a-3** rpath（`Contents/Frameworks` と `Contents/PlugIns`）で兄弟の framework を解けるか | 第 1 部 MP1-4 | 2b の前（安いので今） | `1a1-1a3-headers-rpath/check.sh --run` | 起動は 15・26 の VM。静的な部分はこの Mac で済んだ |
| 13 | **1a-2** Xcode 26.6 で組んだ `MacLibrary` の interface（1 つのスライスの arm64 と x86_64）を Xcode 26.3 で読めるか | D-16 | 2b の前 | `1a2-interface/check.sh` | **この Mac で済んだ**（4 章）。1b の後の新しい API の互換は C7 で同じ script を流す |

MM-1・MM-6〜MM-10 は 1b の実装を使って測る（Swift の設計書 14 章）ので、この段取りには入れない。13 項目のうち VM で流すのは 1〜10 と 12 の起動の部分。

## 2. 準備（VM の中）

- 15 の VM（`ntk-macos-15-new`、15.8.3、Xcode 26.3）と 26 の VM（`ntk-macos-26`、26.6.2、Xcode 26.6）。**1 台ずつ動かす**（メモリ）。15 を先に流し、止めて 26 で同じことをする
- ソースは `results/probes/1b-pre/` と 0a の試作の `results/probes/0a-uitest-spike/scripts/`（`nc-allow-when-shared.sh`、`ncreset.sh`、`vmrun.sh`）を `tar` を `ssh` に流して写す（`scp -r` は symlink を壊す）。1a-4 と 1a-3 には、この Mac で組んだ 1a-9 の雛形の xcframework（`results/probes/1a9-unity-handoff/build.sh` の出力）を同じ形で写す
- UI テストの 4 つのファイル（`uitest/*.swift`）は、VM のサンプルの写しの `MacLibraryExampleUITests` のフォルダーに置き、0a の `vmrun.sh` で流す（リポジトリのサンプルには入れない）
- 通知を使う項目（1・7）の前に `nc-allow-when-shared.sh`（XCUITest の間もバナーを出す）。7 は各テストの前に `ncreset.sh`（未決に戻す）
- 1a-11（8）は `1a11-clipboard-privacy/build.sh` が読み手のアプリにだけ `EnablePasteboardPrivacyDeveloperPreview` を入れる。書き手と読み手の値は合成のもので、VM には利用者のクリップボードは無い（`--no-clipboard`）
- 試作のアプリは `common/build-app.sh` で組む（ad-hoc の署名、LaunchServices に登録）。bundle id は `dev.ntkprobe.*`

## 3. 回数と比べ方、通る条件

| # | 回数（VM ごと） | 比べ方 | 通る条件（そうでなければ決めを見直す） |
|---|---|---|---|
| 1 MM-12 | `run.sh` の 4 つの install の時期 × 2 回と後ろの起動 1 回、UI テスト 4 件 × 2 回 | ログの `state at=...` の行を時期ごとに並べ、15 と 26 を比べる | **`didFinishLaunching` の中で `isFinishedLaunching` が偽**（真なら SW-18 の手がかりを替えるか、契約を `willFinishLaunching` までに絞る。利用者に知らせる）。コールドスタートで `main`・`willFinish`・`didFinish` に入れたものは `sw18Launch=true`、遅い install の最初のクリックは `sw18Launch=false` で `didReceive` は届く |
| 2 MM-3 | 2 回 | 取り消しの時刻と自分のアラートが閉じた時刻の差、`SAFETY` の行が無いこと | ホストが閉じた後、Timer の安全の閉じ方（`SAFETY`）に頼らずに自分が閉じる。完了（ログの `completion(cancelled) delivered now`）は取り消しの時点。ホストが先に閉じた変形では (b) の道（その場で `abortModal`）で閉じる |
| 3 MM-2 | 2 回 | `start ... latency=` の値、`MM2-1` の `start` が `MM2-0` の `return` より後か | 2 つ目は 1 つ目の戻りの後に始まる。眠った後の 3 つ目の latency が 0.1 秒を越えない（越えれば `CFRunLoopWakeUp` の効きを調べる） |
| 4 MM-4 | 1 回（2 回目は 1 回目と違う値が出たときだけ） | 部品 × 閉じ方ごとの `response=` の値を表にする | Swift の設計書 8.1.5 の表の前提（自分の `abortModal` は -1001、`stopModal` は -1000、パネルの window を閉じたときの値）が成り立つ。違う値は 8.1.5 を直してから C2 に入る |
| 5 MM-5 | 2 回 | 同じ回と 0.3 秒の間で、見える popover の数と `didChoose` の行 | 結果を記録する（どちらでも SW-13 の「同時に 1 つ、2 つ目は断る」は成り立つ）。2 つ目で 1 つ目が黙って閉じ、完了が来ないなら、SW-13 の断り方を表示の前の確かめにすることをテストで固定する |
| 6 MM-11 | 2 回 | アラートの前・間・後の popover の数、`didChoose` の行、ピッカーの基点の window の名前 | 11a でピッカーが閉じて `didChoose(nil)` が来るなら、逆向きを「待つ」にした理由が成り立つ。11b で基点がアラートの window なら、6.3.1 の「モーダルの window を基点にしない」が要る |
| 7 MM-13 | 3 件 × 1 回（各前に `ncreset.sh`） | `PROMPT shownWhileBackground=` と、ログの `answer` と `status`、2 回目の要求の答え | 後ろからの要求でも問い合わせが出て、許可・拒否が届く（出なければ MP1-12 を決め直し、権限の要求も前面を求める案を利用者に尋ねる）。2 回目の要求は system の答えが返る |
| 8 1a-11 | 8 件 × 1 回 | 読み方ごとの `PROMPT shown=`、ログの `result` の行（結果・エラー・`longestMainGap`） | 5.15 の表の「確認が出うるか」の列が、`detectPatterns`・`detectMetadata`・`accessBehavior` は出ない、`detectValues`・`string` は出る、になる。拒否のエラーの domain と code を記録し、`ClipboardError` のどの case に写すかを決める。保留の間に main が止まるか（`longestMainGap`）を記録し、SW-15 の取り消しの要る範囲を確かめる |
| 9 1a-5 | 1 回 | 4 つの組の出力と終わりの状態 | コマンドラインのツールでは `bundleIdentifier=nil` で、`--touch-center` で止まる（終わりの状態が 0 でない）。`.app` の中では `bundleIdentifier` があり、止まらない。MP1-7 の見分け方を `bundleIdentifier` で足りるか決める |
| 10 1a-4 | 署名の組は 1 回、パネルは 1 回、入れ直しは 1 回 | 組ごとの `open` の終わりの状態と `dlopen` の行、実効の entitlement。パネルの 4 つの読みの行 | ad-hoc（Hardened Runtime なし）と sandbox は起動する。ad-hoc＋Hardened Runtime は Library Validation で起動しない見込み（1a-9 の M-11 と同じ）、`disable-library-validation` を足すと起動する。sandbox でパネルで選んだファイルは、そのプロセスの間は読める。入れ直しの後は読めない（MP1-16 の「パスだけ、プロセスの間」の前提）。前提が崩れれば MP1-16 の B（bookmark）を決め直す |
| 12 1a-3 | 1 回 | 3 つの置き方の `runs` の行 | 3 つとも起動する（`@loader_path/../../..` で兄弟を解ける） |

**この段取りで流さないもの**: 1a-4 の「同じ Team の Apple Development の証明書で署名した正の例」。利用者の証明書と、この Mac での毎回の許可が要る（`agent-rules/device-testing.md`）。2c の Unity の確かめで、向こうの利用者の許可を得て確かめた形（1a-9 の M-11: 同じ Team＋`allow-jit` で起動した）を正の例として引用し、ここでは ad-hoc の組だけを流す。

## 4. この Mac で済ませたこと（組み立てと静的な確かめだけ。区分 1）

| 確かめ | 結果 |
|---|---|
| 試作の Swift のソース 7 つ（MM-12、MM-2〜4、MM-5・11、1a-11 の読み手と書き手、MM-13、1a-4、1a-5）を Xcode 26.3 と 26.6 で組む | どれも組めた（警告 0。`--build-only` で、署名と登録はしていない） |
| UI テストの 4 つのファイルの型検査（Xcode 26.3、XCTest） | どれも通った |
| shell の script の構文（`zsh -n`） | 通った |
| **1a-1**（静的）: 1a-9 の雛形を Xcode 26.6 で組み、`check.sh` | `Versions/A/Headers/NativeToolkitC/` に置き、最上位の `Headers` は `Versions/Current/Headers` への symlink、module map あり、Swift のモジュールと `-Swift.h` を配っていない。include の形: `<NtkProbeMacCApi/NativeToolkitC/Common.h>`（framework）・`<NativeToolkitC/Common.h>`（`-I` で `include/` の写し）・`@import NtkProbeMacCApi;` は組めた。`<NativeToolkitC/Common.h>` を `-F` だけで書く形は組めない（第 1 部 G-5 のとおり。マニュアルに `-I` の形を書く） |
| **1a-3**（静的）: 同じ `check.sh` | capi の rpath は `/usr/lib/swift`・`@executable_path/../Frameworks`・`@loader_path/../../..`。3 つの置き方の `.app` を作り、`ditto` で写した framework の `Versions/Current` の symlink が残った。起動は VM で（`--run`） |
| **1a-2**: `1a2-interface/check.sh`（HEAD `7f2861a2` の `MacLibrary` を Xcode 26.6 で Release・library evolution で組む） | Xcode 26.3 で arm64 と x86_64 の interface の型検査が通り、26.3 で組んだ利用者のコード（`import MacLibrary`）も 2 つのアーキテクチャで組めた。**1a-2 は今の公開面で済んだ**。1b の後に同じ script を C7 で流す |

組み立ての物と雛形の出力は scratchpad に置き、リポジトリには入れていない。

## 5. 見込みの時間

| 段 | 15 の VM | 26 の VM |
|---|---|---|
| 写しと組み立て（試作 7 つ、雛形の写し、UI テストのビルド） | 約 15 分 | 約 15 分 |
| MM-2〜4（2 回） | 約 4 分 | 約 4 分 |
| MM-5・11（2 回） | 約 2 分 | 約 2 分 |
| MM-12（`run.sh` と UI テスト 4 件 × 2） | 約 15 分 | 約 15 分 |
| MM-13（3 件、各前に `ncreset.sh`） | 約 6 分 | 約 6 分 |
| 1a-11（8 件） | 約 12 分 | 約 12 分 |
| 1a-5、1a-4、1a-3 の起動 | 約 10 分 | 約 10 分 |
| 計 | 約 65 分 | 約 65 分 |

VM の入れ替え（止めて起こし、資格を確かめる）を足して、**全体で約 2 時間 30 分**。UI テストの読み方（通知センターの問い合わせ、貼り付けの確認、パネルの中のファイル）は初回に木を読み直して直すことがあり、その分は 30 分〜1 時間ほど延びうる。

## 6. 記録と後の扱い

- 結果はこのファイルの後ろに「7. 結果」の章を足して書く（VM の版、回ごとの表、通る条件の合否）。ログの写しはリポジトリに入れない（試作の記録に私物は無いが、パスは伏せる）
- 通る条件を満たさない項目は、決めの見直しの案を添えて親に返す（SW-18・SW-4 の (c)・SW-13・SW-26・MP1-12・MP1-16・MP1-17）
- すべて満たしたら、Swift の設計書と第 1 部の「条件付き」の行を「確定」に書き換える（親がまとめてコミットする）

## 7. 結果

### 7.1 MM-12（15 の VM、`run.sh` の部分。2026-11-29 夕方、VM の時刻で 09:2x UTC）

- 環境: `ntk-macos-15-new`（15.8.3、24H241、Xcode 26.3）。試作は `6ea81ea2` 以降の `results/probes/1b-pre/` を `tar` で写し、`common/build-app.sh` で組んだ（ad-hoc）。`run.sh` の 4 つの install の時期 × 2 回と、後ろでの起動（`open -g`）1 回の計 9 回。UI テスト（クリックでのコールドスタート）の部分はまだ

| 時点 | `isFinishedLaunching` | `NSApp.isRunning` | 9 回の内訳 |
|---|---|---|---|
| `main`（`NSApplication.shared` の前） | false | false（`NSApp` 無し） | 9 回とも同じ |
| `NSApplication.shared` の直後 | false | false | 9 回とも同じ |
| `willFinishLaunching` の中 | false | true | 9 回とも同じ |
| **`didFinishLaunching` の中** | **true** | true | **9 回とも true** |
| `didFinishLaunching` の次の回、最初の `didBecomeActive` の後、遅い時点（3 秒後） | true | true | 9 回とも同じ |

- install の時期ごとの `install at=... isFinishedLaunching=` も同じ: `main`・`willFinish` は false、`didFinish`・`late` は true
- 後ろでの起動（`-g`）: `willFinishLaunching` と `didFinishLaunching` では `isActive=false`、値は上と同じ
- **通る条件を満たさない**: 段取りの条件は「`didFinishLaunching` の中で `isFinishedLaunching` が偽」だが、15.8.3 では `didFinishLaunching` の中ですでに真になる。偽なのは `willFinishLaunching` まで。SW-18 の手がかりを替えるか、契約を `willFinishLaunching` までに絞るかを決め直す（利用者に知らせる）
- **決め（親、2026-11-29）**: 起動のきっかけの判定を保証するのは `willFinishLaunching` まで（`main` を含む）に install したときだけ。`didFinishLaunching` 以降に install したときは、応答は届くが分類は保証しない（設計書はコードの側が直す）

### 7.2 MM-12（15 の VM、クリックでのコールドスタートの UI テスト 4 件 × 2 回）

- 試作の直し（2026-11-29、VM で流す前）: (1) 通知のクリックで起き直したプロセスには引数が無いので、前の起動の install の時期とログの場所を `UserDefaults` に残し、引数の無い起動はそれを使う（`mm12-launch-state/main.swift`、`common/log.swift`。ログは `<前のログ>.relaunch`）。(2) 権限がすでにあると、投稿の直後に終わってしまい XCTest がアプリの起動を見届けられなかった（`has not loaded accessibility` で 2 件が落ちた）ので、投稿の 2 秒後に終わるようにした（バナーは投稿の 3 秒後）。直した後、8 件すべてが通った

| install の時期 | 起き直したプロセスの `didReceive` | `installedFinished` | `sw18Launch` | 2 回とも |
|---|---|---|---|---|
| `main` | `didFinishLaunching(launchKey=true)` と同じ時点、最初の `didBecomeActive` の前 | false | **true** | 同じ |
| `willFinish` | 同上 | false | **true** | 同じ |
| `didFinish` | 同上（install の直後） | true | false（分類は保証しない側。応答は届いた） | 同じ |
| `late`（起動の 1 秒後に install、アプリは後ろ） | 届いた（`becameActive=0`、`isActive=false`） | true | **false**（ふつうのクリックを起動と誤らない） | 同じ |

- 決めのとおり: `main`・`willFinish` で入れた形は起動のきっかけに分類され、`didFinish`・`late` でも応答そのものは届いた
- 気づいたこと: コールドスタートでは `didFinishLaunching` の `userInfo` に `NSApplication.launchUserNotificationUserInfoKey` があった（`launchKey=true`。ふつうの起動では false）。`didFinishLaunching` 以降に install したときの手がかりの候補（保証の外として、設計書で扱うかはコードの側の判断）

### 7.3 MM-2・MM-3・MM-4（15 の VM、2 回。2 回は時刻のほかに同じ）

- **MM-2**: 2 つ目（`MM2-1`）は 1 つ目の `return` の 0.008 秒後に始まった（受け付けからの待ちは 0.67 秒で、1 つ目が開いていた間）。眠った後の 3 つ目（`MM2-2`）の受け付けから始まりまでは 0.0001〜0.0003 秒（0.1 秒を越えない）。別のスレッドからの受け付けも 0.0003 秒。**通る**
- **MM-3**: ホストのアラートが上にある間の取り消しは、完了をその時点で返し（`completion(cancelled) delivered now; oursFront=false`）、ホストが閉じた 0.02 秒後に observer が自分を閉じた（`SAFETY` 無し、取り消しから 1.51〜1.52 秒）。ホストが先に閉じた変形は、取り消しの時点で前面が自分で（`oursFront=true`）、その場で閉じた（0.003〜0.006 秒）。**通る**
- **MM-4**（alert・`NSOpenPanel`・`NSSavePanel` で同じ値）:

| 閉じ方 | `runModal` の戻り値 |
|---|---|
| 自分の `abortModal` | -1001（abort） |
| ホストの `abortModal` | -1001 |
| `stopModal` | -1000（stop） |
| `stopModal(withCode: 4242)` | 4242 |
| window を閉じる | **閉じても `runModal` は終わらなかった**。4 秒後に安全の Timer の `abortModal` で -1001（3 つの部品とも、2 回とも） |

- MM-4 の前提のうち、abort が -1001、stop が -1000 は成り立つ。**「window を閉じたときの値」は、window を閉じるだけでは `runModal` が戻らない**（8.1.5 の表のその行は「戻らない。閉じ方として使えない」に直すのが要る。コードの側へ）

### 7.4 MM-5・MM-11（15 の VM、2 回）

- **MM-5**: 同じ回に 2 つ出すと、見える popover は 1 つ。どちらかにすぐ `didChoose(nil)` が来て（1 回目は 2 つ目、2 回目は 1 つ目。**どちらに来るかは決まっていない**）、残りは `close()` のときに来た。0.3 秒の間を置くと、2 つ目が出たときに 1 つ目が閉じて `didChoose(nil)` が来た。どの形でも、2 つとも完了は来た（黙って閉じたものは無い）
- **MM-11a**: ピッカーが開いている間にアラートを出すと、ピッカーが閉じて `didChoose(nil)` が来た（アラートが開く前、popover は 0）。逆向きを「待つ」にした理由が成り立つ
- **MM-11b**: アラートの間に出したピッカーは、基点の window が名前の無い window（キーの window がモーダル、`keyIsModal=true`。アラートの window）になり、アラートの間 popover が 1 つ見え、アラートが閉じたときに閉じて `didChoose(nil)` が来た。**6.3.1 の「モーダルの window を基点にしない」が要る**

### 7.5 MM-13（15 の VM、3 件 × 1 回、各前に `ncreset.sh`）

| テスト | 問い合わせ（アプリは後ろ） | 答え | 状態 |
|---|---|---|---|
| 許可 | 出た（`shownWhileBackground=true`、probe は後ろ） | 2.68 秒後に `granted=true` | `authorized`（2） |
| 拒否 | 出た | 2.60 秒後に `granted=false`、`UNErrorDomain` 1（`Notifications are not allowed for this application`） | `denied`（1） |
| 許可の後に options を足してもう一度 | 出た（1 回目） | 1 回目は許可。2 回目（options 6 → 7）は問い合わせなしに 0.00 秒で `granted=true` | 2 回とも `authorized` |

- アプリが後ろにいても問い合わせは通知センターに出て、許可・拒否が届いた。2 回目の要求は system の答えがすぐ返った。**通る**（MP1-12 は今のまま）

### 7.6 1a-11（15 の VM、8 件 × 1 回）

- 試作の直し（2026-11-29）: 15.8.3 では確認は読み手のプロセスの中のダイアログ（`Dialog`、label `alert`）で、ボタンの文字は label ではなく title（`Allow Paste`、`Don’t Allow Paste`）にあった。1 回目は見つけられず（8 件とも `shown=false`、値を読む 5 件は完了しないまま終わった）、`uitest/Clip1a11Tests.swift` の述語を `label IN %@ OR title IN %@` に直して流し直した

| 読み方 | 確認 | 答え | 結果 | 完了までの時間 | `longestMainGap` |
|---|---|---|---|---|---|
| `accessBehavior` | 出ない | - | 値 1（ask。1 回目の回では最初 0 だった） | 0.010 秒 | 0.18 秒 |
| `detectPatterns` | 出ない | - | 3 つの pattern | 0.012 秒 | 0.20 秒 |
| `detectMetadata` | 出ない | - | **エラー `NSCocoaErrorDomain` 67587**（確認なしに失敗） | 0.008 秒 | 0.17 秒 |
| `detectValues` | **出た** | 許可 | link 1、phone 1、URL あり | 1.48 秒 | 0.17 秒 |
| `detectValues` | 出た | 拒否 | エラー `NSCocoaErrorDomain` 67587 | 1.56 秒 | 0.16 秒 |
| `detectValues` | 出た | 5 秒保留してから許可 | 値あり | 6.47 秒 | 0.19 秒 |
| `string(forType:)` | **出た** | 許可 | 41 文字 | 1.45 秒 | 0.17 秒 |
| `string(forType:)` | 出た | 拒否 | `nil`（エラーは無い） | 1.47 秒 | 0.18 秒 |

- 5.15 の表の「確認が出うるか」は、`detectPatterns`・`detectMetadata`・`accessBehavior` は出ない、`detectValues`・`string` は出る、のとおり。**通る**
- 拒否のエラーは `NSCocoaErrorDomain` 67587（`detectValues`）。`string(forType:)` はエラーを返さず `nil`。`detectMetadata` は確認なしに同じ 67587 を返した（この合成の値に metadata が無いためか、拒否と同じ扱いかは分けていない）。どの `ClipboardError` に写すかはコードの側で決める
- 保留の間も main は止まらなかった（50 ms の Timer の最長の間は保留なしと同じ 0.16〜0.20 秒。保留の 6.5 秒の間に 152 回動いた）

### 7.7 1a-5・1a-4・1a-3（15 の VM、1 回）

- **1a-5**: コマンドラインのツールは `bundleIdentifier=nil`、`bundleURL` の拡張子なし、`CFBundlePackageType=nil`。`--touch-center` で `UNUserNotificationCenter.current()` が `NSInternalInconsistencyException`（`bundleProxyForCurrentProcess is nil`）で止まった（終わりの状態 134）。`.app` の中の実行ファイルは `bundleIdentifier` があり、`APPL`、止まらない。**通る**（`bundleIdentifier` が nil かで足りる）
- **1a-4 署名の組**: ad-hoc は起動（2 つの framework の `dlopen` も成功）。**ad-hoc＋Hardened Runtime は起動しない**（dyld が `@rpath/NtkProbeMac.framework` の読み込みを断った。Library Validation）。それに `disable-library-validation` を足すと起動。sandbox は起動。sandbox＋Hardened Runtime（`disable-library-validation` なし）は Hardened Runtime と同じく起動しない。見込みのとおり
- **1a-4 パネル**: sandbox でパネルで選んだファイルは、すぐ・次の回・5 秒後に読めた。入れ直しの後（パスだけを残し、bookmark なし）は `NSCocoaErrorDomain` 257（読む権限なし）で読めなかった。MP1-16 の「パスだけ、プロセスの間」の前提のとおり。**通る**
- **1a-3**: 3 つの置き方（`Frameworks` に 2 つ、C ABI だけ `PlugIns`、2 つとも `PlugIns`）がどれも起動した（`version=0x00020000`）。`Versions/Current` の symlink も残った。1a-1 の静的な確かめも VM で同じ結果。**通る**

### 7.8 26 の VM（26.6.2、25G83、Xcode 26.6）

15 と同じ試作・同じ回数を流した。15 との違いは次のとおりで、ほかは時刻を除いて同じだった。

- **MM-12**: `run.sh` の 9 回とも、`didFinishLaunching` の中の `isFinishedLaunching` は真、`willFinishLaunching` まで偽（15 と同じ）。UI テスト 4 件 × 2 回はすべて通り、`main`・`willFinish` は `sw18Launch=true`、`didFinish`・`late` は `sw18Launch=false` で応答は届いた。コールドスタートの 6 回とも `launchKey=true`
- **MM-2〜4**: 15 と同じ（2 つ目は 1 つ目の戻りの後、眠った後の latency 0.0002 秒、MM-3 は 1.51 秒と 0.005 秒、MM-4 の値も同じで、window を閉じても `runModal` は終わらない）
- **MM-5・11**: 同じ回の 2 つのピッカーで先に `didChoose(nil)` が来るほうが 15 と逆になった（26 は 2 回とも 1 つ目）。15 の 2 回でも入れ替わったので、どちらに来るかは決まっていない、と読む。MM-11a・11b は 15 と同じ
- **MM-13**: 0a の `ncreset.sh` は 15 の `com.apple.ncprefs` を書くので、26 では権限が戻らず、1 回目の回は拒否と 2 回目の要求のテストで問い合わせが出なかった（すでに許可のまま）。26 は通知の設定が usernoted の group container にあるので、ランナーの 26 の消し方（`defaults export` → `apps` から外す → `defaults import` → usernoted と NotificationCenter を起こし直す）を VM の中の一時の script で行って流し直し、3 件とも 15 と同じ結果になった（後ろでも問い合わせが出て、許可・拒否が届き、2 回目は system の答えがすぐ返る）
- **1a-11**: 15 と同じ（確認は `detectValues`・`string` だけ、拒否は 67587 と `nil`、`detectMetadata` は確認なしに 67587、保留の間も main は止まらない。最長の間は 0.18〜0.29 秒）。`accessBehavior` の値は 0（15 は 1。15 では 1 回目の回の後に 1 になっていた）
- **1a-5・1a-4・1a-3**: 15 と同じ

### 7.9 まとめ（通る条件）

| # | 項目 | 15 | 26 | 判定 |
|---|---|---|---|---|
| 1 | MM-12 | `didFinishLaunching` の中で `isFinishedLaunching` が真 | 同じ | **条件を満たさない → 親が決め直した**（保証は `willFinishLaunching` まで。その形では分類も応答も確かめたとおり） |
| 2 | MM-3 | 通る | 通る | 通る |
| 3 | MM-2 | 通る | 通る | 通る |
| 4 | MM-4 | abort -1001・stop -1000 は成り立つ。window を閉じても `runModal` は終わらない | 同じ | **8.1.5 の「window を閉じたときの値」の行を直す要がある**（コードの側） |
| 5 | MM-5 | 1 つだけ見え、2 つとも完了は来る。どちらに先に来るかは決まらない | 同じ | 記録（SW-13 の「同時に 1 つ、2 つ目は断る」は成り立つ） |
| 6 | MM-11 | 11a は閉じて `didChoose(nil)`。11b は基点がアラートの window | 同じ | 逆向きを「待つ」理由は成り立つ。6.3.1 の「モーダルの window を基点にしない」が要る |
| 7 | MM-13 | 通る | 通る（26 の消し方で） | 通る |
| 8 | 1a-11 | 通る（拒否は 67587 / `nil`） | 同じ | 通る（`ClipboardError` への写し方はコードの側） |
| 9 | 1a-5 | 通る | 通る | 通る（`bundleIdentifier` で足りる） |
| 10 | 1a-4 | 見込みのとおり | 同じ | 通る |
| 12 | 1a-3 | 通る | 通る | 通る |

- 試作の直し（リポジトリの `results/probes/1b-pre/` の中。コミットは親）: `common/log.swift` と `mm12-launch-state/main.swift`（引数の無い起き直しと、投稿の 2 秒後に終わる）、`1a11-clipboard-privacy/uitest/Clip1a11Tests.swift`（ボタンの title も見る）。26 の MM-13 の消し方は VM の中の一時の script で、リポジトリには入れていない（`ncreset.sh` を 26 に合わせるかは親の判断）
- 両方の VM の作業用のフォルダー、試作の `.app`、試作の通知の設定・`defaults`・container、試作の落ちた記録は消した

### 7.10 `ncreset.sh` を 26 に合わせた（2026-11-29 夜）

- `results/probes/0a-uitest-spike/scripts/ncreset.sh`: 26 以上では usernoted の group container の設定から外す（`defaults export` → `apps` から外す → `defaults import` → usernoted と NotificationCenter を起こし直す。0d のランナーの 26 の戻し方と同じ形）。15 は前と同じ `com.apple.ncprefs` を書く。VM の外では動かない（`kern.hv_vmm_present` を見る）
- 確かめ: 26 と 15 の VM で 1 回ずつ、MM-13 の許可のテストで許可を与えた後に `ncreset.sh` で戻し（26: apps 63 → 62、15: 60 → 59）、続く拒否のテストで問い合わせがまた出て、拒否が届いた（`UNErrorDomain` 1、状態 `denied`）
