# 段階 3: 製品のコードの直し（N2・N24・N9・N7・N8・N4・N20・N21）— v1

- 日付: 2026-12-28
- 状態: 決定。実装中。N7 と N8 を行うこと（[計画](../plans/2026-12-27-remaining-maintenance-plan.md)の P3）と、4 章の E1〜E7 は、利用者が推奨のとおりに決めた（2026-12-28）。設計は Codex のレビューを 1 回通した（[記録](../reviews/2026-12-28-stage3-design-review.md)）
- 位置付け: 計画の段階 3。版と非推奨の決まりは `common.md` の「版と非推奨」、約束の正本は `website/src/content/docs/spec/versions.md`

## 1. 目的と範囲

動きが変わる直しを 1.16.0 に 1 回でまとめる。

- 対象: Android・iOS・macOS のコード。N4 は Windows の抑え方も決めるが、実装は段階 W
- しないこと: N1（Windows のエラー番号）、N45（media3）、機能を足すこと、通知の `Result<Unit>` とほかの機能の例外の形をそろえること（`common.md` はどちらも認めていて、変えると利用者の全部の呼び出しが壊れる）

## 2. 今の形（2026-12-28 に測った）

| 項目 | 事実 |
|---|---|
| N2 | Android の `structs::Read` は、`struct_size` が今の `sizeof(T)` より小さいと拒む。最初の版の大きさを渡す口が無い。Windows の `ReadInputStruct`、iOS・macOS の `StructReader.read` には `minSize`・`minimumSize` があるが、既定が「今の大きさ」なので、欄を足した人が渡し忘れると Android と同じことが起きる |
| N24 | C ABI の Clipboard の受け口が 1.x の形の callback を使うのは、iOS が 11 操作、macOS が 11 操作 |
| N9 | 1.x の形（真偽値と文字列）の callback を持つ公開の関数は、iOS 25（Clipboard 12、Dialog 7、Notification 5、Share 1）、macOS 16（Clipboard 14、Share 2。うち 1 は印あり）。Android は `AndroidDialogFragment`、`*UseCases(context)`、`ProgressForegroundNotifications`、`NotificationPermissionHelper` の一部が 1.x の入口 |
| N7 | `android_library` の公開のクラス（入れ子を除く）は 128。Manager と、その引数・戻り値・エラー・イベントなど、残すべきものは 58 |
| N8 | `show`・`update`・過ぎた時刻の `schedule` は、権限が無いか通知が切られていると、何も出さずに成功を返す。予約の時刻に権限が無いときも、出していないのに `shown` のイベントを流す |
| N4 | `Log.d` が Android の Kotlin に 512、C++ に 262 か所。公開のビルドでもすべて出る。iOS・macOS は `os.Logger` の `.debug` なので、普段は残らない |
| N20 | `resourcePrefix` が無い。`fragment_native_dialog.xml` と `strings.xml` の `hello_blank_fragment` は雛形の残りで、テスト 1 つのほかはどこも使わない |
| N21 | 既定のボタンの文言は英語の固定。Android・iOS の C のヘッダーと Android のガイドには書いてある |

## 3. 直し方

### 3.1 N2: 古い大きさの構造体を受ける

- Android の `structs::Read` に、最初の版の大きさを渡す引数を足す。小さい構造体は、足りない欄を 0 にして読む。8 バイトに満たない端の扱いは iOS と同じにする。先に 4 バイトの `struct_size` だけを読んで確かめ、それから残りを読む（今は確かめる前に 8 バイト読む）
- 最初の版の大きさは、**既定の値を置かず、必ず数字で書く**。Android は構造体ごとの表（`FirstSize<T>`）、iOS・macOS は `StructReader` の `minimumSize` の既定を消す。欄を足しても数字は変わらないので、渡し忘れが起きない
- 数字は、その構造体が初めて出た版の `api/<版>/` のヘッダーから求める。今はどれも `sizeof` と同じなので、動きは変わらない
- Windows の同じ直しは段階 W

### 3.2 N24: C ABI の受け口を型付きの callback に移す

- iOS と macOS の `Clipboard` の Manager に、`Result<T, ClipboardError>` を渡す callback の口を 11 ずつ足す（E4）。引数のラベルは `onResult:` にする。`completion:` のままだと、`manager.read(scope:completion:)` のような関数の参照が曖昧になり、今のコードが組めなくなる（小さな写しで確かめた。`onResult:` なら、参照も、末尾のクロージャも、これまでどおり決まる）
- 受け口はエラーの case から直接 C の番号に変える。文字列（iOS）・整数（macOS）から番号を引く表は消す
- C の利用者から見た番号・順番・回数は変えない。今の C ABI のテストを、期待値を変えずに通す
- macOS の同期の操作は、今と同じく呼び出しの中で終える。`Task` をはさむと、ほかの同期の操作との順番が変わる

### 3.3 N9: 非推奨の印

- iOS の 23 と macOS の残り 15 に、代わりを書いた印を付ける
- iOS の `showDialog` と `showActionSheet` には付けない。iPad の吹き出しの位置（anchor）や自分の `UIAlertAction` を渡せる口がほかに無く、今の DocC も位置を選ぶときの口として案内している
- 印の文と移行の説明に、Dialog の新しい口の違いを書く: callback は「表示できた」ではなく「押された・閉じた」を知らせ、表示できなかったことも同じ callback で届く
- Android は 3.4 の入口に付ける。`NotificationPermissionHelper` は、代わりの無い `shouldShowPermissionRationale` と `canRequestPermission` には付けない
- 印を付けた形を使うサンプルとガイドの例（3 言語）は、同じコミットで新しい形に替える。サンプルの見た目とボタンの名前は変えないので、UI テストの基準はそのまま使う
- 消すのは次の major だけ。印を付けたリリースから 6 か月以上たち、間に別のリリースが 1 回以上あること

### 3.4 N7: Kotlin の公開の範囲

| 扱い | 数 | 中身 |
|---|---|---|
| 残す | 58 | 4 つの Manager、その引数・戻り値・エラー・イベント、`EventHub`、`LibraryRuntime`、`LibraryInitializer`、`NotificationEventIntents`、`NotificationResourceResolver`、`NotificationPermissionHelper`、`CallStyle*` |
| 残して非推奨にする | 40 | 1.x の入口（`ClipboardUseCases`・`ShareUseCases`・`NotificationUseCases` と、それを作る関数、`AndroidDialogFragment`、`ProgressForegroundNotifications`、`ClipboardChangeMonitor`）と、入口から届く操作ごとのクラス 31。印は入口に付け、操作ごとのクラスは constructor だけを隠す。入口の 3 つの `*UseCases(repository)` の constructor も、隠す port を引数に取るので隠す（`*UseCases(context)` は残る） |
| 隠す（`internal`） | 26 | port、`*RepositoryImpl`、2.0.0 で足した内部の UseCase、`ProgressForegroundService` と intent の組み立て |
| 内部用の印を付ける | 4 | `MainPoster`・`ForegroundActivityTracker`・`RequestIds`・`LogRedaction`。`android_library_capi` が別のモジュールから使うので隠せない。使うと Kotlin では組めない印（`@RequiresOptIn`、ERROR）を付け、`android_library`・`android_library_capi` とそのテストだけが、ビルドの設定で許す。公開の型には印を伝えない。Java からは止められない（今ある `@RestrictTo` の lint の指摘だけ） |

- 両方のモジュールを `explicitApi()` にする。公開と書かない宣言があると組めないので、次に足すクラスがうっかり公開になることが無い（E2）。`public` のほか、型を推論に任せている公開のプロパティには型も書く。JVM の形が変わらないことを `check_api.py` で見る
- 非推奨の入口は Manager の中からも使われている。Manager は内部の組（`internal`）を使い、入口はそれに委ねるだけにする。`AndroidDialogFragment` だけは表示の実装そのものなので、`FragmentDialogPresenter` の使う箇所に、理由を書いて `@Suppress("DEPRECATION")` を付ける。システムが作り直せるよう、クラスと引数なしの constructor は残す
- 隠すクラスの JVM 上の名前は変えない。マニフェストと、予約済みの通知が、受け手とサービスの名前を持っているため
- `isScheduled` が application から data を直接読む例外は、port に操作を足して無くす
- application に残る Android の型（`AndroidNotificationCommand` の `Intent`・`Bitmap`）は、公開の引数なので変えない。例外として `android.md` に書く
- 隠すもの（付録の表と、上の constructor）は、理由を `api/1.16.0/removals.json` に、移り方を移行の手引きに書く

### 3.5 N8: 権限が無いことを知らせる

`NotificationDomainError`（sealed、`Exception`）を足す。最初の種類は `PermissionDenied`。

| 場面 | 今 | 直した後 |
|---|---|---|
| `show`・`update` | 成功 | `Result.failure(PermissionDenied)` |
| 過ぎた時刻の `schedule`（すぐ出す）、権限なし | 成功。同じ id の保存した予約は消えるが、アラームは残る | `Result.failure(PermissionDenied)`。前の予約は、保存もアラームも残る（C ABI と同じ） |
| 過ぎた時刻の `schedule`、権限あり | すぐ出すが、同じ id の前のアラームが残り、後でもう一度出る（不具合） | すぐ出し、前の予約は保存もアラームも消す |
| 先の時刻の `schedule` | 成功 | 変えない。時刻までに許可されることがある |
| 予約の時刻に権限が無い | 出さずに `shown` を流す | 出さず、`shown` も流さない。`Log.w` に残す |
| 再起動の後の、過ぎた予約 | 出さずに消す | 同じ。`Log.w` に残し、ほかの予約の復元を続ける |
| 進み具合の通知の完了 | 出さない | 同じ。`Log.w` に残す（サービスの中なので返す相手がいない） |
| 正確なアラームの許可が無い `schedule` | Kotlin は正確でないアラームに替える。C ABI は `EXACT_ALARM_NOT_ALLOWED` で断る | どちらも変えない（E3） |

- 通知の権限の判断を Kotlin の側に 1 つだけ置き、C ABI の受け口の前もっての検査（`allowed()`）は消す。受け口は `NotificationDomainError.PermissionDenied` を `PERMISSION_DENIED`（10）に変える。正確なアラームの検査は受け口に残す。C の番号は変わらない
- `shown` を流さない直しは、C ABI の `shown` のイベントにも効く。どちらの文書も「出した通知」と書いているので、動きを文書に合わせる直しである

### 3.6 N4: ログを普段は出さない

- Kotlin は `NtkLog.d(TAG) { "..." }`、C++ は `NTK_LOGD` の中で、`Log.isLoggable("NativeToolkit", Log.DEBUG)`、C++ は `__android_log_is_loggable(ANDROID_LOG_DEBUG, "NativeToolkit", ANDROID_LOG_INFO)` が真のときだけ出す。既定は出ない。文字列も作らない。端末全体（`log.tag`）やアプリが DEBUG を出す設定なら、このログも出る
- 調べるときは `adb shell setprop log.tag.NativeToolkit DEBUG` で、組み直さずに出せる。警告とエラーは今までどおり出す
- 新しい公開の API は足さない。`Log.d` を直に書くと落ちる自己テストを足す
- 通知のタイトルと本文を、Android でも伏せる。iOS と同じ規則になり、`common.md` に 1 つだけ書けばよくなる
- `LogSentinelTest` は、先に出す設定にしてから流す。番兵の値を通知のタイトルと本文にも入れ、通知・C++ のそれぞれで「ログの行がある」と「番兵の値が無い」の両方を見る
- Windows（段階 W で実装）: 環境変数 `NATIVE_TOOLKIT_LOG=debug` があるときだけ普段のログを出し、エラーはいつも出す。Alert の本文と通知の内容を伏せる規則を `windows.md` に書く。予約の警告の条件の誤りも一緒に直す

### 3.7 N20・N21

- N20: `resourcePrefix = "native_toolkit_"` を付ける。雛形の残りの 2 つの資源を消し、テストはライブラリの本物の資源で確かめる。Windows の使われていないヘルパーは段階 W
- N21: 既定の文言は英語のまま変えず、「自分の言葉の文言を渡す」と KDoc・DocC・ガイドに書く（E7）

## 4. 利用者が決めたこと（E1〜E7 とも推奨のとおり、2026-12-28）

| # | 決めること | 選べる形 | 推奨と理由 |
|---|---|---|---|
| E1 | 1.x の Kotlin の入口 39 | A: 非推奨にして次の major で消す / B: 今すぐ隠す | **A**。ガイドに「公開のまま残る」と書いてあり、印で予告できるものは予告してから消す、と約束している。B は約束を破る |
| E2 | 公開の範囲を保つ方法 | A: `explicitApi()` / B: レビューで見る | **A**。コンパイラが見るので、人の注意に頼らない。1 回だけ、`public` を書き足す大きい差分が出る |
| E3 | 正確なアラームの許可が無いとき | A: 今のまま（正確でないアラームに替える） / B: エラーにする | **A**。ガイドに書いた動きで、`exact` の既定が `true` なので、B では許可の無いアプリの予約がすべて失敗する。前もって `canScheduleExactAlarms()` で分かる |
| E4 | C ABI の Clipboard が使う口 | A: `Result` を渡す callback を足す / B: `async` の口を `Task` から呼ぶ | **A**。Dialog・Share と同じ形になり、順番も変わらない。B は公開の口が増えないが、macOS で同期の操作との順番が変わる |
| E5 | iOS の Dialog の 1.x の 7 関数 | A: 代わりのある 5 つ（`showAlert`・`showConfirmDialog`・`showDestructiveDialog`・`showTextInputDialog`・`showLoginDialog`）だけに印を付ける / B: 7 つとも付ける / C: 付けない | **A**。5 つは `show(_:)` で同じ画面が出せて、押されずに閉じたことも分かる。残りの 2 つは代わりが無く、印に書くものが無い。使っているアプリは組めるが、警告が出る |
| E6 | Android の普段のログ | A: 既定で出さず、`setprop` で出す / B: 公開の API で切り替える | **A**。Android の標準の方法で、出荷したアプリでも組み直さずに調べられる。保つ API も増えない |
| E7 | 既定のボタンの文言 | A: 英語のまま、文書に書く / B: ライブラリが訳を持つ | **A**。B は言語が増えるほど訳を保つ手間が増え、対応していない言語では結局英語になる。アプリは自分の訳を渡せる |

## 5. 版

| OS | 今の `develop` より先 | 1.16.0 | 理由 |
|---|---|---|---|
| Android | 2.0.1 | 3.0.0 | N7 と N8 |
| iOS・macOS | 2.0.1 | 2.1.0 | 口を足し、印を付ける |

Android の C ABI も同じ版なので 3.0.0 になる。C の宣言は変わらないが、`unity-native-plugin` は `ntk_version()` の major が 2 かを見て止まるので、1.16.0 の前に知らせる（送る前に利用者の許可を得る）。

## 6. 進める順と確かめ

| 順 | 項目 | 確かめ |
|---|---|---|
| 1 | N2 | GoogleTest（最初の版の大きさ、端、最大、0 でない余り）。後から欄が増えた作り物の構造体で、古い大きさを受けて増えた欄が 0 になること。4 バイトしか読めないメモリーの端に置いた短い入力。iOS・macOS の `StructReader` のテスト |
| 2 | N24 | iOS のシミュレーターと macOS の VM で、Clipboard の全部と C ABI のテスト。エラーの全 case の対応。ライブラリの外から、古い形の呼び出し・関数の参照・新しい形が組めること |
| 3 | N9（iOS・macOS） | 古い形のテストは残して通す。サンプルの Clipboard・Dialog・Notification・Share の UI テスト。マニュアルの検査 |
| 4 | N7（Android の N9 を含む） | `check_api.py android` の消えた一覧が、付録の表と constructor の予定に過不足なく一致する（公開の関数の JVM の形も、ここで見る）。`android_library_kotlin_consumer` に、残す 1.x の入口を Kotlin と Java から使うコードと、内部用の 4 つを使うと組めない確かめを足す。サンプル、C ABI |
| 5 | N8 | 権限なし・通知オフ・途中で許可、の 3 つで表のとおりか。予約・再起動のテスト。C ABI が 10 と 11 を今までどおり返すこと。**1.15.0 の配布物で組んだアプリから更新し**、保存した予約と保存しない予約の両方が出ること、取り消せること（今の更新の確かめは、前後とも今のライブラリを使っている。R8 あり） |
| 6 | N4・N20 | Kotlin と C++ のそれぞれで、既定では普段のログが 0 行、`setprop` の後は出る。秘密の値のテスト |
| 7 | N21 と、別のモデルの実装のレビュー | Android のエミュレーターで全機能 |

全 OS の全件は、計画のとおり段階 6 で 1 回だけ流す。

## 付録: 隠す 26 の型

決めたときは 27 だった。`ClipboardChangeMonitor` は、1.15.0 までのガイドが「公開」と案内していたと実装中に分かったので、E1 と同じく非推奨にして残す（F1）。通知の `NotificationRepositoryImpl(context)` と、それを渡す UseCase の constructor は、API リファレンスの表紙（`MODULE.md`）に例があったが、ガイドには無く、`AndroidNotificationManager` の同じ名前の操作に置き換えられるので、予定どおり隠す（F2）。どちらも利用者が決めた（2026-12-28）。

パッケージは `com.jonghyunkim.nativetoolkit.` に続く部分だけを書く。

| パッケージ | 型 |
|---|---|
| `clipboard.application.port` | `ClipboardRepository` |
| `clipboard.data.repository` | `ClipboardRepositoryImpl` |
| `dialog.application.port` | `DialogPresenter` |
| `dialog.application.usecase` | `ShowDialogUseCase`、`CancelDialogUseCase` |
| `share.application.port` | `ShareRepository`、`RichPreviewShareRepository` |
| `share.data.repository` | `ShareRepositoryImpl` |
| `share.application.usecase` | `ShareForSelectionUseCase`、`CancelShareSelectionUseCase`、`ShareTextWithActionsUseCase` |
| `notification.application.port` | `NotificationCommandRepository`、`AndroidNotificationRuntimeRepository`、`NotificationPermissionPort`、`NotificationSettingsPort` |
| `notification.data.repository` | `NotificationRepositoryImpl` |
| `notification.application.usecase` | `BuildNotificationUseCase`、`StartForegroundNotificationUseCase`、`UpdateForegroundNotificationUseCase`、`StopForegroundNotificationUseCase`、`CanScheduleExactAlarmsUseCase`、`RequestNotificationPermissionUseCase`、`CancelNotificationPermissionRequestUseCase`、`OpenNotificationSettingsUseCase` |
| `notification.presentation.progress` | `ProgressForegroundService`、`ProgressForegroundServiceIntents` |
