# iOS の汎用 C ABI — 未決事項（8 章）

- 2026-12-12 に README から移した（`topic-document-size`、`sdk-maintenance` の段階 3）。中身と章の番号は変えていない。今の状態は [README](../README.md)
- 本文の `results/…`・`reviews/…` などの相対のパスは、トピックのフォルダー（`artifact/topics/<topic>/`）から見たもの

## 8. 未決事項

### 8.1 決めること

**決定（2026-10-18、利用者）: D-1〜D-22 はすべて下の推奨のとおり**。D-1（iOS だけ）、D-12（bundle id だけを変える）、D-14（Swift 6 への移行を統合する）、D-18（配る framework に署名しない）は個別に尋ねて推奨を選んでもらい、残りの 18 個も推奨のとおりとした。レビュー（v1〜v3）で区分 A が 0 になった後に決めた。

| ID | 決めること | 選択肢 | 推奨（すべて決定） |
|---|---|---|---|
| D-1 | 範囲 | A: iOS だけ / B: iOS と macOS を一緒に | **A**（利用者の依頼は iOS）。Android の D-1 は「iOS と macOS は `@_cdecl` でほぼ同じ形になるので、まとめて行える」と書いたが、調べると、コードは共有しておらず（同じパスのファイルで一致する行は約 26%）、C の関数名も 43 と 44 のうち 14 しか同じでなく、エラーの型も違う（macOS の Clipboard は `Int`、iOS は文字列）。まとめても作業は減らず、段階とテストの環境が倍になる。C の入口の土台（`Common/`）は macOS で写して使える形にしておく |
| D-2 | 破壊的変更の扱い | A: C ABI を足すのと同じリリースで `UnityIosPlugin` を消す / B: 1 リリースは両方を配る | **A**（Windows の D-4、Android の D-2 と同じ）。2 つの公開面を並行して保守しない。古い xcframework は `dist/1.13.0/ios` に残る。**2c が終わらなければ 2.0.0 のリリースを待つ** |
| D-3 | OS をまたいだ C ABI の形 | Android の D-3 | **Android の D-3 の A を引き継ぐ**（3.3） |
| D-4 | 初期化 | A: 一般の初期化の関数は作らない。通知の機能（イベントと、前面にいるときの表示）を使うときだけ、ホストのネイティブのコードが起動の終わりまでに `ntk_notification_install`（仮）を呼ぶ / B: `ntk_ios_init` をいつも呼んでもらう / C: `+load` や constructor で自動に入れる | **A**。iOS には JNI も Context も無く、`UIApplication.shared` も `UNUserNotificationCenter` も main から遅れて取れる。ただし通知の delegate は起動の終わりまでに入れないとコールドスタートのタップを取りこぼし、前面にいるときの表示も delegate の `willPresent` で決まる。Unity の C# も Dart も起動の後に始まる（0 章）ので、C# や Dart から呼ぶのでは間に合わない。そのため、入れる関数はホストのネイティブのコード（Unity は `unity-native-plugin` の `.mm`、Flutter はプラグインのクラスが `register(with:)` か `addApplicationDelegate` で受ける起動の通知、C / Objective-C のアプリは `application(_:willFinishLaunchingWithOptions:)`）から呼ぶ契約にする。**入れる関数は D-6 の例外で、同期にする**: 呼べるのは main だけで、戻る前に proxy を強く持ち `UNUserNotificationCenter.delegate` を設定し終える。main 以外から呼ばれたら、積まずに同期のエラーを返す（`dispatch_sync` で main を待たない）。冪等にし、2 回目以降の呼び出しで前の delegate を proxy 自身で上書きしない。入れない C の利用者は、前面の間の通知が出なくなる（1.x の Unity はいつも `notificationSetup` を呼んでいたので、移行ガイドに書く）。B は通知を使わない利用者にも呼ばせることになる。C は Apple が main の前に走るコードを減らすよう勧めており、通知を使わないアプリの delegate も奪う。`NOT_INITIALIZED`（共通の番号の 2）は欠番にせず残し、通知の delegate を入れていないときのイベントの登録に返すかを第 1 部で決める **1a（2026-10-31）**: 入れる期限は「`didFinishLaunching` から戻るまで」（scene のアプリは `willConnectTo` の中でもよい）。それより後だとコールドスタートのタップを取りこぼす。8.2.1 の 1a-6〜1a-13 **第 1 部（2026-10-31）**: `NOT_INITIALIZED` は、C でも Swift でも proxy が一度も入っていないときの、通知のイベントの受け手の登録と起動のきっかけの取得だけが返す（P1-6）。入れる関数は `ntk_notification_install(void)` で、外す関数は作らない（P1-8。第 1 部 1.4） |
| D-5 | C ABI に入れる範囲 | A: 今のブリッジの振る舞い（6 章の集合）と、受け手の解除・起動の通知の取得 / B: `IosLibrary` の全機能 | **A**（Android の D-5 と同じ）。`unity-native-plugin` が使っている範囲を先に固める。後から関数を足せば互換を保てる **決め直し（2026-10-31、利用者。第 1 部）**: `openSettingsFor` のイベント（P1-10）と、Dialog の取り消し・Clipboard の読み込みの要求ごとの取り消し（ブリッジの一括を置き換える。P1-24）を範囲に足す |
| D-6 | コールバックと `release` を呼ぶスレッド | A: 受け付けた後の完了・イベント・`release` は常に main キューへ非同期に（開始した関数の中では呼ばない。main から呼ばれても積む）。入口で受け付けなかったときの `release` は、呼び出し元のスレッドで関数が戻る前に呼ぶ / B: 呼び出し元のスレッド | **A**（Android の AC-4〜AC-6、Windows の E-12 と同じ）。UIKit は main で使う決まりで、1.3 のばらつきを 1 つにできる。Unity の C#（0 章で確かめた）も Flutter の Dart（3.29 から統合）も iOS の main で動くので、**どの関数も main を待たない**（`dispatch_sync`、セマフォでの待ち合わせを作らない）。`UNUserNotificationCenter` の完了はバックグラウンドで来うる（Apple の文書）ので、ライブラリが main に移す。iOS の `dispatch_async` は失敗しないので、Android の「main に積めない」経路は無くなるが、状態機械の表には「受け付けた / 拒んだ / 取り消した / 終わった」と「積んだ後の解除・再入」を最初から入れる。**例外は通知の delegate を入れる関数だけ**で、起動の処理から戻る前に delegate を設定し終える必要があるので、main からの同期の呼び出しにする（D-4） **1a（2026-10-31）**: main の判定は main スレッドで行う。main 以外から入れる関数を呼んだら、すぐ新しいエラーの番号を返す（8.2.1 の 1a-9） **第 1 部（2026-10-31）**: main 以外から入れる関数を呼んだときは `NTK_NOTIFICATION_ERROR_WRONG_THREAD = 16`（P1-7）。main へは `DispatchQueue.main.async` で積む（P1-4）。`release` の状態機械は第 1 部 5.7 |
| D-7 | 通知の delegate | A: 今のまま無条件に上書きする / B: 起動の終わりまでに入れ、前の delegate を覚え、ライブラリの通知でないものは前の delegate に転送する / C: delegate を持たず、ホストの delegate から渡してもらう関数（`ntk_notification_handle_*`）を出す | **B**。A はホストの通知の機能を黙って壊す。C は Flutter（`FlutterAppDelegate` がプラグインへ配る）では自然だが、利用者がネイティブのコードを書く必要がある。B でも、ホストが後から無条件に上書きすると届かない（Unity の通知パッケージも `kUnityWillFinishLaunchingWithOptions` で上書きするので、同じ時期に入れるとどちらが後になるかはリンクの順で決まる）ので、マニュアルの契約にする。C を足すかは第 1 部で決める。**第 1 部で決めること**: 入れる関数の契約（D-4。冪等、後から delegate が差し替えられたときの検出とエラー）、proxy を誰が強く持つか（delegate は weak）、前の delegate を weak で持つか、3 つの任意のメソッド（`willPresent`、`didReceive`、`openSettingsFor`）すべての転送と `responds(to:)`、ライブラリの通知の見分け方（userInfo の印）、ライブラリの通知も前の delegate に見せるか、前の delegate が実装しないときの `willPresent` の表示の選択肢、`didReceive` の completionHandler を多くても 1 回呼ぶこと（前の delegate が呼ばなければ、ライブラリが無いときと同じく呼ばれない。1a-8）、受け手が登録されるまでイベントを保つ件数、起動のきっかけの通知の取り方、1.x で予約した通知（印が無い）の扱い。1a で、本物の Unity の通知パッケージと、起動の順を入れ替えて確かめる。成り立たない組み合わせはマニュアルに書く **1a（2026-10-31）**: 転送の形を決めた（8.2.1 の 1a-6〜1a-13） **第 1 部（2026-10-31）で決めた**: 転送の規則・印・1 回だけ通す包み・循環の防止・入れ直し・起動の後・起動のきっかけの見分け方は第 1 部 5.12（P1-9・P1-10・P1-21・P1-22）。保つ件数と 1.x の通知の扱いは Swift の API の設計書（8.6）、起動のきっかけの取得の形は第 2 部 |
| D-8 | Dialog の同期性 | A: 非同期（完了のコールバック）だけ | **A**（Android の D-8 と同じ）。Unity も Flutter も main で動くので、待つ形は必ず固まる。Windows とは名前と形が違う |
| D-9 | 配布物の形 | A: 2 つの dynamic の xcframework（`IosLibrary` と、それに依存する `IosLibraryCApi`）/ B: `IosLibrary` を中に含めた 1 つの static の framework / C: A と B の両方 | **A**。今の 1.x と同じ形で、Unity の `__Internal` で動くことは 1.x で分かっている。Flutter の推奨の経路（build hook の `DynamicLoadingBundled`）は動的を前提にし、Dart は静的なリンクにまだ対応していない（公式）。B は Unity・Godot・Rust には自然で、Sentry も静的を推奨しているが、Swift の API を使う利用者と C の利用者が同じアプリにいると `IosLibrary` が 2 つ入り、モジュール名とクラス名がぶつかる（0 章で試した）。プライバシーマニフェストも static の framework に入れる手順が要る。static が要る利用者が出たら C を足す（後からでも互換は壊れない）。1a で、dynamic のまま `ntk_*` だけを出せること、Unity と C のアプリで動くことを確かめる |
| D-10 | C の入口の書き方 | A: Swift の `@_cdecl` / B: Swift 6.3 の `@c`（Xcode 26.4 以降）/ C: C と Objective-C の `.m` が入口を持ち、モジュールの内側の Swift の受け口を呼ぶ | **決め直した（2026-10-24、利用者）: Objective-C は使わず、C と Swift だけで入口を作る**。理由: 運用で読む言語を減らす（`UnityIosPlugin` の `.m` も段階 3 で消えるので、iOS のライブラリから Objective-C が無くなる）。Objective-C を選んだ一番の理由（UIKit の例外を入口で止める）はレビュー v1 の A-8 で成り立たないと分かり、残りの理由（手書きのヘッダー、`_Thread_local`、`struct_size`）は C で足りる。macOS の C ABI にも同じ形を写せる。**第一の案は `@c @implementation`**（SE-0495、Swift 6.3）: 手で書いた C のヘッダーの関数を Swift で直接実装し、ヘッダーと実装の型の食い違いをコンパイラーが止める。関数ごとに C の入口と Swift の実装を 2 か所に書かずに済み（Android は 155 関数）、今の手書きのヘッダーの照合とも重なる、正式な機能なので、長期の運用に向く（2026-10-24、利用者と決めた）。Xcode 26.4 以降が要るので、採るなら D-16 を「ビルドは Xcode 26.4 以降」に決め直す（今の Mac の macOS 26.3 で入る）。**1a で確かめる条件**: (1) Xcode 26.4 以降（26.6）で組んだ `IosLibrary` の swiftinterface を、利用者の下限の Xcode 26.3 で組む利用者が読めるか（下限は 2026-10-31 に 26.0 から 26.3 に決め直した。D-16）。読めないなら、Swift の API の利用者に Xcode 26.4 以降を求めてよいかを利用者に尋ねる。(2) `@convention(c)` のコールバックと `void* user_data`、`struct_size` のある構造体、不透明なハンドルを `@c @implementation` で書けるか。Swift で書きにくい所（スレッドごとの `ntk_last_system_code` など）は小さな C のファイルに残してよい。**条件が成り立たなければ**、Swift が起動のときに C の関数ポインタの表に登録する形（今の Xcode のままでよい）にする。内側の `@_cdecl` と非公開のヘッダーの形は、下線付きの機能に頼るので採らない。C ABI の利用者はヘッダーと `ntk_*` のシンボルしか見ないので、どの形でも利用者の側は変わらない。`agent-rules/coding-rules/ios.md` の Objective-C の部分は段階 3 で外す。**以下は決め直す前の推奨（C）の記録**: ヘッダーを手で書き、Windows・Android と同じ照合にかけられる。スレッドごとの `ntk_last_system_code` は C11 の `_Thread_local` で書け、`struct_size` とハンドルの表も C の方が素直。今の Xcode のまま始められる。A は正式でなく、宣言が生成ヘッダーの Objective-C の部分にしか出ない。B は Xcode 26.4 が要り、ビルドする側の Xcode を上げることになる（D-16）。Android の C++ の入口 → Kotlin の受け口 → `android_library` と同じ形になる。後で純粋な関数を `@c @implementation` に移しても、C のシンボルの名前と形を保てば C の利用者の ABI は変わらない（消えるのは `@_cdecl` が出す Swift の名前のシンボルで、照合で確かめる）。**例外**: 入口の `@try` は同期の部分しか守れず、main に積んだ後に UIKit が投げる例外は止められない。そのため、例外は「起こさない検査（popover の基点を必ず設定するなど）をし、起きたら落ちる」を基本にする（Android の `std::terminate` と同じ）。**Swift の受け口の隠し方**: framework のターゲットでは、`.m` から Swift を呼ぶには受け口を `public @objc` にする必要があり、swiftinterface と `-Swift.h` に出る。1a で、(a) capi の swiftmodule と `-Swift.h` を配らない、(b) Swift の側が C の関数ポインタの表に登録する、(c) 内側の `@_cdecl` と非公開のヘッダー、を比べて決める **1a で確かめて決めた（2026-10-31、利用者）: `@c @implementation` を採る**。条件 (1)・(2) とも成り立った（作業の記録 `results/2026-10-31-ios-c-abi-stage1a-entry-working-notes.md`）。`IosLibraryCApi` の Swift のモジュールは配らない（`SWIFT_INSTALL_MODULE=NO`。配ると 26.3 が読めない）。8.2.1 の 1a-1・1a-2 **第 1 部（2026-10-31）**: 入口のファイルの形は P1-1（第 1 部 5.3）、受け口は `IosLibrary` の公開 API だけを呼ぶ（P1-2）、利用者のコールバックの例外は定めない（P1-16） |
| D-11 | 公開シンボルと ABI | 公開の方法、スライス、実行時の名前 | **`EXPORTED_SYMBOLS_FILE` で `_ntk_*` だけを公開する**（Windows の `.def`、Android の version script に当たる）。要件を 3 つに分ける: (1) リンクできる公開の ABI は `ntk_*` だけ、(2) Objective-C の実行時のクラス名はほかとぶつからない（`@c @implementation` の形では `@objc` のクラスが無く、Swift のクラスはモジュール名で区切られる。`@objc` で名前を固定したクラスを置かないことを `objc_copyClassNamesForImage` で照らす。1a 入口 4.3、第 1 部 5.3）、(3) 内側の Swift の metadata が残るのは許す。スライスは `ios-arm64` と `ios-arm64_x86_64-simulator`（今と同じ）。iOS は 64 ビットだけなので、`struct_size` の規則とヘッダーの `/* sizeof N */` はそのまま成り立つ。C++ の静的オブジェクトを持つなら、Android と同じく `__cxa_atexit` を使わない形にする（知見 1 章） |
| D-12 | モジュール名・bundle id と 1.x との同居 | A: `IosLibrary` の名前も bundle id も今のまま / B: モジュール名を変え、1.x と同じアプリに入れられるようにする / C: モジュール名は保ち、bundle id を `com.jonghyunkim.nativetoolkit.*` にする | **C**。今の bundle id（`ios.library.IosLibrary`、`unity.ios.plugin.*`）は持っていない逆 DNS の名前空間で、Android の D-15 で `android.library` を変えたのと同じ理由がある。2.0.0 を逃すともう一度破壊的変更が要る。モジュール名を保てば、Swift の利用者の `import IosLibrary` は変わらない。ライブラリのコードは bundle id を使っていない（grep で 0 件）ので、1.x が保存したものに影響しない見込み（8.6 で確かめる）。案は `com.jonghyunkim.nativetoolkit.IosLibrary`（段階 0g）と `com.jonghyunkim.nativetoolkit.IosLibraryCApi`（2b で作るとき）。サンプルのアプリ（`com.jonghyunkim.ios.nativetoolkit.example`）とテストのターゲットは変えない（7 章の更新のテストで、2.0.0 のサンプルが 1.x のサンプルを上書きするため）。B はモジュール名がぶつかる危険（`IosLibrary` は一般的な名前）を除けるが、Swift の利用者の `import` がすべて変わる。モジュール名を変えない理由と、ぶつかる危険はマニュアルに書く。どの案でも、1.x の `IosLibrary.framework` と 2.0.0 は同じアプリに入れられない（同じ名前の framework を 2 つの版で埋め込めない）ので、`unity-native-plugin` は 4 機能を一度に移す（D-20） |
| D-13 | `ntk_last_system_code()` に入れる値 | A: 常に 0。詳細は `os_log` に出す / B: `NSError` の code を入れる | **A**（Android の D-13 と同じ）。`NSError` の code は domain が無いと意味が一意にならず、domain を返す関数を足すと OS ごとの差が増える。完了の `system_code` も 0。設計で、`os_log` の subsystem とカテゴリを決める **1a（2026-10-31、利用者）**: 常に 0 のままにし、`_Thread_local` の C のファイルは持たない（Swift 6 は読めず、`@c` は変数を作れない）。8.2.1 の 1a-3 **第 1 部（2026-10-31）**: `os_log` は `os.Logger`、subsystem は capi の bundle id、カテゴリは機能名（P1-18。第 1 部 5.15） |
| D-14 | Swift 6 への移行（`migration` の `swift6-migration`）との関係 | 統合する / 分ける | **iOS の分を統合する**（Android の D-14、Windows の D-1 と同じ）。公開 API を変える直し（handler の `@Sendable`、`shared` の `@MainActor`、Share の Port の isolation）は破壊的変更の 2.0.0 で入れるのが安い。ブリッジは 0e でビルドから外す（D-22）ので、`migration` の案 C をブリッジに一括で当てる作業は無くなる。C ABI の新しいコード（スレッドをまたぐ登録の表）は最初から Swift 6 / complete で書く。macOS は `migration` に残し、macOS の C ABI のときに同じ扱いにする。段階 0e・0f で行う。**例外（2026-10-24、利用者）: UI テストのターゲット（`IosLibraryExampleUITests`）は strict concurrency を minimal、言語モードを Swift 5 のまま残す**。complete では 316 件の警告が出て、全部がランナーの信頼する部分にあるため（`results/2026-10-24-ios-c-abi-stage0e-working-notes.md` の 4 章） |
| D-15 | 最小 iOS | A: 18.0 のまま / B: 下げる（コードは 16.0 まで下げられる） | **A**（Android の D-18 と同じ扱い）。下げると配布の契約、試験の OS、版による分岐が増える。18 なら `Synchronization` の `Mutex` / `Atomic` が使え、手元の実機も 18 で、Swift の実行環境を足さずに C のアプリにリンクできる（0 章）。Unity（13〜15）と Flutter（15）の利用者に 18 を求めるのは 1.x と同じ |
| D-16 | Xcode と Swift の版 | ビルドする側と、利用者に求める版 | **決め直した（2026-10-31、利用者）: ビルドは Xcode 26 の最新の 26.6（Swift 6.3、macOS Tahoe 26.2 以上で動く）。利用者に求めるのは Xcode 26.3 以上。2.0.0 は 2026 年 11 月中に出すので Xcode 27 にはしない**。26.6 に上げるのは、D-10 の `@c @implementation`（Swift 6.3、Xcode 26.4 以上）を使うため。1a で D-10 の条件が成り立たず C の関数ポインタの表にするなら、26.3 のままにする。利用者の下限を 26.0 から 26.3 に上げたのは、新しいコンパイラで作った swiftinterface を古いコンパイラが読める保証が無く、手元で確かめられる下限が 26.3（Swift 6.2.4）だから。影響を受けるのは Swift で `import IosLibrary` する利用者だけで、C ABI だけを使う利用者（Unity など）は Xcode 26 のどの版でもよい。1a で、26.6 で組んだ雛形を 26.3 で読めること（smoke と `import IosLibraryCApi` / `import IosLibrary`）を確かめる。Xcode 27（Swift 6.4、iOS 27 SDK、macOS Tahoe 26.6 以上）への移行は 2.0.0 の後の別の段にし（`migration`）、App Store の要件が iOS 27 SDK になる 2027 年 4 月より前に終える。そのときに利用者の下限も決め直す。ビルドする Xcode を上げるときは、利用者の下限で読めることを確かめてから上げる（Android の Gradle 8.13 の consumer と同じ役。知見 1 章）。前の決定（2026-10-18）: ビルドは 26.3 のまま、利用者に求めるのは 26.0 以上（1a で 26.0 を入れて確かめる） |
| D-17 | 配布の経路 | A: `dist/` に xcframework とヘッダーを置く / B: A に加え、`dist/` に path の `binaryTarget` を持つ `Package.swift` を置く / C: SwiftPM の URL や CocoaPods で公開する | **A**。iOS の依存は OS の framework だけなので、Android の D-17（AAR だけでは androidx の依存が伝わらない）の問題は起きない。`IosLibraryCApi` が `IosLibrary` を要ることはマニュアルに書く。選択肢 C は別のトピックにする（CocoaPods の trunk は 2026-12-02 に読み取り専用になり、Flutter は 3.44 から SwiftPM が既定）。選択肢 B は段階 4 で、利用者の手順が短くなるなら足す（→ 段階 4 で足さないと決めた。手順は 2 つの XCFramework を Embed & Sign するだけで短い。段階 4 の結果の M-8） |
| D-18 | プライバシーマニフェストと署名 | マニフェスト / 署名: A 配る framework に署名しない（archive で `CODE_SIGNING_ALLOWED=NO`。利用者がアプリに埋め込むときに自分の証明書で署名する）/ B 今のまま（実機のスライスは個人の Apple Development の証明書、シミュレーターは ad-hoc）/ C 配布用の証明書で xcframework に `codesign --timestamp` する | **マニフェストは入れる**（`IosLibrary` に `PrivacyInfo.xcprivacy`。FileTimestamp の理由は C617.1 の見込みで、アプリのコンテナの中のファイルであることと、アーカイブのプライバシーのレポートで 1b に確かめる。`IosLibraryCApi` は理由の申告が要る API を使わない見込みで、2b で確かめる）。Apple は、理由の申告が要る API を使う SDK はマニフェストを持つよう求めている。**署名は A**。B は配布物に個人の氏名と Team ID を載せ続け、証明書が切れると利用者のビルドが失敗しうる（Apple の文書）。署名が必須なのは「commonly used SDKs」の一覧に入る SDK だけで、このライブラリは入らない。1.x の xcframework そのものも署名していないので、Xcode 15 以降の署名者の検証で、利用者の側に変化は出ない見込み（1a で確かめる）。`check_ios_dist.py` で、実機のスライスに署名が無く、シミュレーターのスライスはリンカーの ad-hoc の署名だけであることを照らす（7.3）。1a で、利用者のアプリの Release のアーカイブの中で 2 つの framework がアプリの証明書で署名し直されていることを確かめる **1a（2026-10-31、利用者）**: 実機向けの署名の確かめ（アーカイブ、Team ID、Embed & Sign の署名し直し）は、`unity-native-plugin` の agent の Release のアーカイブで行う。シミュレーター向けの Embed & Sign と署名の確かめは 1a で通った。8.2.1 の 1a-4 |
| D-19 | 版 | `IosLibrary` と C ABI の版 | **どちらも 2.0.0**。`UnityIosPlugin` を消すのは破壊的変更で、Swift 6 の注釈・エラーの case・bundle id で `IosLibrary` の公開 API も変わる。Windows・Android も 2.0.0 にした。製品のリリース版は 2b の終わりに決め、`dist/<リリース版>` を作る（2c がその dist で検証するため。5 章） |
| D-20 | `unity-native-plugin` の移し方 | A: 4 機能を一度に移す / B: 1 機能ずつ | **A**（D-12 の帰結）。1.x の `IosLibrary.framework` と 2.0.0 を同じアプリに入れられないため。2c の申し送りで、Android の包み（`user_data` の表、所有権ごと渡すハンドル、例外の try / catch、構造体の配置のテスト）をそのまま使えることと、通知の `.mm` が要ること（D-4）を示す |
| D-21 | 試験の環境 | 基準を取る環境 | **実機の iPhone XS（iOS 18.7.2）と、シミュレーターの iOS 26.2 の 2 つ**（Android の Pixel とエミュレータに当たる）。実機は 0d の前につなぐ必要がある。**実機は利用者の私物**なので、危ない操作（アプリの削除・再インストール、権限のリセット、設定の変更、再起動、クリップボードを書き換える・読むテスト、Share のシートから実在のアプリへ送りうる操作、通知センターや springboard を操作する UI テスト、写真・ファイルへの保存）は、1 回ごとに利用者の許可を得てから行う（2026-10-18、利用者の指示）。システムの自動更新を切るかも利用者に尋ねる。版が変わったら基準を取り直す。実機がつながらない間は iOS 18.3 のシミュレーターで代わりに流せるが、基準にはしない |
| D-22 | 段階 3 までのブリッジの扱い | A: 0e でワークスペースのビルドと `test_ios.sh` の基準から外し、ソースは 1b の参照のために段階 3 まで残す / B: 段階 3 まで、組めるようにする最小の直しを続ける | **A**。0e〜1b で `IosLibrary` の公開 API が何度も変わり、Swift 5 のままのブリッジを追従させると、直し方によってスレッドなどの動作が変わり、出荷もしない（Unity は `dist/1.13.0` を使う）。外す前（0d の後、0e の前）に、ブリッジのテスト（`UnityIosPluginTests` 83 件）を一度流し、結果を `results/` に保存する（`test_ios.sh` の基準には入れない）。1.x の直しが要るときは、タグ `1.13.0` から別のブランチで行う |

### 8.2 段階 1a で確かめること

| 項目 | 確かめ方 | 影響する決定 |
|---|---|---|
| dynamic の framework で、`EXPORTED_SYMBOLS_FILE` によって `ntk_*` だけを出せるか。Swift の受け口を隠す 3 つの案（D-10）のどれが成り立つか | 雛形の `IosLibraryCApi` を組み、`nm -gU`、`Headers/`、`Modules/` を確かめる | D-9・D-10・D-11 |
| Objective-C の実行時のクラス名に固有の接頭辞を付けられ、ほかの framework の同じ名前のクラスとぶつからないか | `objc_copyClassList` と `class_getImageName` で `IosLibraryCApi` のクラスを全部挙げる | D-11（1a で確かめた: `@objc` のクラスは無く、モジュール名で区切られる。1a 入口 4.3） |
| xcframework の `Headers/NativeToolkitC/*.h` と module map で、C / Objective-C / Swift の利用者がヘッダーを使えるか | 雛形の smoke | D-9 |
| 本物の Unity（6000.4.2f1）の Xcode プロジェクト（release ビルド）に 2 つの xcframework を入れ、`DllImport("__Internal")` で `ntk_version()` とコールバック付きの関数を呼べるか | `unity-native-plugin` の agent が、書き出した Xcode プロジェクトに手で入れ（5 章の 1a の行）、実機（iPhone XS）で動かす。`PostBuildProcessor` は development ビルドで埋め込まないので release で行う。こちらは雛形と申し送りを出す | D-9（知見 1 章の D-10 の反省） |
| Unity で、`.mm`（`AppDelegateListener` / `kUnityWillFinishLaunchingWithOptions`）から delegate を入れると、コールドスタートのタップと起動のきっかけの通知を受けられるか。Unity の通知パッケージ（`com.unity.mobile.notifications`）を入れたときに、どちらが後に入るか。こちらが必ず後に入る形（`didFinishLaunching` の受け手など）でも、コールドスタートのタップを受けられるか | `unity-native-plugin` の agent が、実機で、アプリを止めてから通知をタップする。リンクの順を入れ替える | D-4・D-7 |
| Unity の root の ViewController の上に `UIAlertController` や Share のシートを出したときに、ゲームが止まるか（知見 1 章の D-7） | `unity-native-plugin` の agent が、実機で、Dialog を出したままフレームが進むかを見る | 第 1 部の前面の扱い |
| `UNUserNotificationCenter` の delegate の転送。組み合わせの軸: メソッド 3 つ（`willPresent`、`didReceive`、`openSettingsFor`）× 前の delegate の振る舞い（実装しない、同期で completion、非同期で completion、2 回 completion、completion を呼ばない）× 通知の種類（ライブラリの通知、ホストの通知、印の無い 1.x の通知）× 時期（入れる前、入れた後、ホストが後から差し替え）× `responds(to:)` の真偽。completionHandler がちょうど 1 回か。delegate のメソッドが呼ばれるスレッド | 雛形の delegate と、前の delegate を持つ小さなアプリ。組み合わせの表は第 1 部に置き、1b のテストにする | D-7 |
| 入れる関数を main 以外から呼んだときに同期のエラーになり、main から呼んだときは戻る前に delegate が設定されているか | 雛形の関数 | D-4・D-6 |
| UIKit の例外（iPad で基点の無い popover など）が、main に積んだブロックの中で起きたときの振る舞い | 雛形で、main に積んだブロックの中で例外を起こす | D-10 |
| `_Thread_local` の `ntk_last_system_code` | 複数のスレッドから呼ぶ | D-13 |
| `NSString` の対になっていないサロゲートと U+0000 の `UTF8String` での振る舞い | クリップボードに置いて読む | 8.6 の UTF-8 |
| Xcode 26.6 で組んだ 2.0.0 の雛形の xcframework を、利用者の下限の Xcode 26.3 で使えるか（smoke と `import IosLibrary`） | Xcode 26.6 を入れて組み、26.3 で smoke と `import IosLibrary` を組む | D-10・D-16 |
| 署名の無い framework の xcframework を、Xcode の署名者の検証で問題なく使えるか。利用者のアプリで Embed & Sign できるか。Release のアーカイブの `.app/Frameworks` の 2 つの framework が、アプリの証明書で署名し直されているか | 雛形の smoke（こちら）と Unity（`unity-native-plugin` の agent）。アーカイブに `codesign --verify --deep --strict` と Team ID の確認を流す。可能なら Organizer の Validate App も行う | D-18 |
| C ABI のテストを XCTest から ASan / TSan で流せるか。TSan が実機で動くか | 雛形のテスト | 7.4 |

#### 8.2.1 段階 1a で決めたこと（2026-10-31、利用者。どれも推奨のとおり）

作業の記録: `results/2026-10-31-ios-c-abi-stage1a-entry-working-notes.md`（入口・配布・小さな振る舞い）、`results/2026-10-31-ios-c-abi-stage1a-delegate-working-notes.md`（通知の delegate と入れる関数）。雛形は `results/probes/stage1a/`。

| ID | 決めたこと | 理由 |
|---|---|---|
| 1a-1 | C の入口は `@c @implementation`（D-10）。関数は `public`、Swift の名前は C の名前と同じにする | 条件 (1)・(2) が成り立ち、1 関数を 1 か所に書ける（関数ポインタの表は 3 か所で、行数が約 3 倍） |
| 1a-2 | `IosLibraryCApi` は `EXPORTED_SYMBOLS_FILE` で `_ntk_*` だけを出し、Swift のモジュールと `-Swift.h` を配らない。内部の C の名前は `ntk_` で始めない。2a の照合で、ヘッダーの関数の一覧と公開のシンボルが一致することを確かめる | ヘッダーにあって実装が無い関数をコンパイラーが止めない |
| 1a-3 | `ntk_last_system_code` は常に 0（D-13）。`_Thread_local` は持たない | 要らず、Swift 6 と `@c` で扱えない |
| 1a-4 | 実機向けの署名の確かめは `unity-native-plugin` の agent の Release のアーカイブで行う（D-18） | どのみち利用者の Team で署名する |
| 1a-5 | 機能のヘッダーは `__has_include` で framework の形を先に書き、モジュールの検証は有効のままにする | Android・Windows と同じ `#include "Common.h"` はモジュールの検証で必ず誤りになる。検証を切ると module map の誤りを見つけられない |
| 1a-6 | 誰も受けない、印の無い通知はライブラリが扱う | 1.x の通知とホストの通知は見分けられない |
| 1a-7 | ライブラリの通知（userInfo に印がある）は前の delegate に見せず、ライブラリがその場で 1 回完了する | 前の delegate が completion を持つと、ライブラリの操作まで止まる |
| 1a-8 | 前の delegate が completion を呼ばないときの期限（watchdog）は入れない。渡す completion は 1 回だけ通す包みにし、2 回目を捨てる。循環（ホストが入れ直して自分の前に転送する）を防ぐ | 早く呼ぶとホストの処理の途中でアプリが止まりうる。循環は再帰で落ちた。範囲は第 1 部 P1-21（最初の転送の呼び出しの中の同期の戻りだけを止め、ほかは契約の外） |
| 1a-9 | 入れる関数を main 以外から呼んだら、すぐ新しいエラーの番号を返す | Android の Notification のエラーに当たるものが無い。main を待たずに返せることを確かめた。番号は `NTK_NOTIFICATION_ERROR_WRONG_THREAD = 16`（第 1 部 P1-7） |
| 1a-10 | ホストに差し替えられた後で入れる関数がもう一度呼ばれたら、入れ直して成功を返す。自動では入れ直さない | ホストが明示的に呼んだ要求。自動だとホストと奪い合う |
| 1a-11 | 起動の後に呼ばれたら、成功を返してログに出す | scene のアプリでは関数の中で正しく判定できない |
| 1a-12 | 印のある push はライブラリの通知としない。ライブラリの通知の `didReceive` の completion は、イベントを受け手に渡す main の処理の後に呼ぶ | ライブラリは push を出さない。背景のアクションで利用者のコールバックの前にアプリが止まるのを避ける |
| 1a-13 | ホストから応答を渡してもらう C の関数は 2.0.0 では足さない | `unity-native-plugin` の agent の結果で、入れる時期が間に合わないと分かったら足す |

ほかに分かったこと（第 1 部で扱う）: 転送の包みは、システムの completion が `Sendable` でないので Swift 6 で `@unchecked Sendable` が要る（抜け道の例外として理由を記録する）。main に積んだ処理の中の UIKit の例外は捕まえられずに落ちるので、起こさない検査（共有のシートの基点など）を入口で行い、テストは iOS 18 の iPad でも流す。UTF-8 は、Swift の `String` にしてから U+0000 を U+FFFD に置き換える。XCTest の ASan / TSan はシミュレーターで動く。実機か Unity でしか確かめられないこと（`openSettingsFor` をシステムから呼ばせる、背景のアクションの completion を呼ばない場合、Unity の起動の処理の中で入れる時期、通知のパッケージとの順番、Dialog を出したままゲームが進むか、実機の TSan）は、`unity-native-plugin` の agent への申し送りに入れる。

**unity-native-plugin の 1 回目の確かめ（2026-10-31）**: U-1・U-2 は合格（開発用の署名だけ）、U-5・U-8 は P1-11・P1-12 の推奨どおり、U-9 は C# の例外で落ちる（P1-16 の想定どおり）、U-10 は実機の ASan の報告が 0（ASan の版はアプリを組む Xcode と同じ版でないと動かない）。`results/2026-10-31-ios-c-abi-unity-handoff-1-results.md`。2 回目（通知）は向こうで実機の段階ごとに利用者の許可を得て流す

**unity-native-plugin の 2 回目の確かめ（2026-10-31）**: U-3 は `kUnityWillFinishLaunching` でも `didFinishLaunching` でもコールドスタートのタップに間に合った（1a-13 の関数は足さない）。U-4 はライブラリがパッケージ 2.5.0 の後に入れば共存でき、`didFinishLaunching` ならリンクの順に関わらず後に入る。パッケージは転送せず、C# の `AuthorizationRequest` のたびに delegate を入れ直す。U-6 の背景のアクションは 1 回だけ届き、アプリは止められなかった。U-7 は後ろに移ってから約 3 秒は `willPresent` が呼ばれる。決めたこと: P1-22 を前面に出す応答だけに絞る（H2-1）、Unity は `didFinishLaunching` で入れる（H2-2）、パッケージの入れ直しはホストが入れ直して補う（H2-3）。`results/2026-10-31-ios-c-abi-unity-handoff-2-results.md`。本物の Unity での確かめ（U-1〜U-10）はこれで終わった

### 8.3 ツールチェーンの版（D-14・D-15・D-16）

2026-10-18 に調べた。利用者が組めなくなる版は使わない、を基準にする。

**手元の環境**: Xcode 26.3（17C529）が 1 本だけ（`/Applications/Xcode26.3.app`。2026-10-31 に Xcode 26.6（17F113、Swift 6.3.3）を `/Applications/Xcode26.6.app` に並べて入れた。`xcode-select` は 26.3 のまま）、Swift 6.2.4、iOS 26.2 SDK、macOS 26.3（25D125）。シミュレーターのランタイムは iOS 16.4 / 17.4 / 18.3 / 26.2。実機は iPhone XS（iOS 18.7.2）。今の 1.3.0 の配布物も Xcode 26.3 で作られている（`DTXcode` 2630、swiftinterface の `swiftc` は 6.2.4、`-swift-version 5`）。2.0.0 の配布物でも、`swiftc --version` と `DTXcodeBuild` を段階の結果に記録する。手元の Flutter は 3.7.0（fvm）で、`NativeCallable.listener` も build hook も無い。

**利用者の側の上限**:

| 利用者 | Xcode（Swift） | 最小 iOS | ネイティブの組み込み方 |
|---|---|---|---|
| App Store Connect（全員） | 26.0 以上が必須（2026-04-28 から） | 13 以上（2026-09-09 から） | - |
| Unity 6000.0 LTS | 15 以上を推奨 | 13 以上 | `DllImport("__Internal")`。プラグインは UnityFramework にリンクされる |
| Unity 6000.3 LTS / 6000.4 / 6000.5 | 16 以上を推奨 | 15 以上 | 同上 |
| Unity Build Automation | 最大 26.5.0、既定 26.3.0。27 は無い | - | - |
| Flutter stable 3.47.7 | 15 が必須、16 を推奨 | ひな形は 15.0 | `dart:ffi`。推奨は build hook の `DynamicLoadingBundled` |
| React Native（main） | 16.1 以上 | 15.1 以上 | 未確認 |
| Godot 4.7.2 | 未確認 | 既定 15.0 | GDExtension の xcframework（静的なら埋め込まず、dylib なら framework にして埋め込む） |

ここから、**利用者に求めてよいのは Xcode 26.0（Swift 6.2）まで**とした。2026-10-31 に、利用者の下限を **Xcode 26.3（Swift 6.2.4）** に決め直した（D-16）。手元で読めることを確かめられる版で、ビルドを 26.6（Swift 6.3）に上げるため。最小 iOS は、どの利用者も既定（13〜15）から 18 に上げる必要がある（1.x と同じ）。

Unity の iOS は、iOS 27 SDK で組むアプリに scene のライフサイクルを求める TN3187 に、6000.0.68f1・6000.3.8f1・6000.4.0b8・6000.5.0a3 以降で対応している。ライブラリは前面の scene から key window を探す（今も `connectedScenes` を使っている）ので、scene の有無の両方で動くことを 0a で確かめる。

**上げる版**:

| 対象 | 今 | 上げる先 | 段 | 理由・注意 |
|---|---|---|---|---|
| Xcode（ビルドする側） | 26.3 | 26.6（Swift 6.3） | 1a | D-16（2026-10-31 に決め直した）。D-10 の `@c @implementation` が成り立たなければ 26.3 のまま |
| Xcode（利用者の下限の確かめ） | - | 26.3（手元にある） | 1a | D-16。前の決定は 26.0 |
| Swift の言語モード | 5.0 | 6 | 0f | D-14。ブリッジは 0e でビルドから外す（D-22）。**済み（0f）**。`IosLibrary`、`IosLibraryTests`、サンプル、`IosLibraryExampleTests`。`IosLibraryExampleUITests` は Swift 5（D-14 の例外） |
| `SWIFT_STRICT_CONCURRENCY` | 未設定（minimal） | complete | 0e | **済み（0e）**。プロジェクトの階層で固定。`IosLibraryExampleUITests` だけ minimal（D-14 の例外）。警告は 0e の前の 423 件（うち `IosLibrary` 104 件）から 0 件 |
| `SWIFT_DEFAULT_ACTOR_ISOLATION`、upcoming feature | 未設定 | 明示的に固定する | 0e | Xcode 26 の推奨設定で変わると、公開 API の意味が変わりうる。**済み（0e）**。`nonisolated`、`SWIFT_APPROACHABLE_CONCURRENCY=NO`、upcoming feature 18 個を `NO`（作業の記録 2.4）。0f で見直した。Swift 6 の 4 つのターゲットでは 13 個と `SWIFT_STRICT_CONCURRENCY` が効かないが、Swift 5 の UI テストのターゲットのために残した（0f の作業の記録 2.4） |
| 最小 iOS（framework、サンプル） | 18.0 | 18.0 のまま | - | D-15 |
| 最小 iOS（テストのターゲット） | 18.2 | 18.0 | 0e | 本体とのずれを直す。**済み（0e）** |
| `MACH_O_TYPE` | dynamic | dynamic のまま | - | D-9 |
| `BUILD_LIBRARY_FOR_DISTRIBUTION` | YES | YES（`IosLibrary`）。`IosLibraryCApi` は `NO`（Swift の公開面を配らない。第 1 部 P1-19） | - | D-10 |
| 署名 | Automatic（実機は個人の証明書） | 配る framework は署名しない | 2b | D-18 |
| bundle id | `ios.library.*`、`unity.ios.plugin.*` | `com.jonghyunkim.nativetoolkit.*` | 0g | D-12 |
| `objectVersion` / `LastUpgradeCheck` | 77 / 1620（Xcode 16.2） | 77 / Xcode 26 の推奨設定を反映 | 0e | 変わる build setting の差分を全部記録する。**未反映**（作業の記録 2.3。推奨設定の一覧は Xcode の画面でしか見られないので、利用者が見て決める） |
| C の入口 | `.m` の `extern "C"` | Swift の `@c @implementation`（`ntk_*`、手書きのヘッダー。Objective-C は使わない。1a-1、第 1 部 5.3） | 2b | D-10 |

出典: Xcode の対応表（https://developer.apple.com/support/xcode/ ）、App Store Connect の要件（https://developer.apple.com/news/upcoming-requirements/ ）、Unity の iOS の要件（https://docs.unity3d.com/6000.0/Documentation/Manual/ios-requirements-and-compatibility.html と 6000.3 / 6000.4 / 6000.5 の同じページ）、Unity Build Automation の Xcode（https://docs.unity.com/en-us/build-automation/reference/available-xcode-versions ）、Unity の UIScene の対応（https://discussions.unity.com/t/info-apple-update-your-editor-to-receive-uiscene-lifecycle-support/1709065 ）、TN3187（https://developer.apple.com/documentation/technotes/tn3187-migrating-to-the-uikit-scene-based-life-cycle ）、Flutter の対応（https://docs.flutter.dev/reference/supported-platforms ）。

### 8.4 決めないこと

- macOS の C ABI（D-1）。iOS の後に別のトピックにする
- SwiftPM の URL や CocoaPods での公開（D-17 の選択肢 C）。別のトピックにする
- static の framework の配布物（D-9 の選択肢 C）。要る利用者が出たら足す
- `IosLibrary` にあってブリッジに無い機能の C ABI（D-5 の B）。2.0.0 の後に関数を足す
- iOS の CI。Windows の段階 7 と同じく、別に行う
- App Extension からの利用
- Flutter・Rust・Godot・React Native での動作の確認。2.0.0 で確かめる利用者は Unity（1a と 2c）と smoke の C / Objective-C のアプリだけで、ほかはマニュアルに「確かめていない」と書く。手元の Flutter は 3.7.0 で、Dart が main で動く 3.29 より古く、`NativeCallable.listener` も無い。Flutter の delegate の共存（`FlutterAppDelegate`）も確かめない
- 機能ごとの配布物（`feature-split-distribution`）。全 OS の C ABI の後に決める。ただし C の入口とヘッダーは機能ごとに分けておく

### 8.5 出典（調査で使った公式の文書）

- Swift の `@c`（SE-0495）: https://github.com/swiftlang/swift-evolution/blob/main/proposals/0495-cdecl.md 、Swift 6.3 のリリース: https://swift.org/blog/swift-6.3-released/
- Objective-C の例外と Swift: https://developer.apple.com/documentation/swift/handling-cocoa-errors-in-swift
- XCFramework の作り方: https://developer.apple.com/documentation/xcode/creating-a-multi-platform-binary-framework-bundle 、署名の検証: https://developer.apple.com/documentation/xcode/verifying-the-origin-of-your-xcframeworks
- 第三者の SDK の要件: https://developer.apple.com/support/third-party-SDK-requirements/ 、プライバシーマニフェスト: https://developer.apple.com/documentation/bundleresources/privacy-manifest-files 、理由の申告が要る API: https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api
- ビルドの設定（`EXPORTED_SYMBOLS_FILE`、`GENERATE_PRELINK_OBJECT_FILE`）: https://developer.apple.com/documentation/xcode/build-settings-reference
- 起動の時間（main の前に走るコード）: https://developer.apple.com/documentation/xcode/reducing-your-app-s-launch-time
- UIKit の main スレッド: https://developer.apple.com/documentation/uikit 、`UNUserNotificationCenter`: https://developer.apple.com/documentation/usernotifications/unusernotificationcenter 、delegate（起動の終わりまでに設定する）: https://developer.apple.com/documentation/usernotifications/unusernotificationcenterdelegate
- `UIWindowScene.keyWindow`: https://developer.apple.com/documentation/uikit/uiwindowscene/keywindow 、起動のときの通知（scene）: https://developer.apple.com/documentation/uikit/uiscene/connectionoptions/notificationresponse
- Unity の iOS のネイティブのプラグイン: https://docs.unity3d.com/6/Documentation/Manual/ios-native-plugin-create.html 、コールバック: https://docs.unity3d.com/6000.3/Documentation/Manual/ios-native-plugin-call-back.html
- Unity の通知パッケージ（delegate の上書き）: `Unity-Technologies/com.unity.mobile.notifications` の `Runtime/iOS/Plugins/UnityNotificationLifeCycleManager.mm`
- Flutter の iOS の C の呼び出し: https://docs.flutter.dev/platform-integration/ios/c-interop 、ネイティブのコードの組み込み（build hook）: https://docs.flutter.dev/platform-integration/bind-native-code 、スレッドの統合: https://docs.flutter.dev/release/breaking-changes/macos-windows-merged-threads
- Dart の `NativeCallable.listener`: https://api.dart.dev/dart-ffi/NativeCallable/NativeCallable.listener.html 、`StaticLinking`: https://pub.dev/documentation/code_assets/latest/code_assets/StaticLinking-class.html
- Flutter の SwiftPM: https://docs.flutter.dev/packages-and-plugins/swift-package-manager/for-plugin-authors 、CocoaPods の trunk: https://blog.cocoapods.org/CocoaPods-Specs-Repo/
- Godot の iOS のプラグイン: https://docs.godotengine.org/en/stable/tutorials/platform/ios/ios_plugin.html

### 8.6 設計で決めること

決定（D-n）ではないが、設計書で必ず決める項目。

| 項目 | 設計書 |
|---|---|
| 前面の扱い: 前面の scene と key window の探し方、アプリが後ろにいるときのエラー、同時の要求（待たせるか断るか）、取り消し、バックグラウンドへの移り変わり、アクションシートと Share の iPad の基点（C ABI から矩形を渡すか） | C ABI 第 1 部（**決定**。5.13） |
| `release` の状態機械（D-6）。受け付けた / 拒んだ / 取り消した / 終わった、と失敗の経路（入口での拒否、積んだ後の解除、コールバックの中での解除）を最初から表に入れる | C ABI 第 1 部（**決定**。5.7） |
| 利用者のコールバックの例外と、Objective-C・UIKit の例外の扱い（D-10） | C ABI 第 1 部（**決定**。5.11） |
| 通知の delegate（D-4・D-7 の「第 1 部で決めること」） | C ABI 第 1 部（**決定**。5.12） |
| 文字列の変換: `NSString` は対になっていないサロゲートを持てる（ほかのアプリが置いたクリップボードなど）。出力で U+FFFD に置き換え、U+0000 も U+FFFD にする（AC-19 / E-16）方法 | C ABI 第 1 部（**決定**。5.9） |
| Swift の受け口の隠し方（D-10）と、Objective-C の実行時のクラス名の接頭辞（D-11） | C ABI 第 1 部（**決定**。5.3・5.4） |
| イベントを保つ件数・期限・順序・重複（4 章） | Swift の API（**決定**。設計書 8.4、S-P10: 32 件、期限なし、受けた順、重複を除かない。C ABI の受け口の保ち方は第 1 部 5.12.7） |
| 1.x が OS に保存したもの（予約した通知の identifier と userInfo、登録した category、表示中の通知）が 2.0.0 でどう扱われるか。印の無い 1.x の通知のタップを、どの受け手に渡すか。bundle id の変更（D-12）が影響しないこと | Swift の API（**決定**。設計書 8.5.6、S-P17: 何もしない。更新のテストは 1b の後に設計する→2026-11-21 に作って通した。7 章） |
| エラーの case の直し方と、C ABI のエラーの番号への対応表 | Swift の API（**決定**。設計書 10 章、S-P7: case と写す名前）・C ABI 第 2 部（番号の付け方は第 1 部 P1-7: `scripts/common/c_abi_error_numbers.json` の OS をまたいだ表） |
| ログの規則: 秘密の値（パスワード、入力欄、通知の返信、クリップボードの本文、通知と Share の内容）を伏せる。`print` を `os_log` にするか、Release で出すか。C のコードのログの規則。`agent-rules/coding-rules/ios.md` を直してから 1b に入る | Swift の API（**決定**。設計書 8.7、S-P21: `os.Logger` を直に呼び `privacy:`、C ABI は P1-18 のまま。`ios.md` の方針の部分は 2026-10-31 に書いた。`os.Logger` の書き方は 1b の T-01・T-02 と一緒に書く） |
| プライバシーマニフェストの理由の申告の一覧（使っている API の棚卸し）と、アーカイブのプライバシーのレポートでの確かめ | Swift の API（**決定**。設計書 8.8: FileTimestamp の C617.1 だけ。1b の終わりの棚卸しの `grep` でも増えていない。レポートは MS-10 で、利用者が Organizer で作る（1b の作業の記録 20.9）。**済み**（2026-11-14。レポートは白紙、マニフェストは FileTimestamp・C617.1。段階 2 の作業の記録 17.15）） |
| 戻り値の無い Notification の操作を、完了とエラーを返す形にするか（6 章） | C ABI 第 2 部（**決定** P2-6: 完了を持つ `_async`） |
| C ABI から表示元（`presenter`）を渡す口を設けるか。第 1 部 P1-11 の C では C ABI の受け口は前面を探すだけで、複数の window を開ける iPad ではどちらの window に出すかは決まらない（1b の G-6）。Swift の利用者は `.viewController(_:)` で渡せる | **決定（2026-11-01、利用者。1b の作業の記録 21 章の 6）**: 2.0.0 の C ABI には設けない（P1-11 の C のまま）。第 2 部の C のヘッダーとマニュアル（段階 4）に「複数の window を開ける iPad では、どちらの window に出すかは決まらない」と書く。後から足すなら P1-11 の決め直しで、利用者が決める |
| userInfo の JSON の `null`（`NSNull`）を C ABI で落とすか断るか（`IosLibrary` は 1b C6 から `invalidUserInfo` で断る。S-P15） | C ABI 第 2 部（1b の作業の記録 18 章の 6 の決定で第 2 部に回した。**決定** P2-7: `null` は `INVALID_PARAMETER` で断る） |
| `unity-native-plugin` に渡す対応表の範囲: EditMode の JSON のテスト 126 件は意味を失うので、何を基準に作り直すか（実物を数えてから書く。知見 3 章） | C ABI 第 2 部（**数えた（2026-11-07、TC-1）: `unity-native-plugin` の `1c246a3` で JSON 126 件、iOS の EditMode 212 件。行き先は `results/2026-11-07-ios-c-abi-stage2c-handoff.md` の 6.3**） |
| マニュアルの見出しのアンカーが、ほかの OS の節とぶつからない付け方 | **決定（2026-11-21、段階 4 の M-5）**: 見出しは OS ごとに同じ名前のまま、目次の `-1`・`-2` を正しく使い、`verify_manual.sh` の検査 8 で守る |
