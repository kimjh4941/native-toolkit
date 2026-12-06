# 1a-6 の測り直しの段取り（0e・0f の後。出し方 A のまま）

- 日付: 2026-11-29（段取りだけ。まだ流していない）
- 根拠: 企画の 0f の行と DoD の「0e・0f の後に 1a-6 の測り（出し方 A のまま）を流し直し、Dialog の間のほかの完了と取り消しの振る舞いが 0e の前と変わっていない」。0e の作業の記録の 7.2 の 4
- 0f の作業の記録（`results/2026-11-29-macos-c-abi-stage0f-working-notes.md`）がまだ無いので、ここに書く。0f の記録ができたら、そこからこのファイルを指す

## 1. 何を確かめるか

0a の 1a-6（`results/2026-11-22-macos-c-abi-stage0a-working-notes.md` の 2 章と 2.1）は、試作が自分で `runModal()` に入る形で、main への積み方と取り消しを測った。ライブラリそのものは使っていない。0e・0f はライブラリの型と隔離（`@MainActor @Sendable`、`Sendable`、Swift 6 の言語モード）を変えたが、`runModal()` に入る経路は変えていない（0e の作業の記録の 4.1。`show...` は `DispatchQueue.main.async` の block の中から同期に `execute...` を呼び、そこで `runModal()` に入る）。

そこで、測り直しでは **`MacLibrary` の `MacDialogManager` を本当に呼んで**、開いている間の振る舞いが 0e の前のコミットと、0e の後・0f の後のコミットで同じかを比べる。比べるのは次のこと。

| # | 比べること | 0e の前に見込む値（0a の出し方 A から） |
|---|---|---|
| M1 | 開いている間に、別のスレッドから積んだ 5 つの積み方（`DispatchQueue.main.async`、`Task { @MainActor }`、`CFRunLoopPerformBlock`（common）、`RunLoop.main.perform`（common）、`performSelector(onMainThread:modes: common)`）が、開いている間に走ったか、閉じた後か | GCD と `Task` は閉じた後。run loop の 3 つは開いている間 |
| M2 | 開いている間に届く、ライブラリのほかの完了（`MacNotificationManager.getAuthorizationStatus` の完了。main に `DispatchQueue.main.async` で返る） | 閉じた後 |
| M3 | GCD で積んだ `NSApp.abortModal()` と、`CFRunLoopPerformBlock` で積んだ `NSApp.abortModal()` が届いたか | GCD は届かず、安全の Timer（6 秒、`modalPanel` のモード）で閉じる。run loop の方は届く |
| M4 | 取り消された（`abortModal`）ときの `showDialog` の完了: 来た回数、main か、`Result` の形（成功か、どの `DialogError` か） | 1 回、main。`runModal()` の戻り値が `abort`（-1001）なので、ボタンの番号に直せない誤りの見込み（0e の前の実の値は測っていないので、0e の前のコミットの回の値を基準にする） |
| M5 | 開いている間に別のスレッドから、表示の前に失敗する `showDialog`（タイトルが空）を呼んだときの完了 | **0e で変わる**（0e の作業の記録の 4.4）。0e の前は呼び出し元のスレッドで同期に（開いている間に）来る。0e の後は main に積まれるので、閉じた後に来る見込み。変わったことを記録する（変わったこと自体は 0e の意図した変更で、不具合ではない） |
| M6 | ファイルのパネル（`showOpenDialog` または `showFileDialog`）で M1・M3・M4 | アラートと同じ（0a の 2.1 の P-A） |

M1〜M4・M6 が 0e の前と同じなら合格。M5 は、0e の前は「開いている間に呼び出し元のスレッドで」、0e の後と 0f の後は「閉じた後に main で 1 回」なら、意図どおりの変化として記録する。

## 2. 試作

- 新しい試作 `results/probes/1a6c-library-dialog/main.swift` を作る（0a の `1a6-dialog-main-queue/main.swift` と `1a6b-panels-nesting-cancel/main.swift` を元に、自分で `runModal()` に入る代わりに `MacDialogManager.shared.showDialog(...)` と `showOpenDialog(...)` を呼ぶ）。積み方・取り消し・安全の Timer・記録（JSON Lines に、経過の秒、場面、積み方、開いている間か、main か）は 0a と同じにする
- 場面: `L-A-gcdCancel`（アラート、2 秒後に GCD で取り消し）、`L-A-cfCancel`（アラート、run loop で取り消し）、`L-P-gcdCancel`・`L-P-cfCancel`（ファイルのパネル）、`L-A-earlyFailure`（開いて 0.5 秒後に、別のスレッドからタイトルが空の `showDialog` を呼ぶ。2 秒後に run loop で取り消し）
- `MacDialogManager` は呼び出し元のスレッドを問わないので、試作は 0a と同じく `DispatchQueue.main.async` の中から呼ぶ（試作の側の入り方は変えない）
- 試作の言語モードは Swift 5 のまま、どのコミットでも同じソースを使う（変えるのはライブラリだけ）。0e の後は完了の型が `@MainActor @Sendable` になるので、試作の完了は main actor の closure として書き、0e の前のコミットでも組めることを先に確かめる（組めなければ、0e の前の回だけ `#if` で分ける。分けたら記録する）
- 人の操作は無い。どの場面も自分で閉じ（取り消しか、6 秒の安全の Timer）、ファイルのパネルでは何も選ばない

## 3. 組み方と流し方

1. 比べる 3 つのコミット: **0e の前**は `7bcbd341`（0d を閉じたコミット。0e の本体の直前）、**0e の後**は `a2c52944`（0e を閉じたコミット）、**0f の後**は 0f を閉じたコミット（決まったら書く）
2. それぞれを `git archive <commit> mac` で VM の作業用のフォルダーに写し、`xcodebuild build -workspace MacWorkspace.xcworkspace -scheme MacLibrary` で `MacLibrary.framework` を組む（ad-hoc の署名、`CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM=`）
3. 試作を `xcrun swiftc -swift-version 5 -O -target arm64-apple-macos15.0 -F <Products> -framework MacLibrary` で組み、`.app` の `Contents/Frameworks` に framework を入れ（`-rpath @executable_path/../Frameworks`）、最小の `Info.plist` を付けて ad-hoc で署名する。サンプルや UI テストのランナーは使わない
4. VM の中で `open -W <app> --args <記録の場所>` で流し、記録を ssh で読む
5. 作業用のフォルダー・`.app`・記録は、読んだ後に VM から消す。組み立ての物はリポジトリに入れない（試作のソースだけを入れる）

## 4. どの VM で、何回

| VM | 回数 | 理由 |
|---|---|---|
| 15（`ntk-macos-15-new`、15.8.3、Xcode 26.3） | 3 つのコミット × 2 回 | 0a の 1a-6 を測った環境。0e の前との比べの元になる |
| 26（`ntk-macos-26`、26.6.2、Xcode 26.6） | 3 つのコミット × 2 回 | 26 では 0a の 1a-6 を測っていないので、0e の前のコミットの回を 26 の比べの元にする |

- 1 台ずつ動かす（メモリ）。15 で 3 つのコミットを流し、止めて 26 で同じことをする
- 2 回にするのは、時刻に頼る測り（0.5 秒・2 秒・6 秒）が 1 回の揺れでないことを見るため。2 回で違えば 3 回目を流し、違いを記録する
- 0f のコードを待たずに、0e の前と 0e の後の 2 つを先に流してよい（0f の後の回は、0f を閉じた後に足す）
- この Mac では流さない（アラートとパネルを画面に出すので区分 3）

## 5. 比べ方と記録

- 場面ごとに、M1 の 5 つの積み方の「開いている間か」、M2 の完了の時刻（閉じた時刻との前後）、M3 の取り消しの届き方と閉じた時刻、M4 の完了の回数・スレッド・`Result`、M5 の完了の時刻・スレッド・回数を表にし、3 つのコミットで並べる
- 合格: M1〜M4・M6 が 3 つのコミットで同じ（2 回とも）。M5 は 0e の前と後で 1 章のとおりに変わる
- 違いが出たら（M5 の意図した変化のほかに）、0f の作業の記録に書き、0f を閉じる前に親に返す
- 記録は 0f の作業の記録の「1a-6 の測り直し」の章（無ければこのファイルの後に結果の章を足す）。DoD の行のチェックは、0f の後の回がそろってから付ける
- D-8 の契約（A' の形で他の完了が届く・自分のモーダルだけを取り消す・2 つ目を待たせる）を満たすかは、ここでは見ない（出し方を変える 1b の後と、C の入口ができる 2b の後。企画の 0f の行）

## 6. 結果: 0e の前と後（2026-11-29 午後。0f の後の回はまだ）

- 試作: `results/probes/1a6c-library-dialog/main.swift`（どのコミットでも同じソース、Swift 5 の言語モード、組むときの警告 0。0e の前のコミットでもそのまま組めたので `#if` で分けていない）
- 木: 各コミットの `git archive <commit> mac` を VM の作業用のフォルダーに写して `MacLibrary`（Debug、ad-hoc）を組んだ。作業ツリー（0f の直しが入りつつある）は使っていない。作業用のフォルダーは読んだ後に VM から消した
- 回: 15（15.8.3、Xcode 26.3）と 26（26.6.2、Xcode 26.6）で、`7bcbd341`（0e の前）と `a2c52944`（0e の後）を各 2 回。8 回とも 5 つの場面を最後まで流し、全体の期限（90 秒）に届いた回は無い

| # | 場面 | 0e の前（15・26 とも、2 回とも） | 0e の後（15・26 とも、2 回とも） |
|---|---|---|---|
| M1 | 開いている間の 5 つの積み方（アラートとパネル） | run loop の 3 つ（`CFRunLoopPerformBlock`、`RunLoop.main.perform`、`performSelector`）は開いている間に走った。`DispatchQueue.main.async` と `Task { @MainActor }` は閉じた後に走った | 同じ |
| M2 | ライブラリのほかの完了（`MacNotificationManager.getAuthorizationStatus`） | 閉じた後に main で | 同じ |
| M3 | 取り消し | GCD で積んだ `abortModal` は届かず、安全の Timer（6 秒）で閉じた。GCD の取り消しの block は閉じた後に走った（モーダルの無いところで `abortModal` を呼んだだけで、次の場面には影響しなかった）。run loop で積んだ `abortModal` は開いている間に届いて閉じた | 同じ |
| M4 | 取り消されたときの完了 | 1 回、main。**アラートは `success(buttonIndex: 0, buttonTitle: "OK", isSuccess: true)`**（`abort` の戻り値が最初のボタンとして返る）。パネルは `success(isCancelled: true)` | 同じ |
| M5 | 開いている間に別のスレッドから呼んだ、表示の前に失敗する `showDialog`（タイトルが空） | 呼び出し元のスレッド（main ではない）で、`showDialog` が戻る前に、開いている間に来た（`invalidConfiguration`） | **main で 1 回、`showDialog` が戻った後、閉じた後に来た**（ダイアログの完了の直後。GCD・`Task` と同じ並び） |
| M6 | ファイルのパネル（`showOpenDialog`） | M1・M3・M4 はアラートと同じ | 同じ |

- 15 と 26 の違い: 時刻のほかに無い（0e の前どうし、0e の後どうしで、並べた行が同じ）
- **判定**: M1〜M4・M6 は 0e の前と後で同じ。M5 は 0e の作業の記録の 4.4 のとおりに変わった（意図した変化）。0e は Dialog の間のほかの完了と取り消しの振る舞いを変えていない
- 0a の 1a-6（試作が自分で入る形 A）とも同じ: GCD と main actor は閉じるまで止まり、GCD の取り消しは届かない
- 気づいたこと（0e の前からの振る舞いで、0e・0f の比べの外）: `abortModal` でアラートを閉じると、完了は「最初のボタンが押された」成功として返る（M4）。取り消しと見分けられないので、取り消しの契約を作る 1b で扱う（D-8 の基準 (2)）
- 0f の後の回は、0f を閉じた後に同じ手順で足す（`a2c52944` の行に 0f のコミットを足して比べる）
