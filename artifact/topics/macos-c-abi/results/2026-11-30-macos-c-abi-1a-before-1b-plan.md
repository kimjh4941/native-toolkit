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
