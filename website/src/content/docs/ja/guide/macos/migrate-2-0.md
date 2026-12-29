---
title: "macOS ライブラリを 2.0.0 へ移行する"
sidebar:
  order: 2
translation:
  intro: "426c2b7d"
---

2.0.0 は 1.x とソース互換性がありません。モジュール名は `MacLibrary` のままなので、`import MacLibrary` は変わりません。1.x 向けに書いたコードは、次のものを使っている箇所で変更が必要です。

| 1.x | 2.0.0 |
|---|---|
| `UnityMacPlugin`（Unity ブリッジ） | 削除しました。すべての言語について、C ABI（`mac-native-toolkit-capi-{{lib.macos}}.xcframework`）がこれに代わります。まだ移行できないプロジェクトは 1.14.0 のリリースのままで使えます。そちらの macOS のファイルには 1.x のブリッジが残っています |
| フレームワークのバンドル ID `mac.library.MacLibrary.MacLibrary` | `com.jonghyunkim.nativetoolkit.MacLibrary`（C ABI は `com.jonghyunkim.nativetoolkit.MacLibraryCApi`）。1.x と 2.0.0 の `MacLibrary.framework` を同じアプリに入れることはできません |
| ログのサブシステム `com.unity.native.toolkit`、カテゴリ `NativeToolkit` | サブシステムは `com.jonghyunkim.nativetoolkit.MacLibrary`（C ABI は `com.jonghyunkim.nativetoolkit.MacLibraryCApi`）で、カテゴリはログを出すライブラリの型の名前です。ライブラリは `os.Logger` でログを出し、秘密の値は非公開にします |
| 隔離（isolation）のない完了ハンドラー | Dialog、Share、Notification の完了は `@MainActor @Sendable` で、メインスレッドで届きます。Clipboard のコールバックは `@Sendable` です。値の型は `Sendable` で、ライブラリは Swift 6 の言語モードでビルドしています |
| 独自に実装した `ShareRepository` と `NotificationRepository` | どちらのプロトコルも `Sendable` を要求します |
| `NotificationRepository`、`NotificationRepositoryImpl`、通知のユースケースを直接呼ぶ、または実装する | それらの完了は `@Sendable` で、メインスレッドで呼ばれる保証はありません。独自の `NotificationRepository` は、その `setCategories` から `NotificationCategoryUseCases` を呼ばないでください。ユースケースは再入できないロックを持ったまま `setCategories` を呼ぶため、その呼び出しは戻りません |
| `NSAlertDelegate` に準拠した `MacDialogManager` | 準拠しません（ライブラリはリクエストごとに内部の delegate を使います）。また、`final` です。マネージャーをアラートの delegate に設定しないでください |
| ダイアログが閉じるまでメインキューが止まっていました | ダイアログの表示中も、メインキューとメインアクターは動き続けます。ライブラリのダイアログ、パネル、共有ピッカーは 1 つのキューで待ちます。ダイアログを表示する前に見つかった失敗は、呼び出しが戻った後に完了で届きます |
| ダイアログのヘルプボタンでリクエストが完了していました | `DialogOptions.onHelp` を呼び、アラートは開いたままです。`DialogResult.helpButtonPressed` は非推奨で、常に `false` です |
| `NSApp.abortModal()` や `NSApp.stopModal()` で閉じたダイアログが最初のボタンを押したように見えることがあり、4 つ目以降のボタンは最初のボタンとして報告されていました | `DialogError.cancelledBySystem` になります。ライブラリが知らない戻り値は `.executionFailed` です。4 つ目以降のボタンは、そのボタン自身のインデックスで報告されます（4 つ目は `.button(index: 3)`）。`showSaveFileDialog` は、ほかのパネルと同じく空のタイトルを拒否します |
| 任意の `Error` を持つ `DialogError`、`ShareError`、`NotificationDomainError` のケース | 一部のケースは削除され、一部は追加されました。システムの失敗は `FailureDetail` を持ちます（`underlying` を読んでいた箇所で読んでください）。これらに対する網羅的な `switch` はコンパイルできなくなります。ライブラリは library evolution を有効にしてビルドしているため、その enum に対する `switch` には、すべてのケースを並べていても `@unknown default` の分岐が必要です |
| 失敗した共有の `errorMessage` はシステムのローカライズされた説明でした | ライブラリの英語の文で、システムのエラーのドメインとコードを含みます。文ではなく、エラーケースかエラーコードで分岐してください |
| `MacNotificationManager.shared.setup()` でマネージャーが `UNUserNotificationCenterDelegate` になっていました | 起動が終わる前に `installDelegate()`（上の [通知の delegate](index.md#notification-delegate) を参照）。`setup()` は非推奨で、`MacNotificationManager` は `UNUserNotificationCenterDelegate` に準拠しません |
| `setActionReceivedHandler(_:)`、`setTextInputActionReceivedHandler(_:)`（`onActionReceived`、`onTextInputActionReceived`） | `MacNotificationManager.shared.events` のハンドラー。`launchResponse()` はアプリを起動した応答を返します。以前の受け取り方は非推奨で、クロージャーは `@MainActor @Sendable` です。これらも引き続き呼ばれるため、これらと `events` の両方を使うアプリは、通知の応答をそれぞれ 2 回受け取ります |
| `requestPermission` は拒否を失敗として報告していました | 変わりません。新しい `requestPermission(options:presenter:completion:)` とその `async` 版は、拒否を `false` として報告します |
| `registerCategory(_:)` は、通知センターのカテゴリを、ライブラリが登録したカテゴリで置き換えていました | ライブラリはシステムからカテゴリを読み取り、渡されたカテゴリだけを変更します。アプリ独自のカテゴリは残ります。完了は、変更を読み戻した後に届きます。読み戻せなかったことは `NotificationDomainError.isCategoryNotReadBack` で分かります |
| 任意の `userInfo` のキー | キー `com.jonghyunkim.nativetoolkit` は予約済みです（`invalidUserInfo`）。ライブラリは自身の通知にこのキーを加え、返す `userInfo` からは取り除きます。文字列でない値（ライブラリの外のコードが入れたもの）は、イベントの `userInfo` から除かれます |
| 0 以下や NaN の時間間隔、または 60 秒未満の繰り返し間隔で、プロセスがシステムの例外で止まっていました | `invalidTrigger` で失敗します。`NotificationTrigger.isValid` は呼び出しの前にそれらを確認します。1 秒未満の間隔は確認しませんが、それも `show` と `schedule` は `invalidTrigger` で拒否します（`update` は拒否しません） |
| 完了のない `cancelScheduled`、`cancelAllScheduled`、`removeDelivered`、`removeAllDelivered` | その形は残ります。完了を持つ 2 つ目の形は、システムの削除の呼び出しが戻った後に呼ばれます。これが示すのは呼び出しの順序で、システムが削除を反映したことではありません |
| `NotificationRepositoryImpl(center:)` | `NotificationRepositoryImpl()`。ユースケースの型、`NotificationRepositoryImpl`、`NotificationPermissionHelper`、`IconConfiguration.from(json:)` は非推奨です |
| `BridgeError`、`Log`、`ClipboardLog` | 公開 API から外しました。`BridgeError` と `Log` はなくなり、`ClipboardLog` は内部のものです |
| アプリバンドルのないプロセスでの通知の操作がプロセスを止めることがありました | `unavailableInProcess` で失敗します。また、`MacNotificationManager.shared` に触れただけでは通知センターに触れません |
| Share | 1 つ目の共有が終わる前に要求した 2 つ目の共有は、メインキューの同じ周回であっても、`alreadyInProgress` で 1 回完了します。2 つの完了の順序は保証されません。アプリのモーダルセッションが開いている間に開始した共有は、ピッカーを表示せずに完了します。2.0.0 の形（`share(content:presenter:anchor:)`、`shareViaService(content:serviceName:presenter:)`）では `noPresenter` で、1.x の形では `noAnchorView` で完了します。ライブラリは、タイムアウトなしでサービスの結果を待ちます。`shareViaService(content:serviceName:presenter:)` とその完了ハンドラーの形が、`shareViaService(content:serviceName:)` と `share(content:serviceName:completion:)` に代わります。この 2 つは非推奨で、キューを通さずにすぐサービスを実行し、別の共有が表示中または実行中の間は `alreadyInProgress` で失敗します |
| `makePasteButton` が返したビューをメインスレッド以外で解放すると、プロセスが止まっていました | 止まらなくなりました。ビューはメインスレッドで解放してください。その後は `onPaste` は呼ばれません。別のスレッドで解放した場合は、その時点で届けている途中の `onPaste` が 1 回届くことがあります |
| `async` のコンテキストからの、完了ハンドラーのない呼び出し | 同じ名前の `async` 版が加わったため、そうした呼び出しには `await`（と `try`）が必要です |

1.x がスケジュールまたは表示した通知と、1.x が登録したカテゴリは、更新後も残ります。一覧に含まれ、識別子で取り消しや削除ができます。それらの応答は、以前の delegate が処理しない場合、ライブラリのイベントに届きます。

このうちスケジュールまたは表示した通知が残るのは、1.x がそれらを追加したときに macOS が保存したコード署名の要件を、更新後のアプリが満たす場合だけです。ad hoc で署名したアプリの要件は、そのビルドそのもの（cdhash）を指します。そのような 1.x のアプリを ad hoc で署名した別のビルドに置き換えたところ、1.x がスケジュールまたは表示した通知は、更新後のアプリの一覧に 1 件も含まれませんでした。通知の許可とカテゴリは、macOS がバンドル ID ごとに保持するため残りました。これはライブラリではなく macOS の動作です（macOS 15.8.3 と 26.6.2 で確認）。同じ Team の Developer ID で署名した更新は確認していません。

2.0.0 のフレームワークの署名はアドホック署名だけで、Embed & Sign で署名されます。Hardened Runtime と Library Validation を有効にしたアドホック署名のアプリは、これらを読み込めません。[コード署名と Library Validation](index.md#code-signing-and-library-validation) を参照してください。

2.0.0 で加わったもの: ダイアログ、Share、通知権限のリクエストの presenter 引数（`PresenterSelection`）、`DialogRequest` を受け取る `MacDialogManager.show(_:presenter:requestBox:completion:)`、ダイアログやクリップボードの検出をキャンセルするためのリクエストボックス、共有のアンカー、クリップボードの変更の複数の受け手、`MacNotificationManager.isDelegateInstalled`、そして 2 つ目の XCFramework にある C ABI（上の [C ABI](index.md#c-abi) を参照）です。操作ごとの変更は、各機能ページの macOS の節に記載しています。

<!-- id: what-to-do-when-you-update src: 6425e7c5 -->
## 更新するときにすること

- **アプリのバンドル ID を変えないでください。** カテゴリと通知の許可は、アプリのバンドル ID に結びついています。スケジュールした通知と表示中の通知には、上のコード署名の要件も必要です。2.0.0 で変わるのは `MacLibrary.framework` のバンドル ID だけで、macOS がアプリのために保持しているものには影響しません。フレームワークをバンドル ID で探すコード（`Bundle(identifier:)`）は直してください。
- **アプリは同じ場所で置き換えてください。** 古い `.app` を削除し、新しいものを同じ場所に置きます。古いアプリのコピーが別の場所に残っていると、通知のクリックでどのコピーが起動するかは LaunchServices が決めるため、古いほうが起動することがあります。
- **自分のログから秘密の値を除いてください。** `Log` と `ClipboardLog` は公開されなくなりました。これらでログを書いていた箇所は、自分の `os.Logger` で書いてください。`ClipboardLog` はクリップボードの値の代わりに、その形と長さをログに書いていました。秘密の値には自分で `privacy: .private` を付けてください。

<!-- id: deprecated-in-2-1-0 src: 00b4ae6c -->
## 2.1.0 で非推奨になったもの

2.1.0 は、2.0 とソース互換です。次の 1.x のコールバック形式が非推奨になりました。引き続き動作し、使っている箇所でコンパイラーが警告を出します。今後のメジャーバージョンで削除されます。

| 非推奨 | 代わりに使うもの |
|---|---|
| `MacClipboardManager`: `(isSuccess, ...)` を報告する `completion` を受け取るすべてのメソッド | `async` 形式、または `onResult` を受け取るコールバック形式。`ClipboardError` を持つ `Result` を報告します。`onResult` に `nil` は渡せません。結果を無視するときは `{ _ in }` を渡します。検出のコールバック形式は `RequestBox` を受け取ります。キャンセルしないときは新しい `RequestBox()` を渡します |
| `MacShareManager.share(content:completion:)` | `share(content:presenter:anchor:completion:)`、またはその `async` 形式 |

<!-- id: fixed-in-2-1-0 src: 0e803611 -->
## 2.1.0 で直したもの

- `MacClipboardManager.readData`（と `ntk_clipboard_read_data_async`）は、説明のとおり、その型を持つ最初の項目のバイト列を返します。以前は、テキストの型を持つ項目がペーストボードに複数あると、すべてを改行でつないで返していました。すべての項目が必要なときは `read` を使ってください。
- `IconConfiguration` の色のうち、`#` で始まり、その後が 6 桁の 16 進数でないもの（`"#GG0000"` など）は、知らない名前と同じく無視されます。以前は、別の色（多くは黒）になるものがありました。
- 開くパネルは、macOS 27 の SDK でビルドしたアプリでも、要求の `canChooseFiles` と `canChooseDirectories`（C ABI の `choose`）を保ちます。そのようなアプリでは、許可する型を設定すると AppKit がこの 2 つを変えるため、以前は、`allowedContentTypes` を付けたフォルダーのパネルでファイルも選べてしまうおそれがありました。
