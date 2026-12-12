# macOS ライブラリ C ABI 実装設計書（第 1 部: スレッド・寿命・通知の delegate・前面・Dialog の状態機械）

## 基本情報

| 項目 | 内容 |
|---|---|
| 対象企画書 | `artifact/topics/macos-c-abi/plans/2026-11-22-macos-c-abi-plan.md`（以下「企画」）と `plans/2026-11-22-macos-c-abi-decisions.md`（以下「決定の文書」） |
| 対象段階 | 段階 1a の後、1b の前に第 1 部（この版。スレッド・寿命・入口の層・エラーの規則・文字列・通知の delegate・前面・Dialog の状態機械・貼り付け板のプライバシー・メモリ）。段階 2b の前に第 2 部（関数の一覧、企画 6 章の振る舞いの集合との対応表、エラーの表、付録 A のヘッダー） |
| 対象 OS | macOS 15.0 以降（D-15）。スライスは `macos-arm64_x86_64` の 1 つ（D-11） |
| 作成日 | 2026-11-30（下書き） |
| 状態 | **決定（2026-11-30、利用者。MP1-1〜MP1-22 はすべて推奨のとおり）**。条件付きだったもの（MP1-3・MP1-4・MP1-7・MP1-16・MP1-17・MP1-12・MP1-15・MP1-5）は、1b の前の測り（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章）ですべて確定した（12.3）。レビューは v1（`reviews/2026-11-30-macos-c-abi-design-review-v1.md`）と v2（`...-review-v2.md`。致命的 0 で閉じた）。指摘と直したことは 12 章 |
| ブランチ | `feature/NTKIT-19`（HEAD `4fb27ae3`） |
| 手本 | iOS の C ABI の設計書の第 1 部（`artifact/topics/ios-c-abi/designs/2026-10-31-ios-c-abi-c-abi-design.md`。以下「iOS 第 1 部」。提案は「iOS P1-n」）と第 2 部（`...-c-abi-design-part2.md`）、SH-13 のメモ（`2026-11-21-ios-c-abi-share-same-turn-design.md`） |
| 元にした記録 | 0a と 1a-前の作業の記録（`results/2026-11-22-macos-c-abi-stage0a-working-notes.md`。以下「0a の記録」）、1a-9 の申し送り（`results/2026-11-23-macos-c-abi-unity-handoff-1a9.md`）と雛形（`results/probes/1a9-unity-handoff/`）、1a-6 の測り直し（`results/2026-11-29-macos-c-abi-1a6-remeasure-plan.md`）、調査 b（iOS からの引き継ぎ。`results/2026-11-22-macos-c-abi-survey-b-ios-carryover.md`） |
| 後に続く文書 | Swift の API の補完の設計書（`designs/2026-11-30-macos-c-abi-swift-api-design.md`。以下「Swift の設計書」。提案は SW-n）、第 2 部、`unity-native-plugin` への 2c の申し送り |

- **`PLANNED_SYMBOLS_EXEMPT`**: この設計書は、まだ書かれていない C ABI と Swift の名前（`ntk_notification_install`、`MacLibraryCApi`、`Registration`、`CompletionOnce` など）を定める。名前が実装に存在するかの照合は、第 2 部と 2a の機械照合が受け持つ

## 0. この文書の読み方

| 印 | 意味 |
|---|---|
| D-n | 決定の文書 8.1 の決定。この文書では変えない |
| 1a-n | 決定の文書 8.2 の確かめ。1a-6〜1a-9 は済み。残りの時期は 4.4 の G-1（1a-4・1a-5 は 1b の前、1a-11 は C4 の前、1a-1〜1a-3 は 2b の前） |
| iOS P1-n / AC-n / AP-n / E-n | iOS 第 1 部と、そこが引き継いだ Android・Windows の決定。企画 3.2 の「そのまま引き継ぐ」に入るものは、macOS でも同じにする |
| **MP1-n** | **この文書が出した提案**。4.2 の表に、案・推奨・理由を置く |
| DM-n | iOS と意図して違うところ（4.3） |
| SW-n | Swift の設計書の提案 |

iOS 第 1 部と同じものは「写す」と書き、写す元の節を示す。この文書が中身を書くのは、macOS で決め直すもの（企画 3.2 の「macOS で決め直す」の行、決定の文書 8.6 のうち第 1 部の行）だけである。

### 0.1 約束の範囲

iOS 第 1 部 0.1 と同じく、**ホストと利用者が契約を守る場合**の振る舞いを約束する。macOS で足す契約:

| 契約（ホストがしないこと） | 守られなかったとき | 節 |
|---|---|---|
| ライブラリから受けた通知を、ライブラリへ転送し直す（iOS と同じ文言） | 最初の転送の呼び出しの中で同期に戻ってきたものだけ止める | 5.12 |
| 自分のモーダル（`runModal`）を、**`DispatchQueue.main.async` のブロックの中から**始め、その間にライブラリの完了を待つ | ホストのモーダルが開いている間、ライブラリの完了・イベント・`release` は閉じるまで遅れる（1a-6 の A。ライブラリは main キューに積むので、ホストが main キューを塞げば届かない）。失われはしない。ただし Dialog の取り消し（`ntk_dialog_cancel`）の完了と UI の終わりは main の run loop の block（common modes）で返すので、開いている間にも届く（C6b。Swift の設計書 20.4） | 1.3、5.6 |
| main の run loop を、common modes に入らない独自のモードだけで長く回す | ライブラリの Dialog とパネルが始まらない（MP1-13）。完了は main キューで届く | 5.13.2 |
| ライブラリの Dialog が開いている間に `abortModal` / `stopModal` を呼ぶ | Dialog の表の `CANCELED_BY_SYSTEM`（7）で完了する（MP1-14） | 5.13.2 |
| ライブラリの Dialog が開いている間に、その window を `close()` で閉じる | `runModal()` は終わらず（MM-4）、Dialog はモーダルのまま残り、完了は来ない。ホストは `abortModal` / `stopModal` か `ntk_dialog_cancel` で閉じる | 5.13.2 |
| ホストのモーダルが開いている間に Share を始める | ピッカーを出さずに Share の `SHOW_FAILED`（19）で完了する（MM-11b。Swift の設計書 6.3.1） | 5.13.3 |
| 貼り付けのボタンの view を main 以外で手放す | ライブラリの中では止まらない。手放すのと同時に届けている最中の 1 回が届きうる（0f の作業の記録 4.5） | Swift の設計書 3.4 |
| （ホストの契約ではない。システムのサービスの振る舞い）Share のサービスが結果を報告しない | 完了は来ず、その Share は進んでいるまま。以後の Share は `SHOW_FAILED`（19）で断られる。Dialog とパネルは止まらない（Share はピッカーが閉じた時点で表示の枠を返す。1b のレビュー v1）。26 で確かめた Mail と Copy は報告した（MM-6）。時間では切らない（MP1-19） | 5.13.1 |
| （同上）Share のサービスが結果の後にもう 1 度報告し、それが次の Share のサービスが受けた後に来る | 次の Share の結果と見分けられない（結果は object でなく要求の段階で受けるため。MM-6 で object は毎回別）。次の Share がその報告で終わりうる | 5.13.1、MP1-19 |
| bundle を持つ `.app` の外（コマンドラインのツール、デーモン。`Info.plist` を埋め込んだツールも）で通知の関数を呼ぶ | 落ちずに `NOT_SUPPORTED` を返す（MP1-7）。見分けは bundle id があり main bundle が `.app` であること（1b の C7。`xctest` は bundle id を持つが `.app` でなく、通知センターに触れると止まった）。ほかの機能は確かめない（決定の文書 8.4） | 1.4 |

## 1. 利用者が最初に知ること

### 1.1 Windows・Android・iOS と同じもの

企画 3.2 の「そのまま引き継ぐ」をすべてそのまま使う: 名前（`ntk_*`）、エラーの番号の規則と OS をまたいだ表（`scripts/common/c_abi_error_numbers.json`）、UTF-8 と U+FFFD、真偽値、0 で埋めた既定値、ハンドル、`struct_size`、`user_data` と `release` の規則、`_free(NULL)`、`ntk_version()`、公開ヘッダーの形、64 ビットの要求の ID、スレッドの規則、Dialog は非同期だけ、`release` の状態機械、ブリッジを 1 つずつ写さない、値の補正をしない。iOS で決めた形: `@c @implementation` の入口、`EXPORTED_SYMBOLS_FILE`、2 つの dynamic の xcframework、`ntk_last_system_code()` は常に 0、`ntk_notification_install` の契約（main からの同期の例外、冪等、`WRONG_THREAD`）、通知の delegate の転送の形（iOS 第 1 部 5.12）、`os.Logger` の subsystem とカテゴリの決め方。

### 1.2 macOS の前提（企画 3.1）

| 前提 | 理由 | 成り立たない使い方 |
|---|---|---|
| AppKit のアプリ（`NSApplication` が動き、bundle id を持つ `.app`）の中で呼ぶ | AppKit の表示と `UNUserNotificationCenter` が要る | コマンドラインのツール、デーモン、App Extension。通知の関数は `NOT_SUPPORTED`（MP1-7） |
| 2 つの framework を `Contents/Frameworks` に埋め込み、アプリの ID で署名する（Embed & Sign） | どちらも dynamic で、配る framework は署名しない（D-18） | 署名し直さない組み込み |
| Hardened Runtime なら、アプリと framework を同じ Team で署名する | Library Validation（ad-hoc＋Hardened Runtime は起動しない。1a-9 の M-11） | 開発中の ad-hoc＋Hardened Runtime |
| 最小 macOS 15.0、Xcode 26.3 以上（Swift の API を使うとき） | D-15、D-16 | |
| 自分が作っていないスレッドからのコールバックを受けられる | 完了は main キューから非同期（D-6） | Dart の `NativeCallable.isolateLocal`。Unity は `[MonoPInvokeCallback]` |
| C ABI の Dialog・パネル・Share は、前面（active で、見える key / main window がある）のときに呼ぶ | C の受け口は前面を確かめる `.foreground` を渡す（MP1-11）。Swift の今の口と新しい口の既定は、Dialog とパネルでは window を求めない（Swift の設計書 SW-1。レビュー v1 の Claude A-1・Codex A-4） | window の無いアプリ（メニューバーだけ）からの C の Dialog・Share（`NOT_FOREGROUND`）。Swift の口なら Dialog は出せる |
| 通知を使うなら、ホストのネイティブのコードが main で `ntk_notification_install` を呼ぶ。コールドスタートの応答を起動のきっかけと分類させるなら `applicationWillFinishLaunching` まで（`main` を含む）に呼ぶ | D-4 A、Swift の設計書 SW-18（MM-12） | ネイティブのコードを持たない組み込み。Unity は `Main.cpp` に足す（10 章） |

### 1.3 スレッドと完了の規則（D-6 A）

iOS 第 1 部 1.3 を写す: 関数はどのスレッドから呼んでもよい（例外は `ntk_notification_install`）。受け付けた後の完了・イベント・`release` は、いつも main キューへ非同期に（関数の中では呼ばない。main から呼ばれても積む）。入口で受け付けなかったときの `release` は、呼び出し元のスレッドで関数が戻る前に呼ぶ。どの関数も main を待たない。

macOS で足すこと:

1. **ライブラリの Dialog とパネルが開いている間も、完了・イベント・`release` は届く**（D-8 A'。Swift の設計書 SW-3）。完了の中から次の Dialog を呼んでよい（閉じるまで待ってから開く）
2. **ホストが自分のモーダルを `DispatchQueue.main.async` の中から始めると、その間ライブラリの完了は遅れる**（0.1。1a-6 の A）。Unity のプレイヤーは `runModal` の間もループを回すが、main キューの完了は閉じた後に届いた（1a-9 の M-8）
3. Unity の C# は main で動き、完了は main で戻った後に届く（1a-9 の M-3・M-1）

#### 1.3.1〜1.3.4

iOS 第 1 部 1.3.1（ハンドルごとの約束）・1.3.2（コールバックの中と `release` のロック）・1.3.4（言語ごとの受け方）を写す。1.3.3（起動の途中と終わり）は、`UIApplicationMain` を `NSApplicationMain` / `PlayerMain` に、scene の切断を「無い」に読み替える。プロセスの終わり（`NSApp.terminate`）の後の完了は来ない（iOS と同じく約束の外）。

### 1.4 通知の delegate を入れる関数（D-4 A、D-7 B）

```c
/* Installs the library's notification delegate. Main thread only, synchronous. Idempotent. */
ntk_notification_error ntk_notification_install(void);
```

| 項目 | 約束 |
|---|---|
| 呼ぶ時期 | **起動のきっかけの判定を保証するのは、`applicationWillFinishLaunching` まで（`main` の中、`NSApplicationMain` / `PlayerMain` の前を含む）に呼んだときだけ**。`applicationDidFinishLaunching` 以降に呼んでも入り、通知の応答は届くが、コールドスタートの応答を起動のきっかけと分類しない（起動のきっかけの取得は「無し」を返す）。MM-12（15 の VM、9 回）で `NSRunningApplication.current.isFinishedLaunching` が `didFinishLaunching` の中で既に真で、それより前の呼び出しと見分けられないため（1b の前の測りの段取りの 7.1（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md`）。Swift の設計書 SW-18）。`NSApp` が無い時期に呼んでもよい（1a-9 の M-5 の形 2。MP1-5）。ヘッダーの文書とマニュアルに書く |
| スレッド | main だけ。ほかは `NTK_NOTIFICATION_ERROR_WRONG_THREAD`（16。iOS と同じ番号） |
| 冪等 | 2 回目からは何もせず `NONE`（iOS と同じ。入れ直しは iOS 第 1 部 5.12.6） |
| bundle の無いプロセス | `NOT_SUPPORTED`（3）を返し、`UNUserNotificationCenter.current()` を呼ばない（MP1-7）。受け口と `MacLibrary` の初期化（`MacNotificationManager.shared`、use case・proxy・installer の生成）も、検査の前に通知センターを取らない（Swift の設計書 SW-25。レビュー v1 の Codex A-3） |
| Unity | 書き出しの `Main.cpp` で `PlayerMain` の前に `NSApplicationWillFinishLaunchingNotification` の受け手を登録し、その中で呼ぶ（1a-9 の M-5 の形 1、M-7 でコールドスタートのクリックが 1 回届いた）か、`main` で直接呼ぶ（形 2）。どちらも保証の内。形 3（`didFinishLaunching`）は保証の外。書き出し直しで消えるので 2c で毎回入れ直す（10 章） |
| SwiftUI のアプリ | `@NSApplicationDelegateAdaptor` の `applicationWillFinishLaunching` で呼ぶ（`App.init` でもよい。`NSApp` が無い時期の扱いは MP1-5）。`applicationDidFinishLaunching` では保証の外 |

## 2. 設計目的

1. 企画 3 章の `MacLibraryCApi` の、OS をまたいで同じにする規則（1.1）と、macOS で決め直す規則（1.2〜1.4、5 章）を、第 2 部で関数を並べる前に決める
2. Swift の設計書が満たすべき条件（9.1）を出す
3. 2b の実装と 2a の照合が、iOS の土台（`IosLibraryCApi/Common`）の写し（D-1）で済むようにする

## 3. スコープ

### 3.1 第 1 部（この版）

スレッドと完了、寿命と `release`、入口の層、ビルドと公開シンボル、ヘッダーの置き場、エラーの規則、文字列、例外、通知の delegate、前面、Dialog の状態機械、Share の基点と見張り、貼り付け板のプライバシーの規則、sandbox のファイルの権利、ログ、メモリとサニタイザー、`unity-native-plugin` に渡すこと。

### 3.2 第 2 部（2b の前）

関数の一覧（企画 6 章の集合）、Dialog の C の名前と種類（決定の文書 8.6）、Share のサービスを名指しする口、エラーの表、戻り値の無い通知の操作を `_async` にするか、付録 A のヘッダー、`unity-native-plugin` に渡す対応表。

### 3.3 対象外

`canPerform`・`makePasteButton`・`showOpenDialog` の汎用の形（D-5）、ウィンドウに付くシート（D-8 の B）、macOS 27（D-21）、Developer ID と公証（D-18）。

## 4. 前提と決定

### 4.1 決定済みの前提

| 前提 | 出どころ |
|---|---|
| 一般の初期化の関数は作らない。通知を使うときだけ `ntk_notification_install` | D-4 A（1a-9 で確定） |
| 完了・イベント・`release` は main キューへ非同期 | D-6 A（1a-9 で確定） |
| 通知の delegate は前の delegate を覚えて転送する | D-7 B（1a-9 で確定） |
| Dialog とパネルは A'（GCD のブロックの外から `runModal`） | D-8 A'（1a-9 で確定） |
| Unity は書き出しのプロジェクトにリンクして `__Internal` | D-24 A（1a-9 で確定） |
| 2 つの dynamic の xcframework、版付きの構成の symlink を保つ、capi は `MacLibrary` を埋め込まない | D-9 |
| `@c @implementation`、`EXPORTED_SYMBOLS_FILE` で `_ntk_*` だけ | D-10、D-11 |
| `ntk_last_system_code()` は常に 0 | D-13 |
| 配る framework は署名しない。マニフェストは入れない | D-18 |
| どちらも 2.0.0 | D-19 |
| Share は main に積んで出してよい（mouseDown の外でも出る） | 1a-7、1a-9 の M-10 |

### 4.2 この設計書の提案（MP1-n）

| ID | 決めること | 案 | 推奨 | 理由 |
|---|---|---|---|---|
| MP1-1 | 入口の層のファイルの形 | A: **iOS P1-1 を写す（`<機能>Entry.swift` と `<機能>Receiver.swift`、`public` は入口だけ）** / B: 入口に検査を書く | **A**（写す） | 2a の照合（D-1）が iOS と同じ形を前提にする |
| MP1-2 | 受け口から `MacLibrary` への届き方 | A: **iOS P1-2 を写す（`import MacLibrary` の公開の API だけ）** | **A**（写す） | Swift の利用者に要る口と同じ（企画 4 章） |
| MP1-3 | 公開ヘッダーの置き場（D-10、1a-1） | A: **`Headers/NativeToolkitC/*.h`（版付きの構成の `Versions/A/Headers/NativeToolkitC/`）に置き、ビルドの段で最上位の `Headers` のリンクを作る（iOS と同じ include の形 `#include <MacLibraryCApi/NativeToolkitC/Common.h>`・`@import MacLibraryCApi;`）。1a-1 で、module map と利用者の `#include` が成り立つことを確かめてから確定** / B: `Headers/` の直下に置き、module map とインクルードの形を変える | **A**（1a-1 で確かめた。12.3） | 利用者の include の書き方を iOS と同じにでき、`Common.h` の `__has_include` の形（iOS DF-7）をそのまま写せる。版付きの構成で最上位のリンクが作られないのは、`create-xcframework` の前の archive の段の問題（企画 0 章）で、ビルドの段で作れば足りる見込み |
| MP1-4 | rpath（D-11、1a-3） | A: **capi の `LD_RUNPATH_SEARCH_PATHS` に `@loader_path/../../..` を足す（`Contents/Frameworks` 以外、たとえば `Contents/PlugIns` に置いても兄弟の `MacLibrary` を解ける）。1a-3 で両方の置き場から読めることを確かめた** / B: 足さない | **A**（1a-3 で確かめた。12.3） | 試作では足すと `Contents/PlugIns` から読めた（決定の文書 D-11）。足しても `Contents/Frameworks` の解き方は変わらない |
| MP1-5 | `NSApp` が無い時期の `ntk_notification_install`（決定の文書 8.6） | A: **受け付ける。delegate を入れ、起動の判定の受け手は `NotificationCenter.default` に登録する（`NSApp` を見ない）。起動の判定は Swift の設計書 SW-18 のとおり、install の時点の `NSRunningApplication.current.isFinishedLaunching`（偽なら判定する、真なら分類は「無し」）と、その後に受けた `didBecomeActive` で決める。起動のきっかけの分類を保証するのは `willFinishLaunching` まで（`main` を含む）に呼んだときだけ（1.4。MM-12 で確定）** / B: `NSApp` が無ければ `NOT_INITIALIZED` | **A** | 1a-9 の M-5 の形 2 で、`NSApp` が無い時期に入れても後で `PlayerApplication` になり、正常に動いた。B は Unity の `Main.cpp` で `main` から直に呼ぶ形を拒む。MM-12 で `isFinishedLaunching` は `main` と `willFinishLaunching` の中で偽、`didFinishLaunching` の中で真だった |
| MP1-6 | `NOT_INITIALIZED` を返す場面（iOS P1-6） | A: **iOS と同じ: 通知のイベントの受け手の登録と、起動のきっかけの通知の取得だけが、delegate がこのプロセスで一度も入っていないときに返す** | **A**（写す） | D-4 の契約が iOS と同じ |
| MP1-7 | bundle の無いプロセスの通知の関数（1a-5、D-4。**v2 で初期化の道を足した**。Codex A-3） | A: **全部の通知の関数が入口で bundle を確かめ、無ければ `NOT_SUPPORTED`（3）を返す（受け付けないので `release` は呼び出し元のスレッドで戻る前）。新しい番号は作らない。検査の前に通知センターを取る道を除く: 受け口は `MacNotificationManager.shared` に触れる前に検査し、`MacLibrary` も初期化で `.current()` を呼ばない（SW-25）** / B: 通知の機能に新しい番号（`UNAVAILABLE_IN_PROCESS`）を足す | **A** | 共通の番号で意味が足りる（「この環境ではできない」）。新しい番号は OS をまたいだ表（iOS P1-7）を増やす。今の `shared` は初期化で `NotificationRepositoryImpl()` を作り、既定の引数が `.current()` を評価するので、入口の検査だけでは落ちる。確かめ方は `Bundle.main.bundleIdentifier` が `nil` か（1a-5 で足りると確かめた: コマンドラインのツールは `nil` で `UNUserNotificationCenter.current()` が `NSInternalInconsistencyException` で止まり、`.app` の中では値がある。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章） |
| MP1-8 | main への積み方（iOS P1-4） | A: **iOS と同じ `DispatchQueue.main.async` と、ブロックの中の `MainActor.assumeIsolated`** / B: `CFRunLoopPerformBlock` | **A**（写す） | 状態機械（5.7）は積んだ順に動くことを前提にする（GCD の main キューは FIFO）。ライブラリの Dialog は A' で main キューを捌くので、A でも開いている間に届く。B にするとホストのモーダル（0.1）の間も届くが、`release` の順の保証が run loop の順に変わり、iOS の土台を写せなくなる（D-1 の写しの照合で許す差が増える）。**例外（1b の C6b、2026-11-29）: Dialog の取り消しの完了（`ntk_dialog_cancel`）と列の取り消しだけは B（`CFRunLoopPerformBlock` の common modes）で返す**（ホストが main キューの block の中から `runModal` に入っていても取り消しが届くように。Swift の設計書 20.4）。このため Dialog の取り消しの完了は、main キューに積んだほかの完了・`release` との間の順を約束せず、ホストのモーダル（の run loop の回）の中で届きうる（5.7。1b のレビュー v1、Claude B-1） |
| MP1-9 | 出力引数を書く時期（iOS P1-5） | A: **iOS と同じ（契約は Android と同じ。実装は積む前に書く）** | **A**（写す） | |
| MP1-10 | 例外（iOS P1-16） | A: **iOS と同じ: 利用者のコールバックは例外を外へ出してはならない。出した場合は定めない** | **A**（写す） | Swift は捕まえられない。AppKit の例外も同じ（`NSException` は `SIGABRT` で終わる見込み。1b で 1 回確かめる。4.4 の G-6） |
| MP1-11 | 「前面」の定義（決定の文書 8.6、iOS P1-11。**v2 で番号を機能ごとにし、window の選び方を足した**。Codex A-1・B-4） | A: **前面 = `NSApp.isActive` が真で、key window（ライブラリのモーダルの window とパネルでなく、`contentView` がある）か、無ければ main window（同じ条件）があり、その window が見えていて（`isVisible`）最小化されておらず、`isOnActiveSpace`。C ABI の受け口は Swift の `PresenterSelection.foreground`（SW-1）を渡すだけで、判定は `MacLibrary` の 1 か所（Swift の設計書 6.3.1 の表）。満たさなければ機能ごとの `NOT_FOREGROUND`（Dialog 8、Share 6、Notification 8。`scripts/common/c_abi_error_numbers.json`）** / B: window があれば前面（`isActive` を見ない） / C: `isActive` だけ | **A** | macOS のアプリは後ろにいても window を持つ（企画 3.2）。後ろから Dialog を出すと、アプリモーダルのアラートがほかのアプリの前に出ないまま入力を塞ぐ。Share は後ろから出すと popover が見えない。1a-9 の M-10 の雛形も後ろにいるときに Share の `NOT_FOREGROUND`（6）を返し、Unity で問題は無かった。別の Space にしか window が無いときも見えないので前面でない（`isOnActiveSpace`。MM-1 で確かめる） |
| MP1-12 | 前面を求める関数（**v2 で未測定を書いた**。Codex B-6、Claude C-3） | A: **Dialog・パネル・Share は前面を求める。通知の権限の要求は求めない（macOS の許可の問い合わせは通知センターの通知として出る。0a の記録 4.3）。設定の画面を開く関数も求めない** / B: iOS と同じく権限の要求も求める | **A** | 0a の 4.3: 問い合わせは `com.apple.notificationcenterui` の木に出る。ただし 0a は前面から要求した場合だけを見ており、**後ろから未決の権限を要求した場合も、MM-13（15・26）で問い合わせが通知センターに出て、許可・拒否が届いた**（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章）。マニュアルの注: 集中モードや通知の設定でバナーが出ないと、利用者は問い合わせに気づかない。答える前にアプリが終わると拒否になる（0a の 4.3） |
| MP1-13 | Dialog とパネルの状態機械（D-8 A'、決定の文書 8.6） | A: **Swift の設計書 SW-3・SW-4・SW-5 の形（5.13.2）。C ABI の受け口は要求の箱を受け付けの時点で作り、`MacLibrary` の `show(_:presenter:requestBox:completion:)` を呼ぶだけ。取り消し（`ntk_dialog_cancel`）は `cancel(_:)` を呼ぶだけ** / B: 受け口が自分の列を持つ | **A** | 決定の文書 D-1 の注（Dialog の出し方は `MacLibrary` の側で変わり、`Common/` の写しには入らない）。Swift の利用者と C の利用者に同じ契約を当てる（D-8 の「どの案でも、C ABI の入口 → 公開の Manager → 実際の表示の経路と、Swift の利用者が直に呼ぶ経路に同じ表示の契約」） |
| MP1-14 | Dialog の取り消しの完了とホストの介入（**v2 で完了と UI の終わりを分けた**。Codex B-1・A-5、Claude B-1） | A: **`ntk_dialog_cancel` で取り消した要求は、取り消しを main で受けた時点で `CANCELED`（6）で 1 回完了し `release` する（UI が閉じるのを待たない。iOS 第 1 部 5.7 と同じ。C6b（2026-11-29）から、取り消しの完了は main キューでなく main の run loop の block（common modes）で返す。ホストが main キューの block の中からモーダルに入っていても届く。Swift の設計書 20.4。main キューの完了との順は約束しない（MP1-8 の例外、5.7））。完了の後はヘルプのイベントも含め、その要求の利用者のコールバックを呼ばず、`user_data` を持たない。UI の終わりは `MacLibrary` の内部の状態で行い、前面が自分でない（ホストのモーダルが上）ときは前面に戻ったら閉じる（SW-4）。ライブラリは残ったモーダルを必ず閉じる。ホストが `abortModal` / `stopModal` で閉じたら `CANCELED_BY_SYSTEM`（7）で 1 回（SW-5。戻り値の表は Swift の設計書 8.1.5。window を閉じても `runModal` は終わらない（MM-4））。箱が閉じていれば戻り値にかかわらず `CANCELED`** / B: 前面が自分でなければ `ntk_dialog_cancel` が失敗を返す / C: 閉じられないときは完了だけ返して Dialog を残す | **A** | 取り消しが失われない（1a-6 の H2）。ホストのモーダルを閉じない（D-8 の基準 (2)）。C は取り消した Dialog がアプリの入力を塞ぎ続けるので許さない（v2 で、観測が漏れたときに C に下げる道を消した。Codex A-5） |
| MP1-15 | 同じ回の 2 つ目の表示（知見 2、iOS SH-13。**v2 で Share の番号を、v3 で Dialog と Share の順を直した**。Codex A-1・v2 B-2、Claude v2 B-1） | A: **Swift の設計書 SW-13 のとおり、Dialog・パネル・Share を 1 つの表示の列で扱い、表示の枠は同時に 1 つ（Dialog とパネルは `runModal` の戻りまで、Share はピッカーが閉じるまで。1b のレビュー v1 で直した。VM で測ってから確定する: Swift の設計書 20.4）。Dialog とパネルの 2 つ目は列で待ち、完了はそれぞれ 1 回。Share は同時に 1 つで、受け付けて完了していない Share（列の中、表示中、サービスが動いている間）があるときの 2 つ目は、受付の時点で Share の表の `SHOW_FAILED`（19）で 1 回（1b のレビュー v2）。Share のピッカーが開いている間の Dialog はピッカーが閉じてから開く。どれも「同じ回に続けて呼んだ 2 つ目にも完了がちょうど 1 回」をテストで固定する（DoD の SH-13 の行）** / B: Share は列に入れない | **A** | iOS の SH-13 の穴（2 つ目の完了が来ない）を最初の表で塞ぐ。逆向き（Share の間の Dialog）も同じ規則で決まる。同じ回の 2 つの popover は MM-5・MM-11 で確かめた（見えるのは 1 つ、完了は 2 つとも来るが順は保証しない。モーダルの window を基点にしない。12.3） |
| MP1-16 | sandbox のホストでのファイルの権利（決定の文書 8.6、1a-4） | A: **2.0.0 はパスだけを返す。パネルで利用者が選んだファイルは、sandbox のアプリでもそのプロセスの間は読み書きできる（Apple の App Sandbox の文書の「powerbox」の扱い。1a-4 で確かめた）。再起動の後に使う権利（security-scoped bookmark）は返さない。Share に渡すファイルも、ホストが読めるパスであることをホストの責任にする** / B: 結果に bookmark のバイト列を足す | **A**（1a-4 で確かめた。12.3） | 1.x もパスだけを返している。bookmark は `struct_size` の規則で後から足せる。1a-4 でプロセスの間に読めないと分かれば、B を第 2 部の前に決め直す |
| MP1-17 | 貼り付け板のプライバシーの規則（決定の文書 8.6） | A: **5.15 の表のとおり、読み出しの種類ごとに「内容を読むか」「確認が出うるか」「拒否のエラー」を約束する。Clipboard の関数は完了で返す（main を待たない。iOS DF-15 と同じ）。`accessBehavior` は今の値を返すだけで、個々の読み出しの結果を約束しない** / B: 読み出しを同期で返す | **A** | `MacClipboardManager` は `@MainActor` で、C ABI は main を待てない（D-6）。確認を保留している間も main は止まらない（1a-11 で確かめた。5.15） |
| MP1-18 | Share の基点（決定の文書 8.6） | A: **2.0.0 の C ABI は基点を受けない。いつも前面の window の contentView 全体（今の既定）。Swift の利用者は `ShareAnchor`（SW-10）で選べる** / B: window の座標の矩形を受ける | **A** | 1a-9 の M-10 で既定で出た。`struct_size` の規則で後から足せる（iOS P1-13 と同じ考え） |
| MP1-19 | Share の見張り（企画 1.4。**v2 で型と番号を直した**。Claude A-2・Codex A-1・A-2。**C6b（2026-11-29）で決め直した: MM-6 で前提（サービスの解放が結果なしの合図）が成り立たないため。Swift の設計書 SW-12 の A'（20.5）**） | **A'（決定、2026-11-29）: 見張りは無い。Share の結果は要求の段階（サービスが受けた `performing`）で受け、サービスの object の解放は合図にしない。時間では切らない。macOS の Share は `CANCELED_BY_SYSTEM`（20）を返さない（番号は Android・iOS と共通の表に残る）。利用者が閉じたのは `NONE` で `completed=false`（Share に `CANCELED` は無い。iOS 第 1 部 1.1）。結果を報告しないサービスと、前の要求のサービスの 2 度目の報告は契約の外（0.1）** / ~~A: 解放の見張りで `CANCELED_BY_SYSTEM`（20）~~ / B: 時間で切る | **A'** | iOS の知見 4（時間の見張りは本当の結果を上書きする）。新しい要求で前の要求を終える形は、遅い結果が次の要求に化けるので採らない（Swift の設計書 20.5 の C） |
| MP1-20 | C ABI のログ（iOS P1-18） | A: **`os.Logger`、subsystem は capi の bundle id `com.jonghyunkim.nativetoolkit.MacLibraryCApi`、カテゴリは機能名。privacy の規則は iOS と同じ** | **A**（写す） | D-12、D-13 |
| MP1-21 | 2 つの framework の版（iOS P1-19） | A: **同じ版の組だけを支える。capi は `BUILD_LIBRARY_FOR_DISTRIBUTION=NO`。`check_mac_dist.py` で 2 つの `CFBundleShortVersionString` を照らす** | **A**（写す） | |
| MP1-22 | メモリとサニタイザー（iOS P1-20） | A: **C ABI のテストを VM（15 と 26）で通常・ASan・TSan の 3 通りに流し、`test_mac.sh` につなぐ。この Mac では流さない（ホストのあるテストは画面と通知を使う。純粋な検査だけは単体テストの監査（U-29）に載せられるかを読む）** / B: この Mac でも流す | **A** | D-21 の見直し（この Mac では UI テストを流さない）と D-23 |

### 4.3 iOS と意図して違うところ

| ID | 項目 | iOS | macOS | 理由 |
|---|---|---|---|---|
| DM-1 | 前面 | 前面の `UIWindowScene` の key window | `NSApp.isActive` と key / main window（MP1-11） | AppKit の形。後ろでも window がある |
| DM-2 | 権限の要求の前面 | 求める | 求めない（MP1-12） | 問い合わせが通知として出る |
| DM-3 | Dialog の出し方 | `UIAlertController`（main を塞がない） | アプリモーダルの `runModal`（A'）。列と取り消しの確かめ（MP1-13・MP1-14） | D-8 |
| DM-4 | Dialog の種類 | alert・confirm・テキスト入力・ログイン・アクションシート | alert・confirm・開くパネル・保存のパネル（第 2 部で名前） | AppKit の部品 |
| DM-5 | Share の基点 | iPad だけ | 毎回要る。2.0.0 は既定だけ（MP1-18） | `NSSharingServicePicker` |
| DM-6 | 起動のきっかけ | 前面に出す応答だけ（U-6） | 後ろのアクションでの起動も含む（SW-18） | 1a-8 |
| DM-7 | install の時期の手がかりと保証の範囲 | `applicationState`。`didFinishLaunching` から戻るまでに入れれば判定する | install の時点の `isFinishedLaunching` と、その後に受けた `didBecomeActive`。起動のきっかけの分類の保証は `willFinishLaunching` まで（SW-18、MP1-5、1.4） | `NSApp.isActive` は `willFinishLaunching` で真。`isFinishedLaunching` は `didFinishLaunching` の中で真（MM-12） |
| DM-8 | bundle の無いプロセス | 当たらない | `NOT_SUPPORTED`（MP1-7） | コマンドラインのツールがありうる |
| DM-9 | ヘッダーの置き場 | 平らな framework の `Headers/` | 版付きの構成。最上位のリンクを作る（MP1-3） | macOS の framework の形 |
| DM-10 | rpath | 要らない | `@loader_path/../../..` を足す（MP1-4） | `Contents/PlugIns` に置く利用者 |
| DM-11 | Clipboard の確認 | 貼り付けのダイアログ（`UIPasteControl`） | 15.4 からの `accessBehavior` と確認（5.15） | 企画 3.2 |
| DM-12 | sandbox のファイル | 当たらない（ファイルのパネルが無い） | パスだけを返す（MP1-16） | |
| DM-13 | テストの場所 | シミュレーター | VM（MP1-22） | D-21 |

### 4.4 不足前提

| ID | 不足している前提 | 扱い |
|---|---|---|
| G-1 | 1a-1（ヘッダーの置き場）、1a-2（26.6 の interface を 26.3 で読む）、1a-3（rpath）、1a-4（署名と sandbox のファイル）、1a-5（bundle の無いプロセス）、1a-11（一般の貼り付け板の確認） | 時期を分ける（v2。Claude B-5、Codex C-2）: **1a-4・1a-5 は 1b の前、1a-11 は 1b の C4 の前、1a-1・1a-2・1a-3 は 2b の前**。結果で MP1-3・MP1-4・MP1-7・MP1-16・MP1-17 を確定する。1a-2 は配布の形の前提（今の interface。0f で両 Xcode の型検査は済み）と、1b で足した API の互換（C7 で、1 つのスライス `macos-arm64_x86_64` の arm64 と x86_64 の 2 つの interface を Xcode 26.3 で読む）を分けて確かめる |
| G-2 | 前の delegate への転送そのもの | 1b のテストと 2c の Unity（D-7 の確定の注） |
| G-3 | A' の列の 2 つ目の始め方、取り消しの (c) の観測 | Swift の設計書 14 章の MM-2・MM-3 |
| G-4 | 同じ回の 2 つの Share | Swift の設計書 MM-5。結果で MP1-15 を見直す |
| G-5 | `<NativeToolkitC/Common.h>`（Windows・Android と同じ書き方）を macOS の framework で使えるか | 2b の smoke で確かめる（iOS の G-3 と同じ） |
| G-6 | 利用者のコールバックの `NSException` が Swift のフレームを越えるとき | 1b で 1 回確かめる（iOS の G-8 と同じ） |
| G-7 | IL2CPP の `GameAssembly` の rpath（`LC_RPATH` が無いが解けた。1a-9 の M-2） | 2c で本物の 2.0.0 で確かめる |

## 5. 実装アーキテクチャ

### 5.1 成果物とフォルダ

企画 3 章の構成のとおり。`mac/MacLibraryCApi/`（`include/NativeToolkitC/` の `Common.h`・`Clipboard.h`・`Dialog.h`・`Notification.h`・`Share.h`、`MacLibraryCApi/Common/`（iOS の写し）、機能ごとの `Entry.swift` と `Receiver.swift`、`MacLibraryCApi.exp`）、`MacLibraryCApiTests/`、`MacLibraryCApiTestHost/`、`MacLibraryCApiUITestApp/`・`MacLibraryCApiUITests/`、`MacLibraryCApiSmoke/`。配布物は `mac-native-toolkit-2.0.0.xcframework` と `mac-native-toolkit-capi-2.0.0.xcframework`、`include/NativeToolkitC/*.h`。

### 5.2 公開ヘッダーと `Common.h` の照合

iOS 第 1 部 5.2 を写す。`Common.h` は OS ごとに写して 4 つの扱いで照らす（D-3）。`NTK_VERSION` は 2.0.0。機能のヘッダーの `Common.h` の include は iOS と同じ `__has_include(<MacLibraryCApi/NativeToolkitC/Common.h>)` の形（MP1-3）。

### 5.3 入口の層

iOS 第 1 部 5.3 を写す（MP1-1・MP1-2）。

### 5.4 ビルドの設定と公開シンボル

iOS 第 1 部 5.4 の設定（Release で `SWIFT_INSTALL_MODULE=NO`・`SWIFT_INSTALL_OBJC_HEADER=NO` など、Swift のモジュールと Swift 向けのヘッダーを配らない設定と、Debug のテストのための例外）をそのまま引き継ぐ。下の表は macOS の差と、確かめたい要の行（v2 で引き継ぐ範囲を書いた。Codex C-1）。

| 設定 | 値 | 出どころ |
|---|---|---|
| `EXPORTED_SYMBOLS_FILE` | `MacLibraryCApi.exp`（`_ntk_*` だけ） | D-11 |
| `BUILD_LIBRARY_FOR_DISTRIBUTION` | capi は NO、`MacLibrary` は YES | MP1-21 |
| `SWIFT_INSTALL_MODULE`・`SWIFT_INSTALL_OBJC_HEADER` | Release で NO（iOS 第 1 部 5.4 と同じ。`check_mac_dist.py` が配っていないことを照らす） | 企画 7.3 |
| `LD_RUNPATH_SEARCH_PATHS` | `@executable_path/../Frameworks @loader_path/../Frameworks @loader_path/../../..` | MP1-4（macOS の差） |
| `CODE_SIGNING_ALLOWED` | archive で NO | D-18 |
| ヘッダー | `Headers/NativeToolkitC/`、最上位のリンクをビルドの段で作る | MP1-3（macOS の差） |
| Objective-C の実行時のクラス名 | `@objc` で固定しない | D-11 |
| `SWIFT_VERSION` | 6.0、complete（C ABI の新しいコードは最初から Swift 6） | D-14 |

### 5.5 2a の照合

iOS 第 1 部 5.5 を写す。加えて D-1: `IosLibraryCApi/Common` と `MacLibraryCApi/Common` の写しの一致を照らし、OS ごとに違ってよいファイルは理由つきの表で許す（名前の置き換えのほか、今の見込みでは差は無い。MP1-8 で積み方を iOS と同じにしたため）。

### 5.6 スレッドの受け渡しの実装

iOS 第 1 部 5.6 を写す（MP1-8）。macOS で足す注: ライブラリの Dialog が開いている間は、A' で main キューが捌かれるので、受け口が積んだものも届く。ホストのモーダル（0.1）の間は届かず、閉じた後に積んだ順に届く。

### 5.7 寿命と `release`

iOS 第 1 部 5.7 の状態機械（受け付けた / 拒んだ / 取り消した / 終わった、と失敗の経路）をそのまま写す（決定の文書 8.6 の行）。取り消しは iOS と同じく、取り消しを main で受けた時点で完了と `release` を行い、UI の終わりを待たない（v2 で明記した。Codex B-1）。macOS で増えるのは `MacLibrary` の中の状態だけで、C の状態機械には差が無い:

| `MacLibrary` の中の状態 | C の状態機械での扱い |
|---|---|
| Dialog の「列の中」（受け付けたが始まっていない） | 「受け付けた」。取り消すと始めずに外し、`CANCELED` |
| Dialog の「取り消したが UI が残っている」（前面が自分でない） | 「取り消した」（完了と `release` は済み）。UI は `MacLibrary` が内部で閉じる。利用者のコールバックと `user_data` には触れない |
| Share の `choosing` / `performing` | 「受け付けた」 |

D-1 の写しの照合で許す差は増えない（状態機械は `Common/` の中で同じ）。

**Dialog の取り消しの完了の届き方（1b の C6b、レビュー v1 の Claude B-1）**: Dialog の取り消しの完了は main キューでなく main の run loop の block（common modes）で届く（MP1-8 の例外、MP1-14）。そのため (1) main キューに積んだほかの要求の完了や `release` との前後は約束しない（積んだ順と逆に届きうる）、(2) ホストが main キューの block の中から始めたモーダルの、その run loop の回の中で届きうる（ホストのハンドラーから見ると「自分のモーダルの中で別の要求の完了が来る」）。状態機械は取り消しの完了と `release` の前後に頼らない。**2b の確かめ**: C の状態機械のテストに、取り消しの完了が main キューの別の完了より先・後のどちらに来ても `release` がちょうど 1 回で `user_data` に二度触れないことの組を足す。

### 5.8〜5.11 コールバックの引数・文字列とバイト列・エラー・例外

iOS 第 1 部 5.8〜5.11 を写す。文字列の変換（`NSString` の対になっていないサロゲート、U+0000）は iOS の 5.9 と同じ（決定の文書 8.6）。例外は MP1-10。

### 5.12 通知の delegate（D-4・D-7）

iOS 第 1 部 5.12（持ち方、見分け方、転送の規則、1 回だけ通す包み、循環の防止、入れ直し、コールドスタートと保ち方、ほかのパッケージとの共存）を写す。置き換えるもの:

| iOS 第 1 部 | macOS |
|---|---|
| 5.12.7 の起動のきっかけの判定（P1-22） | SW-18: プロセスで最初の `didReceive` が最初の `NSApplication.didBecomeActiveNotification` より前なら起動のきっかけ。入れた時点で `didBecomeActive` を既に受けていれば起動のきっかけは無い（`NSApp.isActive` は見ない）。後ろのアクションでの起動も含む（DM-6）。判定は `didReceive` の中で同期に行う（main に積むと `didBecomeActive` の後になる。1a-8） |
| `UIApplication` の受け手の登録 | `NotificationCenter.default` に `NSApplication.didBecomeActiveNotification`（と `didFinishLaunchingNotification`）。`NSApp` が無い時期も登録できる（MP1-5） |
| `didFinishLaunching` の中とその後に入れた（`NSRunningApplication.current.isFinishedLaunching` が真。MM-12） | SW-18 の (2): 起動のきっかけの分類は「無し」（受け手の登録と取得は `NONE` で、起動のきっかけは無い）。イベントの配送は続ける。過去の `didBecomeActive` を受けていないので、最初のふつうのクリックを起動と誤らないため（Claude B-3、Codex B-5）。起動のきっかけの分類の保証は `willFinishLaunching` まで（1.4） |
| 5.12.8 Unity の通知パッケージとの共存 | Unity の macOS のプレイヤーは通知の delegate を持たない（決定の文書 D-4）。ほかのプラグインが後から上書きする構成は契約の外としてマニュアルに書く（Flutter の `FlutterAppDelegate` など。D-7） |
| bundle の検査 | MP1-7。install と全部の通知の関数 |

`didReceive` は Unity では `didFinishLaunching` の約 710 ms 後に来た（1a-9 の M-7）。`didFinishLaunching` の中で入れても応答は間に合って届くが、起動のきっかけとは分類しない（MM-12 の結果。1.4）。マニュアルは `willFinishLaunching` まで（`main` を含む）に入れる形を書く。

### 5.13 前面の扱い

#### 5.13.1 要求の箱と、表示の完了

iOS 第 1 部 5.13.1 を写す（受け付けの時点で箱を作って表示の口に渡す、取り消しは箱を閉じる、完了はちょうど 1 回）。macOS で約束する終わり方（番号は機能ごとの表。v2 で Share の番号を直した。Codex A-1）:

| 機能 | 終わり方 | 完了 |
|---|---|---|
| Dialog・パネル | ボタン・選んだ・選ばずに閉じた | 答え（`NONE`） |
| | `ntk_dialog_cancel` | `CANCELED`（6）。取り消しの時点で返す |
| | ホストの `abortModal`・`stopModal`（window を閉じても `runModal` は終わらない。MM-4） | `CANCELED_BY_SYSTEM`（7） |
| | 前面でない | `NOT_FOREGROUND`（8） |
| | 表示できなかったと分かった（`runModal` に入る前に表示の部品を作れなかった、など） | `SHOW_FAILED`（10）。パネルの `.abort` で原因が分からないときは、Swift の設計書 8.1.5 の既定で `CANCELED_BY_SYSTEM`（7） |
| Share | 選んで送った・利用者が閉じた（`didChoose(nil)`、`NSUserCancelledError`） | `NONE`（`completed` が真 / 偽） |
| | ~~サービスが delegate を呼ばずに解放された~~ | ~~`CANCELED_BY_SYSTEM`（20。MP1-19）~~ C6b で外した（MP1-19 の A'）: 解放は合図にしない（macOS 26 では結果の前に解放される）。macOS の Share はこの番号を返さない |
| | サービスが結果を報告しない（契約の外。0.1） | 完了は来ない。Share は進んでいるままで、以後の Share は `SHOW_FAILED`（19。同時の 2 つ目と同じ） |
| | 前面でない | `NOT_FOREGROUND`（6） |
| | 同時の 2 つ目（列の中か表示中の Share があるとき）、ホストのモーダルが開いている、表示の失敗 | `SHOW_FAILED`（19。MP1-15、5.13.3）。2 つの完了の順は保証しない（MM-5） |

#### 5.13.2 Dialog とパネルの状態機械（D-8 A'、MP1-13〜MP1-15）

```
受け付け（入口。どのスレッドからでも）
  → 箱を作る（受け付け）→ main に積む
  → MacLibrary の列に入る（状態: 列の中）
  → 先頭になったら CFRunLoopPerformBlock(main, commonModes) と CFRunLoopWakeUp(main) で始める
      → 箱が閉じていれば始めない（完了は取り消しの時点で返し済み）
      → 前面を確かめる（MP1-11。C の受け口は .foreground を渡す）。満たさなければ NOT_FOREGROUND
      → runModal()（状態: 開いている）。この間も main キューと main actor の仕事は走る
           取り消し（ntk_dialog_cancel） → 箱を閉じ、main で CANCELED を返して release（ここで完了）
             → UI の終わり（内部）: NSApp.modalWindow が自分なら abortModal()
             → 自分でない（上にホストのモーダル）なら印を付け、前面に戻ったら閉じる
           ホストが abortModal / stopModal → CANCELED_BY_SYSTEM（window の close() では終わらない。MM-4）
           ボタン・選択 → 答え（箱が閉じていれば捨てる）
      → 完了を main に積む（runModal の戻りの中では呼ばない）→ release
      → 次の先頭を始める
```

- 自分のモーダルが開いている間に届いた次の要求は、列で待つ（入れ子にしない。1a-6 の N2）。ホストのモーダルが開いているときは、その上に入れ子に開く（1a-6 の H1。いつ閉じるか分からず長く待ちうるため）
- 同じ回に積んだ要求は、もともと入れ子にならない（1a-6 の N1）
- 取り消した Dialog の UI は、上のホストのモーダルが閉じるまで画面に残りうる（完了と `release` は済んでいる）。マニュアルに書く。ライブラリは必ず閉じる。閉じられない形には下げない（MP1-14）
- ヘルプのボタンはイベント（第 2 部で C の形。Swift の `onHelp`、SW-8）で、完了ではない。完了の後は来ない
- 開いている間にアプリが後ろに回っても取り消さない（iOS P1-15 と同じ考え。戻った利用者が選べる）
- 戻り値と結果の対応は Swift の設計書 8.1.5 の表

#### 5.13.3 Share

表示は main に積んで始める（1a-7）。基点は MP1-18（基点の window はライブラリのモーダルの window とパネルにしない。Swift の設計書 6.3.1）。見張りは MP1-19。同時と順は MP1-15: ライブラリの Dialog かパネルが開いている間に受け付けた Share は閉じてから始め（app-modal の間はピッカーを操作できない）、Share のピッカーが開いている間に受け付けた Dialog は Share が終わってから開く（ピッカーを外の操作で閉じて取り消しにしない。MM-11a でアラートを出すとピッカーが閉じて `didChoose(nil)` になると確かめた）。Swift の設計書 SW-13・MM-11。**モーダルの window を基点にしない**（MM-11b: アラートの間に出したピッカーの基点がアラートの window になった）。ライブラリの Dialog の間は列で起きないが、ホストのモーダルの間に始めると起きうるので、そのときはピッカーを出さずに `SHOW_FAILED`（19）で完了する（Swift の設計書 6.3.1）。同時の 2 つの完了の順は保証しない（MM-5）。`serviceName` は表示名（SW-14）。

### 5.14 共有の状態とプロセスの終わり

iOS 第 1 部 5.14 を写す（Swift の大域の値はデストラクタを走らせない。`__cxa_atexit` を import しないことを `check_mac_dist.py` で照らす）。

### 5.15 貼り付け板のプライバシー（MP1-17、決定の文書 8.6。1a-11 で確定）

1a-11（15・26 の VM。`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` の 7 章）で確定した表。一般の貼り付け板に、ほかのプロセスが書いた合成の値があるとき。

| 読み出し | 内容を読むか | 確認が出るか | 拒否されたとき | 取り消し |
|---|---|---|---|---|
| `detectPatterns` | 読まない | 出ない（1a-11） | - | できる（SW-15） |
| `detectMetadata` | 読まない | 出ない（1a-11） | 確認なしに `NSCocoaErrorDomain` 67587 が返ることがある（合成の値に metadata が無いためか拒否かは分けられない）。`detectionDenied` に写し、文書に「metadata が無いときも同じになりうる」と書く | できる |
| `detectValues` | 読む | 出る | `NSCocoaErrorDomain` 67587 → `ClipboardError.detectionDenied`（C は Clipboard の `READ_NOT_ALLOWED` 10。第 2 部で確かめる） | できる |
| 通常の読み出し（`read`・`readData`・`snapshot`） | 読む | 出る | エラーでなく値が無い（`string(forType:)` が `nil`）。拒否は空と見分けられない（文書に書く） | できない（main で同期に終わる） |
| `accessBehavior` | 読まない | 出ない | - | - |
| 書き込み（`copy`・`append`・`clear`） | - | 出ない | - | - |
| 名前付き・unique の貼り付け板 | 読む | 出ない見込み（確認は一般の貼り付け板が対象。1a-11 では測っていない） | - | - |

- 確認を保留している間も main は止まらない（1a-11 で 50 ms の Timer が動き続け、最長の間は保留なしと同じ 0.16〜0.29 秒）。`detect*` の完了は利用者が答えるまで遅れうるが、ほかの機能の完了は届く
- `accessBehavior` の値は環境と前の回で変わった（15 は 1、26 は 0）。`accessBehavior` だけから個々の読み出しの結果を決めない（企画 3.2）

### 5.16 sandbox のファイルの権利（MP1-16）

パネルの結果はパス（UTF-8）。sandbox のホストに要る entitlement は `com.apple.security.files.user-selected.read-only`（開く）か `read-write`（保存）。パスを返した後に使える期間は「そのプロセスの間」で、1a-4 で確かめた（入れ直しの後は `NSCocoaErrorDomain` 257 で読めない）。再起動の後の権利は返さない。Share に渡すファイルは、ホストが読めるパスであること。

### 5.17 ログ

MP1-20。`MacLibrary` のログは Swift の設計書 SW-24（subsystem `com.jonghyunkim.nativetoolkit.MacLibrary`）。

## 6. テストの方針

| テスト | 中身 | どこで |
|---|---|---|
| 純粋な検査（`MacLibraryCApiTests` のホストの要らない部分） | `NULL`、`struct_size`、UTF-8、ハンドル、`release` の状態機械、エラーの写し | VM。単体テストの監査（U-29）に載せられるかを読み、載せられるものはこの Mac でも |
| ホストの要るテスト | 通知・Dialog・Share・一般の貼り付け板。`MacLibraryCApiTestHost` をホストに | VM（15 と 26） |
| C を呼ぶ UI テスト | 起動の中の install、コールドスタート、Dialog の間の完了・取り消し・2 つ目、Share の同じ回 | VM |
| smoke | dist の 2 つの xcframework だけを使う C / Objective-C のアプリ。`#include` の形（G-5）、rpath（MP1-4）、署名し直し | VM と 2c |
| 2a の照合 | 5.5 | この Mac（スクリプトだけ） |

### 6.1 メモリとサニタイザー

MP1-22。ASan と TSan は macOS で動く（iOS の 1a 入口 5.4 と同じ見込み。VM で 1 回確かめる）。

## 7. リスクと緩和策

| リスク | 緩和策 |
|---|---|
| 取り消した Dialog の UI がホストのモーダルの間だけ残る | マニュアルに書く。ライブラリは必ず閉じる（MP1-14） |
| ホストのモーダルの間に完了が遅れることを利用者が知らない | 0.1 とマニュアルに書く。Unity では起きない（Unity は `runModal` を使わない見込み。ホストが自分で Dialog を出す場合だけ） |
| 前面の定義（MP1-11）で、ゲームの全画面や別の Space のときに `NOT_FOREGROUND` になる | 1a-9 の M-9 で全画面でも出た。Swift の設計書 MM-1 で別の Space を測る |
| 版付きのヘッダーのリンクが `create-xcframework` で落ちる | 1a-1 で確かめ、`check_mac_dist.py` の条件にする |
| `NSApp` が無い時期の install で起動の判定を誤る | MP1-5 の判定は `NSApp` を見ない。Swift の設計書 MM-8 で測る |
| iOS の土台の写しに macOS の差が紛れる | D-1 の写しの照合で、許す差を表に書く。表に無い差は落とす |

## 8. 第 2 部に送るもの

第 2 部（`designs/2026-11-29-macos-c-abi-c-abi-design-part2.md`。2026-11-30 に決定）がすべて受けた。

| もの | 理由 | 第 2 部 |
|---|---|---|
| Dialog の C の名前と種類（alert・confirm を Android / iOS に合わせるか、パネルの名前、アイコン・抑止・ヘルプの形）、`fileCount = -1` の扱い | 決定の文書 8.6 | MP2-4・MP2-5、6.2（`fileCount = -1` は写さない） |
| Share のサービスを名指しする口の名前 | 企画 3.3 | MP2-14・MP2-20 |
| 戻り値の無い通知の操作を `_async` にするか（iOS P2-6） | 決定の文書 8.6 | MP2-10 |
| エラーの表（macOS の名前を `scripts/common/c_abi_error_numbers.json` に足す） | | MP2-16、11 章 |
| Clipboard の監視の `add` / `remove` の形（SW-16） | | MP2-8 |
| `unity-native-plugin` に渡す対応表（macOS の EditMode と JSON のテストを実物で数えてから。知見 19） | | 16 章 |

## 9. 後に続く文書に任せる条件

### 9.1 Swift の API の補完の設計書（1b の前）

| 条件 | Swift の設計書 |
|---|---|
| 受け付けの時点で作る要求の箱と、どのスレッドからの取り消し | SW-2、SW-4、SW-15 |
| 前面の判定を `MacLibrary` の 1 か所に置く（MP1-11） | SW-1、6.3.1 |
| Dialog の状態機械（5.13.2）を `MacLibrary` に置き、Swift の口と C の口に同じ契約を当てる | SW-3〜SW-5、SW-7 |
| 完了がちょうど 1 回（ヘルプは完了でない） | SW-8 |
| 型のある結果とエラー（1 つの case に 1 つの C の番号） | SW-6、10 章 |
| `installDelegate()`（main、冪等、`NSApp` が無い時期も） | SW-17、8.3.2 |
| イベントの口（最初の登録の中で保ったものを渡す） | SW-19 |
| bundle の無いプロセスの失敗 | 8.5.4 |
| Share の見張りと同時の 2 つ目の完了 | SW-12、SW-13 |

### 9.2 第 2 部と 2b

第 2 部は 8 章を決める。2b は 5 章を実装し、2a の照合（5.5）と `check_mac_dist.py`（企画 7.3）を完了の条件にする。

## 10. `unity-native-plugin` の agent に任せる確かめ（2c）

1a-9 の結果（0a の記録 6.1）から、2c の申し送りに入れるもの:

| 項目 | 中身 |
|---|---|
| install の形 | 書き出しのたびに `Main.cpp` に install の形 1（`PlayerMain` の前に `willFinishLaunching` の受け手）を入れ直す（M-6） |
| IL2CPP | `GameAssembly` へのリンクを il2cpp の `--linker-flags` で渡す。`FindPbxprojPath` を 2 つのプロジェクトで止まらない形に。共有の scheme で組む（M-2） |
| Hardened Runtime | Mono に `allow-jit`（`disable-library-validation` は要らない。M-11） |
| 版の固定と探索 | `VERSION.txt` の完全一致（済み。企画 README の次にすることの 2） |
| 本物の 2.0.0 での通し | dist を置いてから（コールドスタート、Dialog の間の完了、全画面の上の Dialog と Share、`NOT_FOREGROUND`） |
| C# の受け方 | `[MonoPInvokeCallback]` の静的な関数で受ける（今の Dialog の C# はインスタンスの閉包。企画 1.4） |
| 起動のきっかけの印の意味 | macOS は後ろのアクションでの起動も起動のきっかけにし、起動の後に install したら分類は「無し」（SW-18）。iOS は前面に出す応答だけ（U-6）。C# の包みが OS で分けるか、意味の違いをそのまま受けるかを向こうで決めてもらう（v2。Claude B-3） |

## 11. 入力の食い違いと、決めること

### 11.1 入力の食い違い

| 食い違い | 扱い |
|---|---|
| 企画 3.1 の「Dialog の出し方による制約（D-8 で決める。1a-6 の前は未定）」 | D-8 は A' で確定した。企画 3.1 の行を 1.3 の 1・2 に書き直す（親がまとめて直す） |
| 1a-9 の M-10 の雛形の Share の `NOT_FOREGROUND` は 6 | Share の表（`scripts/common/c_abi_error_numbers.json`）でも 6 で、正しい（v1 で「8 が本物」と書いたのは誤り。Codex A-1）。番号は機能ごとの表で決まる（Dialog と Notification は 8） |
| ブリッジのヘッダーの「0 if cancelled」とブリッジの `fileCount = -1` | 第 2 部で決める（8 章） |

### 11.2 決めること

MP1-1〜MP1-22 の 22 件。**2026-11-30 に利用者がすべて推奨のとおり決めた**（条件付きのものは基本情報の状態の行）。iOS をそのまま写すものは 8 件（MP1-1・2・6・8・9・10・20・21）、1a の結果を待って確定するものは 4 件（MP1-3・4・7・16）。macOS で決め直すもので、とくに利用者に見てほしいもの:

| ID | 推奨 | 見てほしい理由 |
|---|---|---|
| MP1-7 | bundle の無いプロセスは `NOT_SUPPORTED`（新しい番号を作らない） | iOS に無い場面 |
| MP1-11 | 前面 = active で、見える key / main window がある | 後ろから Dialog・Share を出せなくなる |
| MP1-12 | 通知の権限の要求は前面を求めない | iOS と違う |
| MP1-14 | ホストのモーダルが上にあるときの取り消しは、前面に戻ったら閉じる | iOS と違い、閉じずに残さない |
| MP1-15 | Share の同時の 2 つ目は `SHOW_FAILED` | 測ってから見直す |
| MP1-16 | sandbox のファイルはパスだけ | 1a-4 の結果しだい |

## 12. レビュー v1 の指摘と直したこと

レビュー v1（`reviews/2026-11-30-macos-c-abi-design-review-v1.md`。Claude A 2（致命的 1）・B 7・C 4、Codex A 5（致命的 4）・B 11・C 2。両文書にまたがる）のうち、この文書で直したもの。Swift の設計書だけに当たるものは、その 20 章。

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Codex A-1 | A（致命的） | MP1-11・MP1-15・MP1-19・5.13.1・11.1: Share に Dialog の番号を流用しない。機能ごとの表（`scripts/common/c_abi_error_numbers.json`）で、Share は `NOT_FOREGROUND` 6・`SHOW_FAILED` 19・`CANCELED_BY_SYSTEM` 20、利用者の取り消しは `NONE` で `completed=false`（Share に `CANCELED` は無い）。Dialog は 6・7・8・10 |
| Claude A-1 ＝ Codex A-4 | A（致命的） | 1.2: Swift の Dialog とパネルの既定は window を求めない（Swift の設計書 SW-1）。C の受け口は `.foreground` を渡すので、C の Dialog は前面を求める（MP1-11）ことを書き分けた |
| Codex A-3 | A（致命的） | 1.4・MP1-7: 検査の前に通知センターを取る道（`shared` の初期化、`init(center:)` の既定の引数）を除く |
| Codex A-5 | A（致命的） | MP1-14・5.13.2: 閉じられないときに「完了だけ返して Dialog を残す」に下げる案を消した（案 C として退けた）。ライブラリは残ったモーダルを必ず閉じる |
| Claude A-2 ＝ Codex A-2 | A | MP1-19: Swift の `ShareError.cancelledBySystem` を受け口が 20 に写す。利用者の取り消しと型で分かれる |
| Codex B-1、Claude B-1 | B | 5.7・MP1-14・5.13.2: 取り消しの完了と `release` は取り消しの時点（iOS と同じ）、UI の終わりは内部の状態。箱が閉じていれば戻り値にかかわらず `CANCELED`。完了の後はヘルプのイベントも呼ばない |
| Codex B-2 | B | 5.13.2 から Swift の設計書 8.1.5 の戻り値の表を指す |
| Claude B-2 | B | 5.13.3: Dialog の間の Share は閉じてから始める。基点にモーダルの window を使わない |
| Claude B-3、Codex B-5 | B | 5.12: 起動の後の install は分類を「無し」。10 章に iOS との印の意味の違いの申し送り |
| Claude B-4 | B | 5.13.2: `CFRunLoopWakeUp` を対に |
| Claude B-5、Codex C-2 | B / C | 4.4 の G-1: 1a-4・1a-5 は 1b の前、1a-11 は C4 の前、1a-1〜1a-3 は 2b の前。1a-2 は 1 つのスライスの 2 つの interface |
| Codex B-4 | B | MP1-11: key window の条件と `isOnActiveSpace` を足し、Swift の設計書 6.3.1 の表を指す |
| Codex B-6、Claude C-3 | B / C | MP1-12: 後ろからの要求は未測定（MM-13）。マニュアルの注（バナーが出ないと気づかない、答える前に終わると拒否） |
| Codex C-1 | C | 5.4: iOS 第 1 部 5.4 の設定（`SWIFT_INSTALL_MODULE=NO` など）を引き継ぐ範囲を書き、表は macOS の差に |
| Claude C-1・C-2・C-4、Codex B-3・B-7〜B-11 | B / C | Swift の設計書で直した（その 20 章） |

### 12.1 レビュー v2（確かめ）の指摘と直したこと

レビュー v2（`reviews/2026-11-30-macos-c-abi-design-review-v2.md`。Claude A 1（致命的でない）・B 1・C 1、Codex A 2（致命的 0）・B 3・C 2）。致命的な A が 0 なので、利用者の指示で v2 で閉じた。この文書で直したもの（Swift の設計書だけに当たるものはその 20.1）。

| 指摘 | 区分 | 直したこと |
|---|---|---|
| Claude A-1 | A | MP1-5・DM-7: 起動の判定を `isFinishedLaunching` とその後の `didBecomeActive` で書き、SW-18 が MM-12 で確定する条件付きであることを書いた |
| Claude B-1、Codex B-2 | B | MP1-15・5.13.3: Dialog・パネル・Share を 1 つの表示の列で扱う。Share の間の Dialog は Share が終わってから |
| Codex C-1 | C | 0 章の 1a の時期を 4.4 の G-1 にそろえ、MP1-5・DM-7 の起動の判定の要約を直した |
| Codex C-2 | C | 5.13.1: Dialog の `SHOW_FAILED` は表示できなかったと分かったときだけ。原因の分からないパネルの `.abort` は `CANCELED_BY_SYSTEM`（7） |
| Codex A-1・A-2・B-1・B-3、Claude C-1 | A / B / C | Swift の設計書で直した（その 20.1） |

### 12.2 MM-12 の結果による確定（2026-11-30）

| こと | 直したこと |
|---|---|
| MM-12（15 の VM、9 回）で `didFinishLaunching` の中の `isFinishedLaunching` が 9 回とも真だった（1b の前の測りの段取りの 7.1（`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md`）） | 1.4 の `ntk_notification_install` の契約を「起動のきっかけの判定を保証するのは `willFinishLaunching` まで（`main` を含む）に呼んだときだけ。`didFinishLaunching` 以降でも応答は届くが分類しない」にした。1.2、MP1-5、DM-7、5.12 の表と注を合わせ、基本情報の条件付きから MP1-5 を外した。Swift の設計書 SW-18 と同じ。決定の文書の D-4 に食い違いを記録した |

### 12.3 1b の前の測りの反映（2026-11-30）

| 測り | 反映 |
|---|---|
| 1a-1（ヘッダーの置き場と include の形。この Mac の静的な確かめと VM） | MP1-3 を確定（`Headers/NativeToolkitC/` と最上位のリンク。`<MacLibraryCApi/NativeToolkitC/...>`・`-I` の `<NativeToolkitC/...>`・`@import` が組め、`-F` だけの `<NativeToolkitC/...>` は組めない。G-5 のとおりマニュアルに `-I` の形を書く） |
| 1a-2（この Mac） | 26.6 で組んだ interface を 26.3 で読めた。1b の後に C7 で流し直す |
| 1a-3 | MP1-4 を確定（`Contents/Frameworks` と `Contents/PlugIns` のどの置き方でも起動した） |
| 1a-4 | MP1-16 を確定（sandbox でパネルで選んだファイルはプロセスの間は読め、入れ直しの後は読めない。ad-hoc＋Hardened Runtime は Library Validation で起動せず、`disable-library-validation` で起動） |
| 1a-5 | MP1-7 の確かめ方を `bundleIdentifier` に決めた |
| 1a-11 | MP1-17 と 5.15 の表を確定（拒否は 67587 と `nil`、`detectMetadata` は確認なしに 67587、保留の間も main は止まらない） |
| MM-4 | 0.1・5.13.1・5.13.2: window を閉じても `runModal` は終わらないので、`CANCELED_BY_SYSTEM` の場面から外し、契約の外の行を足した |
| MM-5・MM-11 | MP1-15 を確定。5.13.3 に「モーダルの window を基点にしない」と、ホストのモーダルの間の Share は `SHOW_FAILED`（19）、2 つの完了の順は保証しない、を足した |
| MM-12 | 12.2 のとおり MP1-5 を確定 |
| MM-13 | MP1-12 を確定（後ろからの要求でも問い合わせが出て答えが届く） |
