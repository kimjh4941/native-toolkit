# 更新のテストの設計（macOS: 1.14.0 のサンプルから 2.0.0 へ）

- 日付: 2026-12-05
- 状態: **v4（前提の確かめ UQ-1・UQ-2・UQ-4・UQ-6・UQ-7 の後。どれも潰れでない）**。v1 は 4 つの組（A〜D）・14 の変異の下書きだった。v2 で利用者の「絞って作る」（2026-12-05）に合わせ、組を A・B・C の 3 つ（7 件）、変異を 5 つにし、Q-1〜Q-5 を決めた。v2（`1486b97d`）を Codex（A3 B1 C1）と Claude のサブエージェント（A0 B8 C11）がレビューし、v3 ではその指摘をソースで確かめて直した（対応は 14 章）。主な直し: 発火の時刻をテストが決めて後半に渡す（UG-6）、更新の型の計画と要約（UG-13）、公開する記録の名前と `upgrade.json`（UG-13・UG-20）、UX が落ちたときの扱い（UG-19）、前提の潰れの基準と順（10 章）、DoD に書く文（12.1）。v3.1: v3 を Codex が絞って確かめ（v2 の A 3 件は閉じた。新しい A 1 件）、`.xctestrun` の写しの `__TESTROOT__` を両方とも今の組み立ての置き場に展開する形に直した（UG-4）。16 章（2026-12-06）: 実装のレビューの対応（DB の削除の口、印の実行の id、登録の外しの確かめ、読めないことを失敗に、変異の厳しい判定）と、両 VM での確かめ
- 対象: DoD（`plans/2026-11-22-macos-c-abi-dod.md`）の「1.x（1.14.0 のサンプル）から 2.0.0 への更新のテストで、予約した通知・category・表示中の通知が壊れない（起動したコピーの道を記録している）」。UI テストの設計書（`designs/2026-11-23-macos-c-abi-ui-test-design.md`）の 1 章の「対象外」の行で、「1b の後に別に設計する。iOS の更新のテストの設計書と同じ扱い」とした
- 期待値の元: Swift の API の設計書（`designs/2026-11-30-macos-c-abi-swift-api-design.md`）の SW-23（1.x が OS に保存したものには何もしない。1.x の通知は取り消し・一覧で今と同じに扱い、クリックはホストの delegate が `didReceive` を持てばホスト、無ければライブラリのイベント。1.x が登録した category は残る）、SW-22（category の変更は OS の今の一覧を読み直して 1 つずつ当てる）、SW-20（印の無い通知の userInfo）、SW-17・SW-18（delegate を入れる口と起動のきっかけ）。決定の文書の D-12 と 0g の作業の記録（`results/2026-11-29-macos-c-abi-stage0g-working-notes.md` の 16 行: サンプルのアプリの bundle id は、この更新のテストのために変えなかった）
- 手本: iOS の更新のテスト。設計書 `artifact/topics/ios-c-abi/designs/2026-11-21-ios-c-abi-upgrade-test-design.md`（`3b497665`、結果は `48189073` で 9 章に足した）、実装 `d6e7375a`（`scripts/ios/test_ios_upgrade.sh`、`UpgradeUITests.swift`、`Support/LegacySampleApp.swift`、`ios_ui_runner.py` の `SCRIPT_ONLY_CLASSES`・`UPGRADE_STEPS`・`upgrade-judge`）、単体テスト `baa07dcb`（印の無い 1.x の要求が一覧にそのまま出て、`identifier` で取り消せる）
- 土台にするもの: UI テストの設計書 6.3（`scripts/mac/test_mac.sh` と `scripts/mac/mac_ui_runner.py`。VM の資格・受け渡し・同一性の束ね・判定・通知の UI の立て直し）、`scripts/mac/ntk_vm_lock.py`（共用の VM の錠）
- この文書を書く間にしたこと: ソースと git を読んだだけ（`git show 1.14.0:…`、今の木のサンプル・ライブラリ・テスト・スクリプト）。**VM もテストも動かしていない**。10 章の前提はどれも確かめていない

印:

| 印 | 意味 |
|---|---|
| F-n | 読んで確かめた事実（2 章） |
| UG-n | この文書の決めること（4 章） |
| UA1〜UC2b | テスト（5 章。iOS と同じく、組の文字と半分の番号） |
| UX-n | スクリプトの確かめ（5.5） |
| UM-n | 変異（7 章） |
| UQ-n | 実装の前に VM で確かめる前提（10 章） |

---

## 1. 目的と範囲

1.x の `MacLibrary`（1.3.0。1.10.0〜1.14.0 のリリースで同じ版）が OS に残したもの（予約した要求、表示中の通知、登録した category、通知の権限）が、同じアプリを 2.0.0 に置き換えた後も壊れずに扱えることを確かめる。あわせて、1.x の通知のクリックで**どのコピーが起動したか**（LaunchServices が選んだアプリの束の道）を毎回記録する（DoD の括弧の中）。

単体テストとの分け方（v3 で明記。Codex の B1・C1）:

- **一覧・取り消し・削除**: 単体テストは、写した値（`ScheduledNotification` など）を差し込んで一覧の写しを見るだけで、本物の `NotificationRepositoryImpl` が OS の要求を印で絞らずに含めることは見ていない（F-20）。**組 A がその結合の確かめ**で、本物の `UNUserNotificationCenter` が返す 1.x の要求を、本物の 2.0.0 の一覧・取り消し・削除が扱うことを VM で見る
- **category**: 1.x の category が残ることを 2.0.0 が**壊さない**のは、category を変えるときに OS の今の一覧を読み直して同じ id だけを置き換える `NotificationCategoryQueue` の働き（SW-22。F-19）で、それは偽の中心の単体テスト（`NotificationOperationTests.categoriesChangeOneAtATimeAndKeepTheOthers`）が見る。組 C は、**更新を越えて 1.x の category がそのまま使える**こと（2.0.0 は category を変えずに使うだけ）を見る。2.0.0 が category を登録・削除したときに 1.x のほかの category が残るかは、UI では見ない

| 含む | 含まない（理由） |
|---|---|
| 15 の VM（`ntk-macos-15-new`、15.8.3）と 26 の VM（`ntk-macos-26`、26.6.2）での自動のテスト（UG-1） | この Mac（D-21 の見直しの後、UI テストはこの Mac で流さない。アプリの置き換え、通知の許可と記録の消去はどれも私物の通知センターに触れる） |
| 予約と表示中の通知の一覧・取り消し・削除、権限の残り（組 A。本物のリポジトリの結合の確かめ。表示中の通知が壊れないことはここで見る） | **更新の前に 1.x が表示した通知を、更新の後に通知センターから押すこと**（v1 の組 D。1.15.0 では対象外: 通知センターの一覧を開いて押す口が無く（F-11）、VM で押せるか（v1 の UQ-9）を測っておらず、作る時間を取らない（2026-12-05、利用者の「絞って作る」）。応答の経路は組 B と同じ `didReceive` で、表示中の通知が一覧に出て消せることは組 A で見る。iOS の 1 章の同じ除外と同じ扱い。DoD の記録に書く（12.1）） |
| 止まった 2.0.0 に向けての 1.x の予約の発火と、バナーのクリックからのコールドスタート（組 B） | 1.14.0 より前（`MacLibrary` 1.3.0 は 1.10.0 から 1.14.0 まで同じ。1.0〜1.2 は対象外） |
| 前面の 2.0.0 での 1.x の予約の発火と、1.x の category のアクション（15 は返信、26 は `Open`。UG-9）（組 C） | C ABI と Unity（`unity-native-plugin` の側。1.x の `UnityMacPlugin` も通知は 1.x の `MacLibrary` で出すので、OS に残るものはこの文書と同じ。向こうには頼まない。13.1 の Q-4） |
| 起動したコピーの記録（置いた場所の相対の道と印、登録されたコピーの数、起きたプロセスの `notification.launchCopy`。UG-20） | Dialog・Share・Clipboard（DoD は通知だけ。Clipboard の名前付きの貼り付け板は DoD の外） |
| | ホストの delegate が無いときの印の無い通知の扱い（サンプルはいつもホストの delegate を置く。F-5。その枝はルーターの単体テストが見る。UG-7、13.1 の Q-1） |
| | 2.0.0 が category を変えたときに 1.x のほかの category が残ること（上の分け方。単体テスト） |
| | 一覧の userInfo（macOS の一覧の型は userInfo を持たない。F-6。iOS の U-8 に当たる単体テストは要らない） |
| | 1.x の category の `customDismissAction`（1.x のサンプルは持たない）。時刻・位置を変える操作（UG-6）。arm64 の外（VM は arm64 だけ） |

## 2. 読んで確かめた事実

| ID | 事実 | 出どころ |
|---|---|---|
| F-1 | タグ `1.14.0` は軽いタグで、コミット `eaa20819`（2026-11-22 のマージ）を指す。その木の `MacLibrary` は `MARKETING_VERSION = 1.3.0`、framework の bundle id `mac.library.MacLibrary.MacLibrary`、Swift 5。今の木は 2.0.0 で、bundle id は 0g の後のもの（`…nativetoolkit.MacLibrary`。全文は 0g の記録の 13 行） | `git show 1.14.0:mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj` |
| F-2 | **サンプルのアプリの bundle id は 1.14.0 と今で同じ**（`test_mac.sh` の `SAMPLE_ID`、ランナーの `SAMPLE_BUNDLE_ID`）。0g が変えたのは framework だけ。サンプルの `MARKETING_VERSION` は両方 `1.0.0`、`CURRENT_PROJECT_VERSION` は両方 `1`（LaunchServices が版で見分けられない）。sandbox の entitlements と `ENABLE_HARDENED_RUNTIME` も同じ | 両方の木の `project.pbxproj` と `MacLibraryExample.entitlements`、0g の記録の 16 行 |
| F-3 | 1.14.0 のサンプルにはアクセシビリティの識別子が無い（0b の前）。ボタンは文字（`RequestPermission`、`ShowTimeInterval(10s)`、`ScheduleCalendar(+1m)` など）で、結果は 1 つの `Text` の `✅ \nResult: <本文>` / `❌ \nResult: <本文>`、番号は無い。メニューは `NavigationLink` のカード（題 `Notification Example`）。1.x の受け手は画面の `onAppear` で設定する | `git show 1.14.0:mac/MacLibraryExample/MacLibraryExample/NotificationSampleView.swift`・`ContentView.swift` |
| F-4 | 1.x と 2.0.0 のサンプルで、通知の id（`mac-sample-notification`、`mac-sample-scheduled`、`mac-sample-notification-<秒>`）、題と本文（`BannerAnchor` の 7 つと同じ）、副題 `MacLibraryExample`、category の id `mac-sample-category` とアクション（`open` は前面、`reply` は入力）が同じ。**違うのは返信の欄の placeholder だけ**（1.x は `Type message`、2.0.0 は `MacLibraryExample reply`）。1.x の userInfo は `source`・`id` で印が無い。`ScheduleCalendar(+1m)` は「今 + 1 分」を分で切る（秒 = 0）ので、秒 s で押すと 60 − s 秒後、つまり**押した分の次の分の 0 秒**に出る | 同上と `Support/NotificationRules.swift` の `BannerAnchor` |
| F-5 | 2.0.0 のサンプルは `App.init` で自分の delegate（`SampleHostNotificationDelegate`）を先に置き、その後 `installDelegate()` を呼ぶ（MM-7）。SW-23 のとおり、**印の無い通知の `willPresent` と `didReceive` はホストの delegate に渡り**、`notification.hostPresented`（`#<n> notificationIds=…`）と `notification.hostEvent`（`#<n> notificationId=… actionId=…`）に出る。ライブラリのイベント（`notification.lastEvent`）は `#0` のまま。**ホストの記録は返信の文字を持たない**。iOS のサンプル（既定でホストの delegate なし。iOS の UB2 は `hostDelegate=off` と `path=hub` を見た）と違う | `MacLibraryExampleApp.swift`、`SampleHostNotificationDelegate.swift`、N25 |
| F-6 | 2.0.0 の `getScheduled`・`getDelivered` は印で絞らず、結果の型（`ScheduledNotification`・`ActiveNotification`）は userInfo を持たない | `NotificationRepositoryImpl.swift` の 184〜213・323〜339 行 |
| F-7 | ルーターの単体テスト（`NotificationDelegateRouterTests`）が、前の delegate の振る舞い × 通知の種類（`legacy` を含む）の表で、印の無いものは前の delegate に、前が無ければライブラリに来ることを見ている。`LibraryNotificationEventSinkTests.aReplyReachesTheTextReceiver` は印の無い返信の文字を受け手に渡す | `MacLibraryTests/Notification/Delegate/` |
| F-8 | VM の道は ad-hoc の署名で組む（`vm_build`）。`vm_prepare` は今の実行のフォルダーの外の登録を外し（`vm_unregister_outside`）、DerivedData のサンプルの印を `expected-copy.txt` に書く。コールドスタートの NC1〜NC3 は、起きたプロセスの `notification.launchCopy`（`Bundle.main.bundlePath` の SHA-256 の先頭 12）をその印と照らす | `test_mac.sh`、`NotificationEventLog.swift` の `SampleLaunchCopy` |
| F-9 | VM で `xcodebuild test-without-building` 1 回の起動の手間は約 12 秒 | 0d の作業の記録の 183 行（見積もり） |
| F-10 | 26 の VM では、返信の N24・NC3 が `macDeferred` で基準から除かれている（`mac26-reply` が `unknown`）。メニューの項目の押下（`Open`）は 26 で確かめ済み（`MAC_VERIFIED_TARGETS`） | DoD の段階 0 の行、`mac_ui_runner.py` |
| F-11 | 通知センターの一覧から起こす NC4 は UI テストの設計書 5.9 の案のままで、`NotificationCenterUI` に一覧を開く口は無い（VM で `Reply` を選ぶと一覧の中で広がる扱いは N24 にある） | `Support/NotificationCenterUI.swift` |
| F-12 | VM の取り違えの確かめは、`kern.bootsessionuuid` の一致と `kern.boottime` の秒の 5 秒の幅（`vm_identity_check`）。VM の時計を動かすと `kern.boottime` が動き、この確かめが止める | `test_mac.sh` |
| F-13 | VM は `unity-native-plugin` と共用で、VM に触れる前から終わりまで `ntk_vm_lock.py` の 1 つの錠（`hold --repo … --run-id … --pid … --answer … --stop …`）を持つ。通知の UI の立て直し（`vm_restart_notification_ui`）は、落ちた通知のテストの後と、組の前に行い、回数を `notificationUIRestarts` に記録する | `test_mac.sh` の `vm_lock_take`・`vm_ui`・`run_vm`、`ntk_vm_lock.py` の頭の説明 |
| F-14 | 1.14.0 のリリースの `dist/1.14.0/mac/` に 1.3.0 の `mac-native-toolkit-1.3.0.xcframework` がある（UQ-1 が通らないときの逃げ道） | `ls dist/1.14.0/mac` |
| F-15 | 今の要約（`summary`）は、VM の絞らない計画では `#fixture` と `#buttonCoverage` の記録を要り、普段の基準を自動で読んで比べ、計画に無い普段のテストも除外の理由が無ければ範囲に数える（`in_run_scope`）。`preflight` はサンプルの型では `--unit-enumeration` を要る | `mac_ui_runner.py` の 2883・2949・3319・4251 行あたり |
| F-16 | 公開する記録の `test` は `_PUBLIC_TEST` の形（スクリプトの記録は `MacLibraryExampleUITests(/[A-Za-z0-9_/]+)?#[A-Za-z]+`。`-` も数字も `#` の後に置けない）で、`public_record` の鍵は `test`・`result`・`kind`・`codes`・`seconds`・`reason`・`invocation`・`runs` に閉じている。`NTK-RUNNER:` の名前は `RUNNER_PROBLEMS` に閉じ、`NTK-PRECONDITION:` の名前は `PRECONDITION_NAMES`（`coldStartTiming` など）に閉じている。`lsregister_copies` は実行のフォルダーの中のコピーを数えない | `mac_ui_runner.py` の 1813〜1880・2292 行あたり |
| F-17 | **ポインターの下のバナーは自分で消えない**（0c の 2.3）。N20 は根が消えるのを待つ前に、サンプルを前に出し、ポインターを結果の行に移す（`activate`、`hoverOnResult`） | `Support/SampleApp.swift` の 486 行あたり、`NotificationEventUITests.swift` の 74 行あたり |
| F-18 | `NotificationCenterUI` の根の `appearedAt` は**テストが根を見つけた時刻**（`Date()`）で、配られた時刻ではない。NC1 は、押した時刻 T0（`sample.lastClickAt`）から決まった期限（`notRunningBudget` 6 秒）の内にサンプルが止まったことを毎回確かめ、間に合わなければ `NTK-PRECONDITION:coldStartTiming` で止める | `Support/NotificationCenterUI.swift` の 228 行あたり、`NotificationColdStartUITests.swift` の 95〜110 行あたり |
| F-19 | `NotificationCategoryQueue` の書き込みは、OS の今の category を読み直し、同じ id を除いて足す。偽の中心（`FakeNotificationCategoryCenter`）の単体テストがほかの category が残ることを見る | `NotificationCategoryQueue.swift` の 140 行あたり、`NotificationOperationTests.swift` の 566 行あたり |
| F-20 | 本物の `NotificationRepositoryImpl` は具体の `UNUserNotificationCenter` を返す provider を使い（193 行あたり）、一覧の単体テストは写した値を差し込む。本物が OS の 1.x の要求を含めることを見る単体テストは無い | `NotificationRepositoryImpl.swift`、`MacLibraryTests/Notification/` |
| F-21 | `NotificationCenterUI` は `init(_ sample: SampleApp, _ token: NotificationToken)` で、`sample.state`・`sample.hasKeyboardFocus` を使う。返信の欄の placeholder は定数 `MacLibraryExample reply` | `Support/NotificationCenterUI.swift` |
| F-22 | `vm_push` が VM のランナーのフォルダーに渡すのは `mac_ui_runner.py` と `test_mac.sh` の 2 つ。`xctestrun_of` と `vm_build` は組み立ての置き場の `Build/Products/*.xctestrun` が**ちょうど 1 つ**であることに頼る。結果のフォルダーは `${RUN_ID}-${WHERE}`。実行が作って登録するコピーは `RUN_APPS` の表で、古い実行の片付けがそれを外す。`~/ntk/state` には、片付けが戻すための印（`privacy-original` など）を置く前例がある | `test_mac.sh` の 342・350 行・`vm_push`・`vm_clean`、`mac_ui_runner.py` の 2412 行 |

## 3. この文書での「更新」

- **同じアプリ**: アプリの bundle id が同じなので、OS（`usernoted`、LaunchServices、sandbox のコンテナー）から見て 1.x と 2.0.0 は同じアプリである（F-2）。予約・表示中の通知・category・通知の権限は framework でなく、アプリ（main bundle）の bundle id に結びつく。だから 0g の framework の bundle id の変更は、OS に残ったものの持ち主を変えない。アプリの bundle id が変われば OS には別のアプリで、何も引き継がれない（移行ガイドに書く。11 章）
- **置き換え**: macOS には「入れる」操作が無く、アプリは置き場所にある束である。利用者の更新は「古い `.app` を消し、新しいものを同じ場所に置く」（Finder の置き換え）なので、テストもそれを写す: 実行のフォルダーの中の決まった場所（`<実行のフォルダー>/install/MacLibraryExample.app`。以下「置いた場所」）に 1.x を置き、前半の後に消して 2.0.0 を同じ場所に置く（UG-3）
- **起動したコピー**: 通知から起こすアプリは LaunchServices が bundle id から選ぶ。同じ bundle id のコピーが 2 つ以上登録されていると、どれが起きるか決まらない（版も同じ。F-2）。そこで、各半分の前に「サンプルの bundle id で登録されたコピーが、置いた場所のちょうど 1 つ」であることを確かめ（UX-5）、各半分で動いているサンプルのコピーの印が置いた場所の印と同じことを確かめる（前半は 1.x のプロセスの束の道、後半は `notification.launchCopy`。組 B では通知で起きたプロセス）。この 3 つと、置いた場所の実行のフォルダーからの相対の道と印を `upgrade.json` に記録する（UG-20）。これを DoD の「起動したコピーの道を記録している」に当てる（道は相対の道と印で、絶対の道は公開しない）

## 4. 決めること

範囲に当たる UG-7・UG-8・UG-14・UG-16 は、2026-12-05 の利用者の決め（13.1）で**決めた**。ほかは推奨の案で、v2 のレビューで異論の無かったもの・レビューに合わせて直したもの。

| ID | 決めること | 案 | 推奨・決め | 理由 |
|---|---|---|---|---|
| UG-1 | 流す環境 | A: 15 と 26 の両方の VM。B: 15 の VM だけ | **A**（推奨） | 通知センターの木と返信の扱いが 15 と 26 で違う（F-10、`OS_ONLY_TESTS`）。1 回は約 24 分（12 章）。この Mac では流さない（ランナーが `--where mac` を拒む） |
| UG-2 | 1.x のサンプルの組み方 | A: この Mac で `git archive <固定のコミット> mac` を作り、`ssh` で VM の `<実行のフォルダー>/legacy/` に流し、VM の Xcode で組む（`xcodebuild build`、ad-hoc、Debug）。B: この Mac に `git worktree` を作り、この Mac で build だけして束を渡す。C: この Mac の `git worktree` のソースを渡す | **A**（推奨） | 2.0.0 と同じ Xcode・同じ署名の形で組める。ワークツリーを作らないので片付けが要らない。この Mac では何も起動しない。タグが動いていないことは UX-1 で、渡した木が固定のコミットと同じことは UX-2 で照らす。木のハッシュの決め方: この Mac ではランナーの `legacy-tree-hash --commit <c>` が `git archive` の流れの各ファイル（相対の道、実行の印、中身の SHA-256）を道の順に並べてハッシュし、VM ではランナーの `upgrade-tree-hash` が展開したフォルダーで同じ並べ方をする（どちらもランナーの純粋な関数。シンボリックリンクは道と指す先で数える）。組めなければ F-14 の dist の 1.3.0 で 1.x のサンプルを組む（UQ-1）。**v4: 組んだ 1.x のアプリ（外側の束だけ。`--deep` なし、framework は ad-hoc のまま）を `codesign --force --sign - --preserve-metadata=entitlements,identifier,flags -r='designated => identifier "com.jonghyunkim.mac.nativetoolkit.example"'` で当て直す**（15 章。15 の `usernoted` は予約と表示中を、1.x が登録したときに保存した要件で照らし、ad-hoc の `cdhash` の要件のままでは 2.0.0 から見えない。同じ署名者の本当の更新に当たる形を、信頼の設定なしで作る）。当て直した要件は UX-4 の前に `codesign -d -r-` で照らす |
| UG-3 | 「上から入れる」の形 | A: 置いた場所で置き換える（`rm -rf` → `ditto` → `lsregister -f`）。組み立ての置き場（DerivedData）の 2 つのサンプルの登録は外し、登録がちょうど 1 つであることを各半分の前に確かめる。B: 前半は 1.x の、後半は 2.0.0 の DerivedData の束をそれぞれ起動する。C: `/Applications` に置く | **A**（推奨） | B は場所が違う 2 つのコピーで、LaunchServices には「更新」にならない（3 章）。C は実行のフォルダーの外に残りうる。A は実行のフォルダーの中なので `vm_finish` で消え、置いた場所と `dd-legacy` のアプリは `RUN_APPS` に足して古い実行の片付けが外す（UG-18） |
| UG-4 | 半分ごとの起動の口 | A: 両方の半分で `.xctestrun` の写しを使う。UI テストの target の `UITargetAppPath` と `DependentProductPaths` の中のアプリの道を置いた場所に、`UITargetAppEnvironmentVariables` の framework の探し先（`DYLD_FRAMEWORK_PATH`・`DYLD_LIBRARY_PATH`・`__XPC_DYLD_FRAMEWORK_PATH`・`__XPC_DYLD_LIBRARY_PATH`・`__XCODE_BUILT_PRODUCTS_DIR_PATHS`。名前は UQ-2 で実物から取る）を、その半分の組み立ての置き場に替える。B: 探し先の鍵を消し、束の中の framework だけを読ませる | **A**（推奨） | iOS の C-1（探し先を替えないと、1.x のアプリが今の組み立ての 2.0.0 の framework を読んだ）。A は普段の実行と同じ形の環境を保つ。Hardened Runtime で `DYLD_*` が効くかは UQ-3 で見るが、A ならどちらでも 1.x は 1.x を読む。**写しの置き場**（v3。Claude の C-5）: `Build/Products` の中に置くと `xctestrun_of`・`vm_build` の「ちょうど 1 つ」が崩れる（F-22）ので、写しは `<実行のフォルダー>/upgrade/legacy.xctestrun`・`upgraded.xctestrun` に置き、`__TESTROOT__` は**両方の写しで今の組み立て（`build-for-testing`）の `Build/Products` の絶対の道**に展開して書く（v3.1。Codex の v3 A1: 1.x の半分は `build` だけでアプリしか組まないので、`dd-legacy` に展開すると UI テストの実行役と xctest の束が無くなる。iOS の前例 `ios_ui_runner.py` も実行役の道は今の組み立てのまま）。半分ごとに替えるのは、対象のアプリの道（`UITargetAppPath` と `DependentProductPaths` の中のアプリ）と、アプリの framework の探し先だけ。`xcodebuild` が展開した写しを受けないと UQ-2 で分かったら、写しを `Build/Products` に置き、更新の型では写しを作った後に `xctestrun_of` を呼ばない形に替える（どちらにするかは UQ-2 の後に決め、この文書の結果の章に書く） |
| UG-5 | 入った版の確かめ | 次の 5 つをすべて行う: (1) スクリプトが 2 つの写しを読み、替えた鍵が置いた場所とその半分の置き場だけを指し、ほかの鍵が元と同じであること（UX-3）。比べるのは `__TESTROOT__` を今の組み立ての `Build/Products` に展開して正規化した元の値で、実行役と xctest の束の道は両方の写しで今の組み立てを指すこと（v3.1）。(2) 各半分の直前に、置いた束の中の `MacLibrary.framework` の `CFBundleIdentifier` と `CFBundleShortVersionString`（前半は `mac.library.MacLibrary.MacLibrary` と `1.3.0`、後半は 0g の後の id と `2.0.0`）（UX-4）。(3) 前半のテストが、1.x の画面で `notification.`・`menu.` で始まる識別子が 0 個であること（iOS の K-1）。(4) 振る舞い: 1.x が出した通知が 2.0.0 で印の無いもの（ホストの delegate に渡る）として扱われること自体が、1.x の framework が出したことを示す。(5)（v3。Claude の C-7）前半のテストが、動いている 1.x のプロセスの束の道（`NSRunningApplication` の `bundleURL` の実の道）の印が `NTK_EXPECTED_COPY`（置いた場所の印）と同じこと。後半は UA2・UB2・UC2・UC2b のすべてで `notification.launchCopy` が同じ印であること | **5 つとも**（推奨） | 差し替えが効かずに 2.0.0 → 2.0.0 になると全部が通ってしまう（iOS U-4）。(2) は束の中を見るだけで、実際に読んだものは (1) と (4) で守る（2.0.0 の framework を読んでいれば通知に印が付き、`lastEvent` に出て B・C が落ちる）。(5) は「置いた場所のコピーを動かした」ことを、組 B だけでなく各半分で示す |
| UG-6 | 発火のさせ方と時刻の守り | A: 1.x の `ScheduleCalendar(+1m)` を、時計の秒が 1〜4 の間に押す。**前半のテストが押した時刻から発火の時刻 `fireAt` = 押した分の次の分の 0 秒（エポック秒）を計算し、ログに `NTK-UPGRADE-FIRE-AT <エポック秒>` の 1 行を出す**。VM の段がその半分のログからちょうど 1 行を取り出し（押した時刻から 60 秒の内の 10 桁の整数でなければ、後半を流さず `NTK-RUNNER:upgradeFireAt`）、後半に `TEST_RUNNER_NTK_UPGRADE_FIRE_AT` で渡す。後半は、発火の前に終えるべき段（UA2 は取り消し、UB2 はサンプルの停止の確認、UC2・UC2b は予約の読み）が `fireAt − 5 秒` より前に終わったことを毎回確かめ、遅れたら `NTK-PRECONDITION:upgradeTiming` で止める（NC1 の `coldStartTiming` と同じ形）。変数が無い・読めないときは失敗（skip ではない）。B: VM の時計を進める。C: 1.x の 10 秒の予約 | **A**（推奨。v3 で時刻の守りを足した。Codex の A2） | B は F-12 の同一性の確かめが止め、署名・TLS の時刻にも効く。C は置き換えの前に発火する。iOS は位置の条件で発火の時刻をスクリプトが決めたが、macOS の VM には位置を動かす口が無い。根を見つけた時刻（F-18）では配られた時刻を示せず、組 B で「止まった後に配られた」と言えないので、OS が発火させる時刻をテストが決めて渡し、その前に止めたことを毎回確かめる。余裕の見込みは押してから 25〜40 秒（F-9 と 8 章）で、UQ-7 で最初に測る。`upgradeTiming` は製品の失敗と分けて数えるが PASS ではない |
| UG-7 | 印の無い通知の行き先（どの枝を UI で見るか） | A: サンプルを変えない。1.x の通知はホストの delegate に渡る枝（F-5）を見る。ホストが無い枝（ライブラリのイベント）は F-7 の単体テストに任せる。B: サンプルに「ホストの delegate を置かない」切り替えを足し、組 B をホストなしで流す | **A（決めた。2026-12-05、Q-1）** | サンプルとライブラリを変えずに済む。A でも、印の無い通知を見分けて前の delegate に渡すのはライブラリ（ルーター）の仕事で、それが更新を越えて働くことを UI で見る。Unity の形（ホストの delegate なし）の枝はルーターの単体テストに残す |
| UG-8 | 更新の前に表示された通知を押すか | A: VM で通知センターの一覧を開き、サンプルの項目を押す（v1 の組 D）。B: 通知の形を「通知パネル」にして画面に残す。C: iOS と同じく対象外にする | **C（決めた。2026-12-05、Q-2）** | 1.15.0 では、一覧を押す口を作る時間を取らず、押せるかも測っていない。理由は 1 章の表 |
| UG-9 | 26 の組 C の操作 | 15 は `Reply` で返信（UC2）、26 は `Open`（UC2b） | **そのとおり**（推奨） | 26 の返信は N24・NC3 と同じく保留のまま（F-10）。`mac26-reply` が解けたら 26 にも UC2 を足す。category が 1.x のものであることは、どちらでも `Options` のメニューの項目で見る。**26 では返信の欄を開かないので、1.x と 2.0.0 の category を文字で見分けられない**（違いは placeholder だけ。F-4）。26 では、組の始めに category を消したこと（UX-6）と、2.0.0 のサンプルがこの流れで category を登録しないことに頼る（DoD の記録に書く。12.1） |
| UG-10 | 組の分け方と始めの状態 | 3 つの組（A〜C）。組ごとに VM の中で始めの状態に戻す（サンプルを止め、置いた束を消し、サンプルの通知の記録・予約・category と通知の設定の項目を消し、`NotificationCenter` と `usernoted` を立て直す。消し方は UQ-6 で決める）。始めの状態は、前半の最初の読み（`notDetermined`、予約 0、表示 0）と、組 C の対照（category の無い通知に `Options` が無い）で確かめる | **そのとおり**（推奨） | 1.x のサンプルは予約の id が 1 つで、ボタンは互いに置き換える（iOS の U-6）。普段の実行で 2.0.0 のサンプルが同じ id の category（placeholder が違う）を登録しているので、消さないと組 C が 1.x の category を見たと言えない。**前半と後半の間には立て直しも片付けもしない**（「更新を越えて残る」と「`usernoted` の立て直しを越えて残る」を混ぜない） |
| UG-11 | スクリプトの形 | A: `scripts/mac/test_mac.sh` に `--upgrade` の型を足す（`--capi`・`--capi-ui` と同じ並び）。B: 別の `scripts/test_mac_upgrade.sh`（UI テストの設計書 1 章の名前）。C: A に薄い入口 `test_mac_upgrade.sh` を足す | **A**（推奨） | 資格・錠・受け渡し・同一性・`capped_group`・記録・要約をそのまま使える。VM に渡して照らすランナーのファイルは `mac_ui_runner.py` と `test_mac.sh` の 2 つ（F-22）で、別のスクリプトを足すと受け渡しとハッシュの照合も増える。C は名前が 2 つになるだけ。A にしたら UI テストの設計書 1 章の名前を `test_mac.sh --upgrade` に直す |
| UG-12 | ランナーへの組み込み | 新しいクラス `UpgradeUITests` を今の UI テストの target に足す。表 `SCRIPT_ONLY_CLASSES = (("UpgradeUITests", "Notification"),)` を設け、`check_enumeration` の既知のクラスに含め、普段の計画の `select_tests` は除外の理由 `scriptOnly`（`EXCLUSION_REASONS` に足す）で除く（VM でも。`exclusion_reason` では資格の次、`osOnly` より前に見るので、普段の計画では 7 件とも `scriptOnly`）。UC2 は `OS_ONLY_TESTS` で 15、UC2b は 26。宣言はすべて `notification`・`ncsettings`、UB2 は `coldstart` も。`CLASS_MINIMUMS` に `{"notification", "ncsettings"}`。区分（3.3 の 10 個）は足さない。テストは環境変数 `NTK_UPGRADE_STEP` が自分の段の名前のときだけ動き、それ以外は `XCTSkip`（iOS の U-10）。`test_mac.sh` の先頭で消す変数の表に `NTK_UPGRADE_STEP`・`NTK_UPGRADE_INSTALLED_AT`・`NTK_UPGRADE_FIRE_AT` を足す（`TEST_RUNNER_*` は今も消している）。普段の `vm_ui` はこの 3 つを渡さない | **そのとおり**（推奨） | iOS の U-7・U-10 と同じ重ね方。区分を足すと、10 個の印の型・`TEST_RUNNER_NTK_ALLOW`・基準の `allowed` がすべて変わる。普段の計画では除外の理由が一覧と要約に出る |
| UG-13 | 計画と判定（更新の型） | **v3 で書き直した（Codex の A3、Claude の B-1・B-2）**。(1) 入口: ランナーの新しい `upgrade-plan --where <vm\|vm26> --enumeration <列挙> --declarations <宣言> [--group A\|B\|C]`。単体テストの列挙は取らない（`preflight` の `--unit-enumeration` の要求は普段の型のまま）。(2) 計画は `"mode": "upgrade"` を持ち、`invocations` は組ごとの前半・後半（段 `upgrade`）、`unitInvocations` は空。もう一方の OS の 1 件（15 の UC2b、26 の UC2）は `osOnly` で除外に出す。(3) `record`・`accept` は今のまま使う（`record_invocation` の確かめ: ちょうど 1 件・名前の一致・`Passed`・終了コード 0・時間切れなし・宛先）。(4) `summary` は `mode` が `upgrade` のとき、`#buttonCoverage` を要らず、普段の基準を読まず比べず（`--baseline` と一緒なら止まる）、範囲は計画の `invocations` の 6 件だけ（`in_run_scope` で普段のテストを数えない）。要る記録は `#fixture` と、選んだ組の 5.5 の UX の記録の**それぞれちょうど 1 つ**で、欠け・重なり・計画の外の名前はどれも問題。(5) 流さなかった半分（前の段が落ちた）は `not-run --kind runStopped` の記録を置き、それがあれば実行は FAIL。(6) スクリプトの記録の名前は 5.5 の表（`_PUBLIC_TEST` に合う形。F-16）。`NTK-RUNNER:` の新しい名前（`upgradeFireAt`・`upgradeInstall`・`upgradeTables`）を `RUNNER_PROBLEMS` に、`upgradeTiming` を `PRECONDITION_NAMES` に足す | **そのとおり**（推奨） | 判定を新しく作らず、記録の確かめはそのまま当てる（iOS の `upgrade-judge` に当たる）。普段の要約のままでは、`#buttonCoverage` が無いことと、普段の基準の比べ（範囲の外の普段のテストが「消えた」と出る）で必ず落ちる（F-15）。全部の記録が `passed` で初めて PASS |
| UG-14 | 普段の基準への影響 | A: 次に要る全件の回まで待つ。B: 更新のテストのクラスを入れた後の最後の全件の回で、両 VM の普段の基準を取り直す | **B（決めた。2026-12-05、Q-3）** | 普段の計画で `UpgradeUITests` の 7 件が `scriptOnly` で除かれ、前の基準との比べで「除外の追加」の差になる（6.3: 失敗には数えない）。最後の全件の回（12 章の段 9）でこの差を認め、両 VM の基準を取り直す |
| UG-15 | 信頼する部分 | 新しい `Support/LegacySampleApp.swift`: **今の `SampleApp` を包む**（v3。Claude の B-4）。1.x の半分も `launchSample()`（`SampleApp.launch()` は識別子に頼らない。起動、前面、窓が 1 つで画面の内）で起動し、その上に 1.x の画面を文字で押す口、結果の `Text` を読む口、2.0.0 の識別子を数える口、ポインターを 1.x の結果の `Text` に移す口（`hoverOnLegacyResult`。F-17）、動いている 1.x の束の印を読む口（UG-5 の (5)）、段の門 `UpgradeStep`、秒の窓 1〜4 と `fireAt` の計算と出力を持つ。`NotificationCenterUI` は包んだ `SampleApp` をそのまま受けるので init は変えない（`sample.state` は 1.x では使わない。`hasKeyboardFocus` は束の id で見るので 1.x でも使える。UQ-8 で確かめる）。`Support/NotificationCenterUI.swift`（返信の欄の placeholder を引数にする。既定は今の `MacLibraryExample reply`）。`Support/SystemLabels.swift`（1.x の placeholder `Type message`）。`Support/StepCode.swift`（`legacyApp`・`legacyResult`・`upgradeStep`。**`upgradeTiming` は段の符号でなく前提の名前**。Claude の C-1）。`TRUSTED_FILES` に足し、ハッシュの扱いは UG-21 | **そのとおり**（推奨） | `XCUIApplication` と `typeKey` などの危ない名前は信頼する部分の中だけ（6.1）。包む形なら `NotificationCenterUI` の init を変えずに 1.x の半分でも使え、起動の確かめ（前面・窓）も普段と同じになる。返信の欄の placeholder は、見える版では 1.x の category の印になる（15.8.3 の木では空。F-4、`replyField`）。組 D を外したので、一覧を開く口は作らない |
| UG-16 | コールドスタートの形（組 B） | A: NC1 の形（後半はまず 2.0.0 を起動して確かめ、`terminateForColdStart` で止めてから押し、`adoptWokenProcess` で受ける）。B: 後半は起動せずに待ち、通知で 2.0.0 が初めて起きる | **A（決めた。2026-12-05、Q-5。B は足さない）** | 今の口と同じ形で、起動していないアプリを XCUITest が追えるかという新しい前提を持ち込まない |
| UG-17 | やり直し | 自動のやり直しはしない。落ちた半分の後は、次の組の前に通知の UI を立て直し（回数を記録）、残りの組は流す。`--group <A\|B\|C>` で 1 つの組だけ流せる（調べるためと変異のため） | **そのとおり**（推奨） | バナーが出ない揺れ（0d の 6b）を隠さない。**DoD の記録は、各 VM で 3 つの組を 1 回の実行で通したもの**にする（`--group` の回をつないだものは使わない） |
| UG-18 | 終わりの片付けと、落ちた実行の戻し | 組の始めと同じ戻し（UG-10）を行い、置いた束の登録を外して消し、`vm_finish` を呼ぶ。サンプルの通知の許可は `notDetermined` で残る（次の普段の実行は権限の段で許可する）。戻せなかったら `#upgradeRestore` を失敗にする。**v3 で足した（Claude の C-4）**: (1) `on_exit` は更新の型で `upgrade-restore` を `finish` の前に呼ぶ。(2) `vm_finish` は置いた場所の束の登録を外してから実行のフォルダーを消す。(3) `in_vm_main` に `upgrade-legacy-build`・`upgrade-tree-hash`・`upgrade-check`・`upgrade-xctestrun`・`upgrade-group`・`upgrade-restore` を足す。(4) `RUN_APPS` に `install/MacLibraryExample.app` と `dd-legacy/Build/Products/Debug/MacLibraryExample.app`（と `dd-legacy` の Runner）を足す。(5) `upgrade-group` は最初の戻しの前に `~/ntk/state/upgrade-active`（中身は実行の ID だけ）を書き、`upgrade-restore` が通ったら消す。`vm_clean` はこの印があれば、ほかの片付けの前に同じ戻しを行ってから印を消す（`privacy-original` と同じ形） | **そのとおり**（推奨） | 1.x の category（同じ id）や許可を残すと、次の普段の実行の前提が変わる。落ちた・止められた実行でも、次の実行（こちらでも `unity-native-plugin` でも）の前に戻るようにする |
| UG-19 | UX が落ちたときの扱い（v3。Claude の B-5） | 6.1 の表のとおり。要点: その後の段の前提を崩すもの（UX-1〜UX-3、表の照合、UX-6、置けなかった、前半の失敗、`fireAt` の行の誤り）は後の半分を流さず `runStopped`。前提を崩さず、取り違えを示すもの（UX-4・UX-5 の照合の不一致）は記録して組を FAIL にし、半分は流す | **そのとおり**（推奨） | UX-4・UX-5 の後でも、半分の中の守り（UG-5 の (3)〜(5)）が 2 本目として働くことを変異で見る（UM-1〜UM-3）。VM の中だけなので、取り違えたコピーを動かしても害が無い |
| UG-20 | 起動したコピーの記録の置き場（v3。Claude の B-3） | A: 公開してよい別のファイル `upgrade.json` を結果のフォルダーに置く。B: `public_record` の鍵を増やす | **A**（推奨） | `public_record` の鍵は閉じていて（F-16）、普段の記録の形を変えたくない。`upgrade.json` も閉じた語彙で書く: 鍵は `vm`（`vm`/`vm26`）・`groups`（組ごとに `group`、`halves`）・半分ごとの `half`（`legacy`/`upgraded`）・`place`（いつも `install`）・`relativePath`（いつも `install/MacLibraryExample.app`）・`installedMark`（`copy=` と 12 桁の 16 進）・`registeredCopies`（整数）・`registeredOnlyAtPlace`（真偽）・`runningMark`（テストが出す `NTK-UPGRADE-COPY copy=<12 桁>` の行から。組 B の後半は起きたプロセスのもの）・`frameworkId`（2 つの id のどちらか）・`frameworkVersion`（`1.3.0`/`2.0.0`）。ランナーが値の形を照らし、外れたら書かずに `NTK-RUNNER:upgradeInstall` にする。登録の数え方は、実行のフォルダーの中も数える新しい関数 `upgrade_copies`（`lsregister_copies` は中を数えない）。UI テストの設計書 3.4 の公開の一覧に足す。これが DoD の括弧の証拠 |
| UG-21 | 信頼する部分のハッシュ（v3。Claude の C-9） | 段 7・8（12 章）の間は、作業の写しで信頼する部分のハッシュを仮に取り直して流す（コミットしない）。実装のレビューの後（段 9）に取り直してコミットし、DoD の記録の回はそのハッシュで流す | **そのとおり**（推奨） | 今の実行は信頼する部分のハッシュが合わなければ止まる。段 7・8 で直しが続く間はそれを避け、DoD の回では元の守りを効かせる |

## 5. 組と手順

### 5.1 共通

- 各組は前半（1.x。`LegacySampleApp`）と後半（2.0.0。今の `SampleApp`・`NotificationScreen`・`NotificationCenterUI`）の 2 つのテスト。前半の後に、スクリプトが置いた場所の束を 2.0.0 に置き換える（UG-3）
- 前半も後半も `launchSample()` で起動する（UG-15）。前半は起動の後、動いている 1.x の束の印が `NTK_EXPECTED_COPY` と同じことを確かめ、`NTK-UPGRADE-COPY` の行を出す。後半は `menu.notification` の後に `notification.launchCopy` を読み、同じことを確かめて行を出す（UG-5 の (5)）
- **どちらの半分でも `NotificationCleanup` を呼ばない**（1.x の残りを消すので）。後半は権限を直さず、`AuthorizationStatus` が `authorized` であることを要件にする（権限も 1.x が OS に残したものの 1 つ。iOS の K-8）
- 1.x の結果の行は番号が無い（F-3）ので、`LegacySampleApp` は「期待した全文になるまで 0.5 秒ごとに最長 10 秒読む」。**同じ文が続く段は置かない**（`SupportRuleTests` で段の列を照らす。iOS の K-12）。反映を待つ押し直し（前の文から変わるのを待つ）は、文が変わったことで新しい結果と分かる
- 1.x の問い合わせの答えは NP1 と同じ口（`answerPermissionPrompt`、`NCSettingsToken`）
- **1.x のバナーが消えるのを待つ前には、1.x を前に出し、ポインターを 1.x の結果の `Text` に移す**（`hoverOnLegacyResult`。ポインターの下のバナーは消えない。F-17。Codex の A1）
- 予約を押す前半（UA1・UB1・UC1）は、秒の窓（1〜4）で押し、`fireAt` を出す（UG-6）。後半は `NTK_UPGRADE_FIRE_AT` を読み、発火の前に終えるべき段が `fireAt − 5 秒` より前に終わったことを確かめる（遅れたら `upgradeTiming`）。根の待ちは `fireAt + 20 秒` まで、「出ない」の確かめは `fireAt + 5 秒` まで
- 後半は、`NTK_UPGRADE_INSTALLED_AT`（スクリプトが置き換えを終えた時刻。エポック秒）が自分の始まりより前で、`fireAt − 5 秒` より前であることを確かめる（置き換えが発火の前に終わった）
- 後半は、起動して状態の行を読んだ直後（`.lastEvent` を読む前）にも `fireAt − 5 秒` より前であることを確かめる（`requireBeforeFire("the start")`。16 章の Claude C）
- 発火の前の確かめのたびに、余裕（`fireAt −` その段の終わり、秒）を `NTK-TIMING upgradeMargin <label> <秒>` の行で出す（label は `replacement`・`start`・`cancel`・`stop`・`reads`）。VM の段がこの行を拾い、Mac の画面に `NTK-VM upgrade margin <テスト> <label> <秒>` と出す。**公開する記録の語彙には入れない**（`results.jsonl` にも `upgrade.json` にも出ない。16 章）
- 1.x の各前半が押すボタンと期待する文は、信頼する部分の静的な表（`LegacySteps.ua1`・`ub1`・`uc1`）にだけ書く。テストは表の次の段を押し（`legacy.run(.x)`）、終わりに表を使い切ったことを確かめる（`expectAllStepsDone()`）。`SupportRuleTests` は同じ表で「同じ文が続かない」（`repeatedSteps(table) == []`）を確かめる（16 章の Claude B）
- 2.0.0 の画面では、ホストの記録（`notification.hostEvent`・`notification.hostPresented`）とライブラリのイベント（`notification.lastEvent`・`notification.lastEventLaunch`）を、N25 の口（`expectDelivered(librarySequence:hostEvent:hostPresented:at:)`・`expectNoFurtherDelivery`）で読む
- 1.x の通知のバナーの label は 2.0.0 と同じ形（`MacLibraryExample, <題>, MacLibraryExample, <本文>`。F-4）なので、根の錨は今の `BannerAnchor` をそのまま使う

### 5.2 組 A: 予約と表示中の通知の一覧・取り消し・削除と権限（本物のリポジトリの結合の確かめ）

| 段 | テスト | 手順 | 確かめること |
|---|---|---|---|
| 前半 | `testUA1_legacySchedulesAndShows` | 1.x を起動（コピーの印）→ カード `Notification Example` → AuthorizationStatus → GetScheduled → GetDelivered → RequestPermission → 問い合わせで `Allow` → ShowTimeInterval(10s) → 根（`10s Notification`）が出るのを最長 25 秒待つ（**押さない**。Claude の C-3）→ 1.x を前に出し、ポインターを結果の `Text` に → 根が消えるのを待つ → GetDelivered → 秒の窓（1〜4）→ ScheduleCalendar(+1m)（`fireAt` を出す）→ GetScheduled | 2.0.0 の識別子が 0 個。コピーの印。始めの状態 `[authorizationStatus] notDetermined`、`[getScheduled] count=0, ids=[]`、`[getDelivered] count=0, ids=[]`。`[requestPermission] granted`。`[getDelivered] count=1, ids=[mac-sample-notification]`。`[scheduleCalendar] success`。`[getScheduled] count=1, ids=[mac-sample-scheduled]` |
| 後半 | `testUA2_upgradedListsCancelsAndRemoves` | 2.0.0 を起動 → `menu.notification` → 状態の行・`launchCopy` → AuthorizationStatus → GetScheduled → GetDelivered → CancelScheduledById → GetScheduled（反映を待つ。U-6）→ ここまでが `fireAt − 5 秒` より前 → RemoveDeliveredById → GetDelivered（反映を待つ）→ `fireAt + 5 秒` まで `Scheduled Calendar` の根が出ない | `notification.setup` が `installDelegate=installed events=added`。`launchCopy` が `NTK_EXPECTED_COPY`。`authorized`。予約が `count=1, ids=[mac-sample-scheduled]`（無く、表示中にあれば `NTK-PRECONDITION:upgradeTiming`。どちらにも無ければ失敗）。表示中が `count=1, ids=[mac-sample-notification]`。取り消しと削除の後 `count=0, ids=[]`（SW-23）。取り消した 1.x の予約が発火しない。`hostEvent`・`hostPresented` が `-`、`lastEvent` が `#0 kind=none …` |

### 5.3 組 B: 止まった 2.0.0 に向けての発火とバナーのクリック

| 段 | テスト | 手順 | 確かめること |
|---|---|---|---|
| 前半 | `testUB1_legacySchedulesForTheUpgrade` | 1.x を起動（コピーの印）→ 始めの状態の 3 つの読み → RequestPermission → `Allow` → 秒の窓（1〜4）→ ScheduleCalendar(+1m)（`fireAt` を出す）→ GetScheduled | 2.0.0 の識別子が 0 個。コピーの印。始めの状態。予約が `count=1, ids=[mac-sample-scheduled]` |
| 後半 | `testUB2_upgradedLaunchesFromTheLegacyBanner` | 2.0.0 を起動 → `menu.notification` → `notification.launchCopy` を読んで V1 とする → GetScheduled → `terminateForColdStart` → サンプルのプロセスが無いことを確かめ、ここまでが `fireAt − 5 秒` より前 → 根（`Scheduled Calendar`）を `fireAt + 20 秒` まで待つ → 押す直前にサンプルのプロセスが無いことをもう一度確かめる → 1 秒 → 本文をクリック → `adoptWokenProcess` → `menu.notification` → 読む | V1 が `NTK_EXPECTED_COPY`（置いた場所の印）と同じ。予約に 1.x のもの（無ければ `upgradeTiming`）。**止まったのが発火の時刻より前**（OS は `fireAt` に配るので、配られたときアプリは止まっている。Codex の A2）。起きたプロセスの `launchCopy` が V1（**置いた場所のコピーが起きた**）。`hostEvent` が `#1 notificationId=mac-sample-scheduled actionId=com.apple.UNNotificationDefaultActionIdentifier`。`lastEvent` が `#0`、`lastEventLaunch` が `-`、`hostPresented` が `-`（止まっている間に出たので `willPresent` は来ない）。`setup` の行。2 秒待っても増えない |

### 5.4 組 C: 前面での発火と 1.x の category

| 段 | テスト | 手順 | 確かめること |
|---|---|---|---|
| 前半 | `testUC1_legacyRegistersTheCategoryAndSchedules` | 1.x を起動（コピーの印）→ 始めの状態の 3 つの読み → RequestPermission → `Allow`（Claude の C-2）→ **対照**: ShowImmediate → 根（`Immediate Notification`）→ hover → `Options` が 2 秒出ない → 1.x を前に出し、ポインターを結果の `Text` に → 根が消えるのを待つ → RemoveAllDelivered → RegisterCategory → ShowTimeInterval(10s) → 根 → hover → `Options` → 開いたメニューに `Open` と `Reply` がちょうど 1 つずつ（押さない。`checkMenuItemWithoutPressing`）→ Escape → 1.x を前に出し、ポインターを結果の `Text` に → 根が消えるのを待つ → RemoveAllDelivered → 秒の窓（1〜4）→ ScheduleCalendar(+1m)（`fireAt` を出す）→ GetScheduled | 2.0.0 の識別子が 0 個。コピーの印。`[requestPermission] granted`。**始めに category が無い**（普段の実行で 2.0.0 が登録した同じ id の category が消えている。UG-10）。1.x の時点で category が効く。`[registerCategory] Registered. …`。予約が 1 つ |
| 後半（15） | `testUC2_upgradedRepliesThroughTheLegacyCategory` | 2.0.0 を起動（前面のまま）→ 状態の行・`launchCopy` → AuthorizationStatus → GetScheduled（ここまでが `fireAt − 5 秒` より前）→ 根（`Scheduled Calendar`）を `fireAt + 20 秒` まで待つ → `hostPresented` を読む → `Options` → `Open`・`Reply` がちょうど 1 つずつ → `Reply` → 根の中の `TextView`（placeholder が見えるなら `Type message`）に `upgraded` → Return → サンプルを `activate` → 読む | `launchCopy` が `NTK_EXPECTED_COPY`。前面でバナーが出る（ホストの delegate が `[.banner, .list]` を返す）。`hostPresented` が `#1 notificationIds=mac-sample-scheduled`。メニューは 1.x の category（2.0.0 のサンプルはこの流れで category を登録しない。placeholder が見える版では 1.x の文でも区別する）。`hostEvent` が `#1 notificationId=mac-sample-scheduled actionId=reply`。`lastEvent` が `#0`。2 秒待っても増えない。**返信の文字はホストの記録に出ないので見ない**（F-5。UG-7） |
| 後半（26） | `testUC2b_upgradedOpensThroughTheLegacyCategory` | UC2 と同じで、`Reply` の代わりに `Open`。**`hostPresented` を待った後、`Options` の前に Finder を前に出し、サンプルが背面にあることを確かめる**（`FinderFront.bringToFront(behind:)`。N23 と同じ形。16 章の Claude B） | `hostEvent` が `#1 notificationId=mac-sample-scheduled actionId=open`。背面にあったサンプルが前面に来る（`open` は前面のアクション）。ほかは UC2 と同じ。**category を文字で 1.x のものと見分けない**（UG-9） |

### 5.5 テストとスクリプトの確かめの一覧

| ID | メソッド / 確かめ | 記録の名前（`test`） | 組 | 半分 | 宣言 | 流す VM |
|---|---|---|---|---|---|---|
| UA1 | `testUA1_legacySchedulesAndShows` | `MacLibraryExampleUITests/UpgradeUITests/testUA1_legacySchedulesAndShows` | A | 1.x | `notification`、`ncsettings` | 15・26 |
| UA2 | `testUA2_upgradedListsCancelsAndRemoves` | 同じ形 | A | 2.0.0 | `notification`、`ncsettings` | 15・26 |
| UB1 | `testUB1_legacySchedulesForTheUpgrade` | 同じ形 | B | 1.x | `notification`、`ncsettings` | 15・26 |
| UB2 | `testUB2_upgradedLaunchesFromTheLegacyBanner` | 同じ形 | B | 2.0.0 | `notification`、`ncsettings`、`coldstart` | 15・26 |
| UC1 | `testUC1_legacyRegistersTheCategoryAndSchedules` | 同じ形 | C | 1.x | `notification`、`ncsettings` | 15・26 |
| UC2 | `testUC2_upgradedRepliesThroughTheLegacyCategory` | 同じ形 | C | 2.0.0 | `notification`、`ncsettings` | 15（26 では `osOnly`） |
| UC2b | `testUC2b_upgradedOpensThroughTheLegacyCategory` | 同じ形 | C | 2.0.0 | `notification`、`ncsettings` | 26（15 では `osOnly`） |
| UX-1 | タグ `1.14.0` が固定したコミット `eaa20819…` を指す（この Mac、読むだけ） | `MacLibraryExampleUITests#upgradeTag` | 全体 | - | - | - |
| UX-2 | VM に渡した 1.x のソースの木のハッシュが、固定したコミットの `mac/` と同じ（UG-2） | `MacLibraryExampleUITests#upgradeLegacyTree` | 全体 | - | - | 15・26 |
| UX-3 | 2 つの `.xctestrun` の写しの鍵（UG-5 の (1)。`__TESTROOT__` を展開して正規化した元と比べる。実行役の道は両方とも今の組み立て） | `MacLibraryExampleUITests#upgradeXctestrun` | 全体 | - | - | 15・26 |
| - | 段の表・宣言・列挙の照合（`upgrade-check`） | `MacLibraryExampleUITests#upgradeTables` | 全体 | - | - | 15・26 |
| UX-4 | 置いた束の framework の id と版（UG-5 の (2)）。置けなかったときもこの記録を失敗にする | `MacLibraryExampleUITests/<組>/legacy#upgradeFramework`、`…/<組>/upgraded#upgradeFramework` | 各組 | 各半分の前 | - | 15・26 |
| UX-5 | サンプルの bundle id で登録されたコピーが置いた場所のちょうど 1 つ（3 章） | `MacLibraryExampleUITests/<組>/legacy#upgradeCopies`、`…/<組>/upgraded#upgradeCopies` | 各組 | 各半分の前 | - | 15・26 |
| UX-6 | 始めの状態に戻した（通知の設定の項目と記録が無い） | `MacLibraryExampleUITests/<組>#upgradeReset` | 各組 | 前半の前 | - | 15・26 |
| UX-7 | 終わりに戻した（UG-18） | `MacLibraryExampleUITests#upgradeRestore` | 全体 | - | - | 15・26 |

`<組>` は `A`・`B`・`C`。列挙は 7 件で、1 つの VM で流すのは 6 件。段の表（ランナーの `UPGRADE_STEPS`）は VM ごとに持つ: 15 は `UA1 UA2 UB1 UB2 UC1 UC2`、26 は UC2 の代わりに UC2b。列挙の 7 件と宣言の表と段の表の一致を `upgrade-check` で照らす。3 つの組を流す実行で要る記録は、6 件のテストと `#fixture` と上の UX の 4 + 1 + 3 × 5 = 20 個（`--group` では全体の 5 個と、その組の 5 個）で、それぞれちょうど 1 つ（UG-13 の (4)）。

## 6. 判定と失敗の見分け

**判定**: 各半分について、`record_invocation` の確かめ（`xcodebuild` が期限の内に終わり終了コード 0、結果がちょうど 1 件で名指しと完全に一致して `Passed`、宛先が VM、`summary_problems` が空）と、その半分の前の UX（UX-4・UX-5）が通ったときだけ、その組が `passed`。skip、0 件、2 件以上、別の名前はどれも失敗（iOS の 4 章と同じ）。`NTK-PRECONDITION:upgradeTiming` は失敗に数える。実行の全体は、更新の型の要約（UG-13 の (4)）で、5.5 の要る記録がすべてちょうど 1 つずつあり、どれも `passed` のときだけ PASS。

### 6.1 UX と段が落ちたとき（UG-19）

| 落ちたもの | その後 | 記録 |
|---|---|---|
| UX-1（この Mac） | VM に触れずに止まる | FAIL（`#upgradeTag`） |
| UX-2・UX-3・`#upgradeTables`・1.x の組み立て | 組を 1 つも流さない | 6 件を `not-run --kind runStopped`。`upgrade-restore` と `finish` は流す |
| UX-6（始めの状態に戻せない） | その組の 2 つの半分を流さない。次の組へ（通知の UI を立て直す） | 2 件を `runStopped`。組は FAIL |
| 置けなかった（`ditto`・`lsregister` が落ちた） | その半分（前半なら後半も）を流さない | UX-4 の記録を失敗（`NTK-RUNNER:upgradeInstall`）、流さない半分は `runStopped` |
| UX-4・UX-5 の不一致（置けたが、中身や登録が違う） | 記録して半分は流す | UX の記録を失敗。組は FAIL（半分が通っても） |
| 前半の失敗 | その組の後半を流さない。次の組の前に通知の UI を立て直す | 後半を `runStopped` |
| `NTK-UPGRADE-FIRE-AT` の行が無い・2 つ以上・形が違う | その組の後半を流さない | 前半の記録に `NTK-RUNNER:upgradeFireAt` を足して失敗、後半を `runStopped` |
| 後半の失敗 | 次の組の前に通知の UI を立て直す | 失敗 |
| UX-7 | 実行は FAIL。`~/ntk/state/upgrade-active` が残り、次の `vm_clean` が戻す（UG-18） | `#upgradeRestore` を失敗 |

### 6.2 起きたことと結果

| 起きたこと | 結果 |
|---|---|
| 後半だけを流した、または前半と後半の間で通知の状態を消した | 組 A は許可（`authorized` でない）と一覧で、B・C は予約の確かめで失敗（skip にはしない）。`fireAt` が渡らないので、変数の確かめでも失敗 |
| 差し替えが効かず前半にも 2.0.0 が入った | 前半の前の UX-4 で失敗（UM-1）。前半は、半分の framework の探し先（UG-4）が 1.x を指すので、2.0.0 のアプリが dyld で起動できず XCTest の起動で失敗する（符号なし。16 章）。framework も 2.0.0 なら、UA1 などの 2.0.0 の識別子の確かめで落ちる。UX-3 も、写しが同じ置き場を指せば落ちる |
| 置き換えが効かず後半も 1.x のまま | 後半の前の UX-4 で失敗（UM-2）。後半は 1.x のアプリが 2.0.0 の framework で dyld に止められ、XCTest の起動で失敗する（符号なし。16 章）。framework も 1.x なら、`menu.notification` の待ちで落ちる |
| 前半の 1.x のアプリが 2.0.0 の framework を読んだ（探し先の替え忘れ） | UX-3。すり抜けても、通知に印が付き `lastEvent` に出るので B・C が失敗 |
| 環境変数が届かない（綴りの誤りなど） | 半分が skip になり、判定が失敗にする（UM-5） |
| 2.0.0 の一覧が 1.x の予約・表示中の通知を出さない、取り消せない、消せない | 組 A（予約は B・C の最初の確かめでも） |
| 2.0.0 が印の無い通知の応答を捨てる、ホストに渡さない | 組 B・C |
| 2.0.0 が前面で印の無い通知を出さない（`willPresent` を渡さない） | 組 C |
| 1.x の category が消えた | 組 C（1.x の時点で効いたことは前半で確かめてある） |
| 権限が消えた | 組 A の後半 |
| 置いた場所でないコピーが登録されている | 半分の前の UX-5 で組が FAIL（半分は流す）。起きたコピーが違えば、半分の中の `launchCopy` の確かめでも失敗（UM-3） |
| 後半の段が発火に間に合わなかった（VM が遅い） | `NTK-PRECONDITION:upgradeTiming` で失敗（製品の失敗と分けて数えるが、PASS ではない。UM-4） |
| 組 B で、止める前に発火した | 停止が `fireAt − 5 秒` より前でないので `upgradeTiming`（配られたのが動いているプロセスか止まったアプリかを、根を見つけた時刻で決めない。F-18） |
| バナーが出なかった（通知の UI の揺れ） | その半分が `NTK-STEP:notificationRoot` で失敗。次の組の前に通知の UI を立て直し、回数を記録（UG-17） |

## 7. 壊して確かめること（変異）

範囲を絞ったので（2026-12-05）、**壊れた更新を PASS にしてしまう道**を塞ぐ 5 つだけを確かめる。使い捨ての写しで入れ、`--group` で 1 つの組を 15 の VM で流し、落ちることを見る（common.md の「検査の書き方」）。**1 つの変異が 1 回の実行**（資格・組み立てから。約 18 分）で、組み立てを使い回す口は作らない（v3。Claude の C-8）。壊すのは VM の中か写しだけで、終わったら戻し、`git status` が空であることを確かめる。

| ID | 壊し方 | 落ちるはずの所（6.1 の扱いと合わせた） | 選んだ理由 |
|---|---|---|---|
| UM-1 | 前半にも 2.0.0 を置く（差し替えをしない） | 組 A: 前半の前の UX-4 が失敗し（半分は流す）、UA1 も失敗。**両方**が落ちることを見る。UA1 は 2.0.0 の識別子の確かめに届かず、XCTest の起動で落ちる（dyld が 1.x の framework で 2.0.0 の記号を見つけない。2026-12-06 の 15。16 章）ので、判定は「符号は `NTK-RUNNER:upgradeFireAt` だけ」（段・前提・止まりの符号が無い） | 2.0.0 → 2.0.0 になると、ほかの確かめが全部通ってしまう（iOS の UM3 と同じ、いちばん危ない取り違え） |
| UM-2 | 後半の前の置き換えを飛ばす（後半も 1.x のアプリ） | 組 A: 後半の前の UX-4 が失敗し（半分は流す）、UA2 も失敗。UA2 は `menu.notification` の待ちに届かず、XCTest の起動で落ちる（dyld が 2.0.0 の framework で 1.x の記号を見つけない。16 章）ので、判定は「符号なしの `failed`」 | 「後半が 1.x を動かした」まま一覧などが通ると、更新を見ていないのに PASS になる |
| UM-3 | 置いた場所の外に 2.0.0 のコピー（DerivedData）を登録したまま残す | 組 B: 後半の前の UX-5 が失敗し、組が FAIL（UB2 は流す。`launchCopy` で落ちるかは LaunchServices の選び方しだいなので、落ちるかを要件にしない） | 起動したコピーの取り違え（DoD の括弧）。UB2 の `launchCopy` だけでは確実に落ちない（F-2）。UX-5 が止めることを見る |
| UM-4 | 前半と後半の間に 70 秒の待ちを挟む（発火に間に合わない形） | 組 A: UA2 が `NTK-PRECONDITION:upgradeTiming` を出し、実行が FAIL になる | 時間の前提が崩れたのを PASS や skip に数えないこと |
| UM-5 | `NTK_UPGRADE_STEP` を渡さない（段の門で半分が skip する） | 組 A: 判定が skip を失敗にする | 半分が流れていないのに PASS にしないこと。段の門そのものも見る |

加えて、ランナーの自己テスト（VM は使わない）で次を確かめる: 判定が「`Passed` 1 件でも終了コードが 0 以外」「skip 1 件」「0 件」「2 件」「別の名前」「宛先が違う」「時間切れ」「UX の記録が 1 つ失敗・欠け・2 つ」「`upgradeTiming`」「`runStopped`」をそれぞれ失敗にすること。更新の型の要約が `#buttonCoverage` と基準を要らず、普段のテストを範囲に数えないこと。`.xctestrun` の写し（UX-3）が探し先の替え忘れを問題として返すこと。登録のコピーの数え方（`upgrade_copies`）が実行のフォルダーの中と外のコピーを数えること。`NTK-UPGRADE-FIRE-AT` の取り出しが 0 行・2 行・形の違いを拒むこと。`upgrade.json` が閉じた語彙の外の値を書かないこと。2 つの木のハッシュ（`legacy-tree-hash` と `upgrade-tree-hash`）が同じ木で同じ値、1 バイト違いで違う値になること。

**v1 から外した変異**（理由）: 2.0.0 のライブラリの振る舞いを壊すもの（一覧が印で絞る、取り消し・削除が印の無いものを無視する、ルーターが応答を捨てる・`willPresent` に `[]` を返す、サンプルが category を消す、戻しが category を消さない）。どれも「壊れた更新を PASS にする道」でなく「テストがライブラリの退行を捕まえるか」の確かめで、印の無い通知の扱いはルーターと一覧の単体テストと、各組の期待値（全文で比べる）が受け持つ。1 つ約 18 分の VM の時間がかかるので、1.15.0 では流さない。

## 8. 流し方

`scripts/mac/test_mac.sh --where vm|vm26 --upgrade [--vm <名前>] [--group A|B|C] [--keep-vm-run]`。`--feature`・`--skip-unit`・`--baseline`・`--qualification`・`--name-each-test`・`--capi`・`--capi-ui` と一緒に渡すと止まる。`--where mac` では止まる。単体テストは流さない（普段の実行が受け持つ）。

**この Mac**（何も起動しない。git・tar・ssh と、ランナーの純粋な関数だけ）:

1. 選び方の確かめ。共用の VM の錠を取る（`vm_lock_take`。取れなければ持ち主を出して止まる）
2. UX-1。閉じた形のソースの規則（`check-sources`）、信頼する部分のハッシュ（UG-21）、宣言の表の照合。`legacy-tree-hash --commit <固定のコミット>` で期待する木のハッシュを出す
3. 資格の確かめ（`vm_qualify`）と同一性の束ね。今の `mac/` とランナーの 2 つのファイルを渡し（`vm_push`）、`git archive <固定のコミット> mac` を `<実行のフォルダー>/legacy/` に渡す
4. 以下の VM の段を `vm_op` で呼び、結果の行を `accept` する。計画は `upgrade-plan`（UG-13）。終わりに更新の型の `summary`（基準なし）を出し、公開してよい値だけを今と同じ結果のフォルダー `mac/MacLibraryExample/build/test_mac/${RUN_ID}-${WHERE}/` に置く（記録の型は計画の `mode` で分かるので、フォルダーの名前は変えない。v3。Claude の C-11）。`upgrade.json`（UG-20）も同じフォルダーに置く
5. `EXIT` の trap（今の `on_exit`）: VM の `upgrade-restore`、`finish`、錠を放す（UG-18）

**VM**（`--in-vm`。今の前置きの事実の確かめの後）:

1. `clean`（`upgrade-active` の印があれば先に戻す。UG-18）・`build`（今のまま）と、新しい `upgrade-tree-hash`（UX-2）・`upgrade-legacy-build`（`legacy/mac` で `xcodebuild build -workspace MacWorkspace.xcworkspace -scheme MacLibraryExample -configuration Debug -destination platform=macOS,arch=arm64 -derivedDataPath <実行のフォルダー>/dd-legacy`、ad-hoc の 4 つの指定。`capped_group` の 40 分）
2. `enumerate`・`check-build`（今のまま。列挙に 7 件が入る）と、新しい `upgrade-check`（段の表・宣言・列挙の照合）
3. `prepare`（今のまま: `dndMirrored`、ほかのアプリの記録を消す、通知の UI の立て直し、外のコピーの登録を外す）と、新しい `upgrade-xctestrun`（2 つの写しを `<実行のフォルダー>/upgrade/` に作り UX-3。DerivedData の 2 つのサンプルの登録を外す）
4. 組ごとに 1 回の `upgrade-group <組>`（組の途中でこの Mac に戻らない。`ssh` の往復が発火の余裕を食わないように）:
   1. `upgrade-active` の印を書く（最初の組だけ）→ 始めの状態に戻す → UX-6
   2. 1.x を置いた場所に置く（`ditto`、`lsregister -f`）→ UX-4（1.x）、UX-5
   3. 前半: 1.x の写しの `.xctestrun`、`-only-testing` でその 1 つ、`TEST_RUNNER_NTK_HOST=vm`・`TEST_RUNNER_NTK_ALLOW`（今の 10 個）・`TEST_RUNNER_NTK_EXPECTED_COPY`（置いた場所の印）・`TEST_RUNNER_NTK_UPGRADE_STEP=<段>`。`capped_group` の 15 分 → `record` → ログから `NTK-UPGRADE-FIRE-AT` と `NTK-UPGRADE-COPY` を取り出す（6.1）
   4. サンプルを止める（`vm_stop_sample`）→ 置いた束を消し、2.0.0 を同じ場所に置く（`ditto`、`lsregister -f`）→ 終えた時刻を記録 → UX-4（2.0.0）、UX-5
   5. 後半: 2.0.0 の写しの `.xctestrun`、同じ変数と `TEST_RUNNER_NTK_UPGRADE_INSTALLED_AT=<時刻>`・`TEST_RUNNER_NTK_UPGRADE_FIRE_AT=<fireAt>` → `record` → `NTK-UPGRADE-COPY` を取り出す → サンプルを止める
   6. 落ちた半分があれば、次の組の前に通知の UI を立て直す（6.1）
5. `upgrade-restore`（UX-7。通ったら `upgrade-active` を消す）→ `finish`（置いた束の登録を外してから、実行のフォルダーを消す）

## 9. 変えるもの

| ファイル | 変更 |
|---|---|
| `MacLibraryExampleUITests/UpgradeUITests.swift`（新） | 7 つのテスト（5 章）。`final class UpgradeUITests: SampleUITestCase`、閉じた形の規則に従う |
| `MacLibraryExampleUITests/Support/LegacySampleApp.swift`（新。信頼する部分） | UG-15（`SampleApp` を包む）。16 章で足したもの: 1.x の段の静的な表（`LegacyStep`・`LegacySteps`）、`requireBeforeFire` と余裕の行（`NTK-TIMING`）、`isLegacy` を `switch` に、`hoverOnLegacyResult` の名前、`realpath(3)` |
| `Support/NotificationScreen.swift`（信頼する部分） | 16 章: `waitForHostValue` を `NotificationEventUITests` から移し、`lastClickTime(of:)`（static）を足した（`UpgradeUITests` と共用） |
| `MacLibraryExample/NotificationSampleView.swift` | 16 章: 注釈の文だけ（UG-7 の例外の 2 行の説明） |
| `Support/NotificationCenterUI.swift`・`SystemLabels.swift`・`StepCode.swift`（信頼する部分） | UG-15（返信の欄の placeholder の引数と、段の符号 `legacyApp`・`legacyResult`・`upgradeStep` だけ） |
| `Support/DeviceRequirements.json` | 7 つの宣言（5.5） |
| `MacLibraryExampleUITests/SupportRuleTests.swift` | 秒の窓 1〜4 と `fireAt` の計算、1.x の結果の文の読み方、段の列に同じ文が続かないこと |
| `MacLibraryExample.xcodeproj/project.pbxproj` | 2 つの新しいファイルを UI テストの target に足すだけ |
| `scripts/mac/mac_ui_runner.py` | `SCRIPT_ONLY_CLASSES`、`EXCLUSION_REASONS` に `scriptOnly`（`exclusion_reason` の順）、`OS_ONLY_TESTS` に UC2・UC2b、`PRECONDITION_NAMES` に `upgradeTiming`、`RUNNER_PROBLEMS` に `upgradeFireAt`・`upgradeInstall`・`upgradeTables`、`CLASS_MINIMUMS`、`TRUSTED_FILES`、`RUN_APPS`（UG-18）、固定のコミット（`LEGACY_TAG`・`LEGACY_COMMIT`）、`UPGRADE_STEPS`（VM ごと）、`upgrade-plan` と計画の `mode`、更新の型の `summary`、`upgrade-check`・`upgrade-xctestrun`・`upgrade_copies`・`upgrade-framework`・`legacy-tree-hash`・`upgrade-tree-hash`・`NTK-UPGRADE-FIRE-AT`／`NTK-UPGRADE-COPY` の取り出し・`upgrade.json` の書き出し |
| `scripts/mac/tests/test_mac_ui_runner.py` とフィクスチャ | 列挙の件数、除外の理由、計画と判定、写しと登録の数え方、7 章の後半の自己テスト |
| `scripts/mac/test_mac.sh` | `--upgrade` の型と VM の段（8 章）、`in_vm_main` の新しい段、`on_exit`・`vm_finish`・`vm_clean` の変更（UG-18）、先頭で消す変数 |
| `scripts/README.md` | `--upgrade` の使い方 |
| 普段の基準 `scripts/mac/baselines/test_mac.baseline.vm-15.8.3.json`・`…vm26-26.6.2.json` | 最後の全件の回で取り直す（UG-14） |
| UI テストの設計書 1 章・3.4（`scriptOnly`、`upgrade.json`、更新の型の記録の名前）、DoD、README の状態の行、この文書の結果の章 | 結果と表 |

サンプルとライブラリのコードは変えない（UG-7）。
- 例外（2026-12-06、合意済み）：`NotificationSampleView` の `onAppear` で、サンプルの delegate の記録（`hostEvent`・`hostPresented`）を読み直す 2 行だけ足した。
  - 理由：メニューがこの画面を作るのは、コールドスタートの応答が記録されるより前である。そのため画面の `@State` には古い値が残り、UB2 の `hostEvent` が見えなかった。手で使う人にも起きる、サンプルの既存の不具合である。ライブラリと 1.x の側は変えていない。

VM に渡すランナーのファイルは今の 2 つのまま（F-22）。結果のフォルダーの名前は今の `${RUN_ID}-${WHERE}` のまま。

## 10. 前もって確かめること（実装の前に VM で）

どれも VM の中だけで、使い捨ての写し（コミットしない）で確かめ、確かめたら消す（iOS の 8 章、UI テストの設計書 9.0 と同じ）。15 と 26 の両方で行う。**順は 12 章の段 2・3**: 準備の UQ-1 と UQ-2（UQ-4・UQ-7 は写しの `.xctestrun` で置いた場所のアプリを起こすので、UQ-2 を先に。Claude の B-6）の後、やり方そのものを潰しうる UQ-4・UQ-6・UQ-7 を測り、1 つでも潰れたら実装に進まず設計に戻る（下の「潰れの基準」）。

**測り方の決まり**（v3。Claude の B-7）:

- 測る間はずっと共用の VM の錠を持つ（`python3 scripts/mac/ntk_vm_lock.py hold --repo native-toolkit --run-id <測りの ID> …` を測りの始めから終わりまで動かしておく。F-13）。錠が取れなければ待ち、`unity-native-plugin` の回と重ねない
- 画面で見るもの（UQ-4 の確認の窓、UQ-8 のメニュー）は、VM の中で `screencapture` を撮り、画像は VM の測りのフォルダーに置く。見るときだけこの Mac の作業用の一時フォルダー（リポジトリの外）に写し、測り終えたら両方から消す。リポジトリにもコミットにも入れない
- 見るのは測る者（Claude）。確認の窓が出たとき（UQ-4 が潰れたかの判断）は、画像を利用者に見せて判断を仰ぐ
- 測った数（秒、件数、窓の有無）は、この文書の結果の章に書く（画像は書かない）

| ID | 前提 | 確かめ方 | 違ったら | 潰しうるか・潰れの基準 |
|---|---|---|---|---|
| UQ-1 | 1.14.0 のサンプルが VM の Xcode（15 は 26.3、26 は 26.6）で、`git archive` の木から ad-hoc で組める | UG-2 の命令で組む。警告の数を記録する | F-14 の dist の 1.3.0 の xcframework で 1.x のサンプルを組む形に替え、UX-2 と UX-4 をそれに合わせる | いいえ（逃げ道あり）。準備として最初に行う |
| UQ-2 | 写しの `.xctestrun`（UG-4 の置き場）で置いた場所のアプリが起動し、`XCUIApplication()` がそれを指す。`.xctestrun` の鍵の名前（macOS の UI テストの target の `UITargetAppPath`・`DependentProductPaths`・`UITargetAppEnvironmentVariables` の中身）。`__TESTROOT__` を展開した写しを受けるか | 実物の `.xctestrun` を読み、写しで 1 件の試しのテストを流す | 鍵の名前を実物に合わせる。展開した写しを受けないなら UG-4 の替えの形。置いた場所を受けないなら、UG-3 を「DerivedData の束を置き換える」に替える（設計に戻る） | 一部。置いた場所を受けなければ設計に戻る。UQ-1 の直後に行う |
| UQ-4 | 置き換え（`rm -rf` → `ditto` → `lsregister -f`）の後も、通知の許可、+1 分の予約、表示中の通知、category が残る。ad-hoc の署名が違う 2 つの束が同じコンテナーを使っても、確認の窓が出ない | 1.x で 4 つを残し、置き換え、2.0.0 を起動して読む。窓は画面で見る（上の決まり） | — | **はい**。**4 つのうち 1 つでも残らない、または押さずに済ませられない確認の窓が出たら潰れ**: 実装に進まず、DoD のこの行を理由とともに開いたまま残し、利用者に知らせる（残らないのは製品か OS の問題として別に調べる。窓は 13.2 の R-2） |
| UQ-6 | 始めの状態への戻し方。サンプルの予約・表示中の記録・category・通知の設定の項目がどこにあり、何を消せば 1.x から見て `notDetermined`・予約 0・表示 0・category 無しになるか（15 は `com.apple.ncprefs` と `usernoted` の `db2/db`、26 は group container の設定。`vm_reset_permission`・`vm_nc_drop_other_apps` の延長） | `db2/db` の表の構造を読み、サンプルの行だけを消して立て直し、1.x で読む。category の無いことは、category の id を持つ通知に `Options` が出ないことで見る。各 VM で 3 回続けて同じ結果になること | — | **はい**。**DB を直に消して 3 回続けて始めの状態にならなければ潰れ**で、設計に戻る。v2 で書いた逃げ道（2.0.0 のサンプルの `RemoveCategory` などを押す段）は、テストのメソッドか段を足し、権限を `notDetermined` に戻せないので、そのまま使わず設計に戻って決め直す（Claude の C-10） |
| UQ-7 | 1.x で `ScheduleCalendar(+1m)` を秒 1〜4 で押してから、後半の発火の前に終えるべき段（UG-6）が終わるまでが、`fireAt` より十分前 | 8 章の順を手で写した試しで、各後半の「余裕 = `fireAt` − 段が終わった時刻」を測る（両 VM で各 3 回、組 A・B・C の後半それぞれ） | 余裕が足りなければ、前半の最後の読みと後半の最初の読みを減らして測り直す | **はい**。**読みを減らした後も、各 VM の 3 回の最小の余裕が 15 秒に届かなければ潰れ**で、設計に戻る（UG-6 を決め直す）。テストの中の守りは 5 秒（UG-6）で、15 秒との差は VM の揺れの幅 |
| UQ-3 | 前半で 1.x のアプリが読む `MacLibrary.framework` が 1.3.0 | 前半の途中で、VM の中で動いているサンプルの読んだ像を `vmmap` か `lsof -p` で読む（試しのときだけ） | 探し先の替え方（UG-4）を直す | いいえ |
| UQ-5 | DerivedData の 2 つのサンプルの登録を外した後、`lsregister -dump` のサンプルのコピーが置いた場所だけで、`xcodebuild test-without-building` が DerivedData のコピーを登録し直さない。バナーのクリックで置いた場所のコピーが起きる | 各段の後に `lsregister -dump` を読む。NC1 の形で 1 回起こし、`launchCopy` を見る | 登録し直すなら、UX-5 を後半の `xcodebuild` が始まった後（起こす直前）にも行う形に替える | いいえ |
| UQ-8 | 前面の 2.0.0 で、印の無い 1.x の通知がホストの delegate を通ってバナーで出て、`Options` に 1.x の category の `Open`・`Reply` が出る。15 で `Reply` の入力と Return が `hostEvent` の `actionId=reply` になる（26 は `Open`）。包んだ `SampleApp` で 1.x の半分の `NotificationCenterUI`（`hasKeyboardFocus` を含む）が働く | 組 C の手順を試しのテストで | 15 で返信が通らなければ、15 も `Open` にし（UG-9）、返信は確かめていないと記録する。1.x の半分で口が働かなければ、信頼する部分の口を直す | いいえ |

v1 の UQ-9（通知センターの一覧から押す）と UQ-10（起動していないアプリを追う）は、組 D と UG-16 の B を外したので測らない。

## 11. 移行ガイドに書くこと（マニュアルの macOS の 2.0.0 の移行ガイド。段階 4）

この設計で分かったことと、テストで確かめたことから、次を書く（3 言語）。

- **アプリの bundle id を変えない**。通知の予約・表示中の通知・category・通知の許可はアプリの bundle id に結びつく。2.0.0 で変わったのは `MacLibrary.framework` の bundle id（`mac.library.MacLibrary.MacLibrary` から 0g の後の id）だけで、OS に残ったものには効かない。framework を bundle id で探すコード（`Bundle(identifier:)` など）は直す。1.x と 2.0.0 の framework は同じアプリに入れられない
- **1.x が残した通知**（印が無い）: 一覧に出て、`identifier` で取り消し・削除できる。前面の表示とクリックは、`installDelegate()` の前に自分の delegate を置き、それが `willPresent`・`didReceive` を持てばその delegate に、無ければライブラリのイベントに届く（SW-23）。ライブラリのイベントの userInfo は文字列の値だけ（SW-20）。Unity（ふつうホストの delegate を持たない）ではライブラリのイベントに届く（この枝はルーターの単体テストで確かめた。UG-7）
- **1.x が登録した category** は残り、2.0.0 からそのまま使える（組 C）。2.0.0 で category を登録・削除すると、OS の今の一覧を読み直して同じ id だけを置き換え・外し、ほかの category は残る（SW-22。単体テストで確かめた。1 章の分け方）
- **通知の許可**は残る。もう一度許可を求める必要は無い
- **アプリの置き換え方**: 古い `.app` を消して新しいものを同じ場所に置く。古いコピーを別の場所に残すと、通知のクリックでどのコピーが起きるかは LaunchServices が決め、古いコピーが起きうる（版が同じならなおさら）
- **署名の主体（Team）を変えない**（UQ-4 の結果しだいで、変えたときに出る確認の窓のことを書く）

## 12. 見積もりと段の順

範囲を絞った後の見積もり（目安 1.5 日。v3 の直しで約 0.5 時間増えた）。段は上から順に進め、**段 2 で 1 つでも潰れたら段 3 以降に進まず、設計に戻る**（潰れの基準は 10 章）。

| 段 | 中身 | 作業 | VM の時間 |
|---|---|---|---|
| 1 | この設計書のレビューと直し（v2 のレビューは済み。v3 の直しの確かめ） | 約 1 時間 | - |
| 2 | **前提を先に測る**（錠を持ったまま）: UQ-1（1.x を組む）→ UQ-2（写しの `.xctestrun`）→ UQ-4（置き換えの後に残るか、確認の窓）→ UQ-6（始めの状態への戻し）→ UQ-7（発火の余裕）。15 の VM で済ませてから 26 の VM | 約 2 時間 | 約 1.5 時間 |
| 3 | 残りの前提 UQ-3・UQ-5・UQ-8（1 件の試しのテストにまとめ、両 VM で） | 約 0.5 時間 | 約 0.5 時間 |
| 4 | テストの側（`LegacySampleApp`、`UpgradeUITests` の 7 件、`NotificationCenterUI` の返信の欄、`SupportRuleTests`） | 約 2 時間 | - |
| 5 | ランナー（表、`upgrade-plan`、更新の型の要約、確かめの段、`upgrade.json`）と自己テスト | 約 2.5 時間 | - |
| 6 | `test_mac.sh --upgrade` と VM の段、`on_exit`・`vm_finish`・`vm_clean` | 約 1.5 時間 | - |
| 7 | 最初の通しと直し（15 → 26。信頼する部分のハッシュは仮。UG-21） | 約 1 時間 | 約 1 時間 |
| 8 | 変異 UM-1〜UM-5（15 の VM、1 つの変異が 1 回の実行。約 18 分 × 5） | 約 0.5 時間 | 約 1.5 時間 |
| 9 | 実装のレビュー、直し、信頼する部分のハッシュの取り直し（UG-21）。最後の通し: 両 VM の `--upgrade`（DoD の記録）と、両 VM の普段の全件で基準を取り直す（UG-14） | 約 1.5 時間 | 約 2.5 時間（更新のテスト 2 × 約 24 分、普段の全件 2 × 約 50 分） |
| 10 | 記録（この文書の結果の章、DoD（12.1 の文）、UI テストの設計書、README） | 約 0.5 時間 | - |
| 計 | | **約 13 時間（約 1.5 日強）** | **約 7 時間**（作業と一部重なる） |

1 回の通し（1 つの VM）の内訳の見込み: 資格と受け渡し 3 分、組み立て 10 分（2.0.0 の build-for-testing と 1.x の build）、組 A 約 3.5 分、組 B 約 2.5 分、組 C 約 3.5 分、片付け 1 分で、**約 23.5 分（約 24 分）**（v2 の「約 22 分」は足し算の誤り。Claude の C-11）。秒の窓の待ち（最長約 60 秒）と、発火までの待ちが多くを占める。`--group` の 1 回は約 18 分。

### 12.1 DoD の記録に書く文（段 10。Claude の B-8）

DoD の該当の行の結果には、通った回の ID と次の文を書く（UQ の結果で変わった所は直す）:

> 15.8.3 と 26.6.2 の VM（arm64 だけ）で、1.14.0 のサンプル（`MacLibrary` 1.3.0）を実行のフォルダーの中の決まった場所に置き、同じ場所で 2.0.0 に置き換えた。予約・表示中の通知・通知の許可・1.x の category が更新を越えて残り、2.0.0 で一覧・取り消し・削除でき（組 A）、止まった 2.0.0 に向けて発火した 1.x の予約のバナーのクリックで置いた場所のコピーが起き（組 B）、前面の 2.0.0 で 1.x の category のアクションが届いた（組 C）。起動したコピーは、置いた場所の実行のフォルダーからの相対の道（`install/MacLibraryExample.app`）と印（道の SHA-256 の先頭 12）、登録されたコピーの数で `upgrade.json` に記録した。確かめていないこと: (1) 26 は `Reply` でなく `Open` を確かめた（`mac26-reply` が保留のため）。26 では返信の欄を開かないので 1.x と 2.0.0 の category を文字で見分けておらず、組の始めに category を消したことと、2.0.0 のサンプルがこの流れで category を登録しないことに頼る。(2) ホストの delegate が無い枝（Unity の形）は単体テストだけで確かめた。(3) 両方の束は ad-hoc の署名で、利用者の更新（同じ Team の署名）とは署名の主体の形が違う（13.2 の R-2）。(4) 更新の前に配られた通知を、更新の後に通知センターの一覧から押すこと（組 D）は 1.15.0 の対象外。(5) 2.0.0 が category を変えたときに 1.x のほかの category が残ることは単体テストで確かめた。

## 13. 決めたことと危険

### 13.1 決めたこと（2026-12-05、利用者の「絞って作る」）

| ID | 問い | 決め |
|---|---|---|
| Q-1 | ホストの delegate が無い枝（Unity の形）も UI の段で見るか（UG-7 の B） | **見ない**。その枝はルーターの単体テスト（F-7）に残す。サンプルは変えない |
| Q-2 | 組 D（更新の前に表示された通知を一覧から押す）をどうするか（UG-8） | **1.15.0 では対象外**（1 章の理由）。DoD の記録に、更新の前に配られた通知のクリックは確かめていないと書く（12.1） |
| Q-3 | 普段の基準をいつ取り直すか（UG-14） | **更新のテストのクラスを入れた後の最後の全件の回で、両 VM の基準を取り直す**。そこで `scriptOnly` の 7 件の除外の追加を認める |
| Q-4 | `unity-native-plugin` に、1.x の `UnityMacPlugin` から 2.0.0 の C ABI への更新を確かめてもらうか | **頼まない** |
| Q-5 | 「2.0.0 の最初の起動が 1.x の通知から」の形（UG-16 の B）を足すか | **足さない** |

### 13.2 危険

| ID | 危険 | 手当て |
|---|---|---|
| R-1 | 発火の時刻を細かく決められない（UG-6）。VM が遅いと後半が間に合わない | UQ-7 を早く測り、潰れの基準（15 秒）で止める。テストの中では `fireAt − 5 秒` を毎回守り、`upgradeTiming` で製品の失敗と分け、PASS にはしない（UM-4） |
| R-2 | 2 つの ad-hoc の束（cdhash が違う）が同じ sandbox のコンテナーを使うと、確認の窓が出るかもしれない（利用者の更新では署名の主体が同じなので起きにくい） | UQ-4 を早く測る。押さずに済ませられない窓が出たら潰れとして止める。DoD の記録に署名の形の違いを書く（12.1） |
| R-3 | `xcodebuild` や `usernoted` が DerivedData のコピーを登録し直し、別のコピーが起きる | UX-5 を各半分の前に（UM-3）。各半分のコピーの印（UG-5 の (5)）。UQ-5 |
| R-4 | 始めの状態の戻し（`usernoted` の DB を直に消す）が `usernoted` を壊す | UQ-6 を早く測る。VM だけで行い、消す範囲をサンプルの行だけに限り、消した後に立て直して読む。壊れたら VM を作り直す手順（0a 1 章の出どころ）に戻る |
| R-5 | バナーが出ない揺れで組が落ちる | 自動のやり直しはせず、立て直しの回数を記録し、全体を流し直す（UG-17） |
| R-6 | 返信の文字はホストの記録に出ないので見ていない（F-5） | ホストの delegate に渡すのは OS の応答そのもので、文字はライブラリを通らない。ライブラリのイベントの枝の文字は F-7 の単体テスト |
| R-7 | 更新の前に配られた通知のクリック（組 D）を確かめていない | 1.15.0 では受け入れる（Q-2）。応答の経路は組 B と同じ。DoD の記録に明記する（12.1） |
| R-8 | ライブラリの退行を捕まえるかの変異を流していない（7 章で外した） | 各組の期待値を全文で比べ、印の無い通知の扱いは単体テストが受け持つ。退行が見つかれば、その時に該当の変異を足す |
| R-9 | Hardened Runtime の下で `DYLD_*` が効かない、または効く | どちらでも UG-4 の A なら前半は 1.x を読む。UQ-3 で読んだ像を確かめる |
| R-10 | 戻し方で DB の行を直に消すと、`usernoted` が DB を作り直し、ほかのアプリの記録も消える（15 章。両 VM で 1 回ずつ） | DB の行を消す前に `usernoted`・`NotificationCenter`・（26 は）`usernotificationsd` を止め、消した後に立て直す。作り直しの行（`Database failure`）を `log show` で数えて実行の記録に書く。許可は設定のファイルにあるので残る |
| R-10 | 落ちた・止められた実行が、1.x の category や許可を VM に残し、次の実行（`unity-native-plugin` の回も）の前提を変える | `upgrade-active` の印と `vm_clean` の戻し（UG-18） |

## 14. レビューの対応

v2（`1486b97d`）へのレビュー: Codex（A3 B1 C1）、Claude のサブエージェント（A0 B8 C11）。どの指摘もソースで確かめ、すべて受けて直した（異論は無い）。

| ID | 重さ | 問題 | 対応 |
|---|---|---|---|
| Codex A1 | A | UC1（と UA1）が、ポインターをバナーに乗せたまま根が消えるのを待つ。ポインターの下のバナーは消えない | 確かめた（`SampleApp.swift` の `hoverOnResult`、N20）。1.x を前に出し、ポインターを 1.x の結果の `Text` に移す口 `hoverOnLegacyResult` を信頼する部分に足し、UA1・UC1 の根が消える待ちの前に置いた（5.1、5.2、5.4、UG-15、F-17） |
| Codex A2 | A | UB2 の根の時刻（見つけた時刻）では、止めた後に配られたことを示せない。GetScheduled と停止の間に配られると動いているプロセスに行く | 確かめた（`appearedAt = Date()`、NC1 の T0 と期限）。前半が `fireAt` を計算して出し、VM の段が後半に渡し、後半は停止（と取り消し・読み）が `fireAt − 5 秒` より前に終わったことを毎回確かめ、遅れたら `upgradeTiming` にした（UG-6、5.1、5.3、6.1、6.2、F-18） |
| Codex A3 | A | 今の要約は絞らない VM の計画に `#buttonCoverage` を要り、普段の基準を読んで比べ、計画に無い普段のテストを範囲に数える。更新の型が無い | 確かめた（`mac_ui_runner.py` の 2883・2949・4251 行あたり）。`"mode": "upgrade"` の計画と更新の型の要約を決めた（`#buttonCoverage` なし、基準なし、範囲は計画の 6 件、UX の記録はそれぞれちょうど 1 つ）（UG-13、5.5、F-15） |
| Codex B1 | B | UC2・UC2b は今の category を使うだけで、SW-23 の「残る」を支える読み直し（`NotificationCategoryQueue`）は偽の中心の単体テストが見る。分け方を書いていない | 確かめた。1 章に分け方を書き、範囲の表と移行ガイド（11 章）と DoD の文（12.1）に反映した（F-19） |
| Codex C1 | C | 一覧の単体テストは写した値を差し込むので、本物のリポジトリが OS の要求を含めることを見ていない | 確かめた（`NotificationRepositoryImpl.swift` の 193 行あたり）。組 A を「本物のリポジトリの結合の確かめ」と名づけた（1 章、5.2、F-20） |
| Claude B-1 | B | Codex A3 に加え、`preflight` がサンプルの型で `--unit-enumeration` を要る。入口、計画の `mode`、`runStopped`、UC2b・UC2 の除外の理由が決まっていない | 確かめた（3319 行）。入口を `upgrade-plan`（単体の列挙なし）にし、`mode`、`runStopped`、もう一方の OS の 1 件は `osOnly` と決めた（UG-12、UG-13、5.5、6.1） |
| Claude B-2 | B | `#upgrade<名前>-<組>` は `_PUBLIC_TEST` に合わない。UX-4・UX-5 は組ごとに 2 回ある | 確かめた（`#[A-Za-z]+`）。名前を `MacLibraryExampleUITests/<組>/<legacy\|upgraded>#upgradeFramework` などにし、5.5 にすべて並べた。`NTK-RUNNER:` の新しい名前を `RUNNER_PROBLEMS` に足す（UG-13、9 章、F-16） |
| Claude B-3 | B | 起動したコピーの道を公開の結果のどこに置くかが無い（`public_record` の鍵は閉じ、`lsregister_copies` は実行のフォルダーの中を数えない） | 確かめた。閉じた語彙の `upgrade.json` と、中も数える `upgrade_copies` を決め、UI テストの設計書 3.4 に足す（UG-20、3 章、9 章） |
| Claude B-4 | B | 1.x の半分で `NotificationCenterUI` をどう使うか（init が `SampleApp` を要り、`state`・`hasKeyboardFocus` を使う） | 確かめた（F-21）。推奨どおり、1.x も `launchSample()` で起動し、`LegacySampleApp` が `SampleApp` を包む形にした。init は変えない。働くかは UQ-8 で見る（UG-15） |
| Claude B-5 | B | 6 章は UX-5 で後半の前に止まるとし、UM-1・UM-2 は UX-4 の後に半分が流れることを期待していて食い違う | 確かめた。UX ごとの扱いの表（6.1）を置き、UX-4・UX-5 の不一致は「記録して組を FAIL、半分は流す」、前提を崩すものは `runStopped` にした。UM-1〜UM-3 をそれに合わせた（UG-19、7 章） |
| Claude B-6 | B | UQ ごとの「潰れ」の基準が無い。UQ-4・UQ-7 は写しの `.xctestrun` を要るのに UQ-2 が後 | 受けた。UQ-4・UQ-6・UQ-7 に潰れの基準を書き（UQ-7 は読みを減らした後の 3 回の最小の余裕が 15 秒未満、UQ-4 は 4 つの 1 つでも残らなければ DoD を理由とともに開いたまま）、UQ-2 を UQ-1 の直後に移した（10 章、12 章） |
| Claude B-7 | B | 測りの間の錠、画面の見方、見る人が書かれていない | 受けた。錠を測りの間ずっと持つこと、`screencapture` は VM の中で撮り、見るときだけリポジトリの外の一時フォルダーに写して消すこと、見るのは Claude で窓が出たら利用者に見せることを書いた（10 章の「測り方の決まり」） |
| Claude B-8 | B | 段 10 の DoD の文が決まっていない（26 は `Open`、26 は category を文字で見分けない、ホストなしの枝は単体だけ、両方 ad-hoc、道は相対と印、arm64 だけ、組 D は外） | 受けた。12.1 に文を書き、UG-9 にも 26 の見分けの限りを書いた |
| Claude C-1 | C | `upgradeTiming` は前提の名前で、段の符号ではない | 確かめた（`PRECONDITION_NAMES`）。`StepCode` の一覧から外した（UG-15、9 章） |
| Claude C-2 | C | UC1 の始めに `RequestPermission` が無い | 受けた（5.4） |
| Claude C-3 | C | UA1 は根を押してはいけない（出るのを最長 25 秒待つだけ） | 受けた。「押さない」と書いた（5.2） |
| Claude C-4 | C | `vm_finish`・`on_exit`（`finish` の前に `upgrade-restore`）・`in_vm_main` の段・`RUN_APPS`、落ちた実行を `vm_clean` が戻すための印が無い | 確かめた（F-22）。UG-18 に 5 つの変更と `upgrade-active` の印を書いた（8 章、9 章、R-10） |
| Claude C-5 | C | 写しの `.xctestrun` を元と同じフォルダーに置くと `xctestrun_of`・`vm_build` の「ちょうど 1 つ」が崩れる | 確かめた（`test_mac.sh` の 342・350 行）。写しを `<実行のフォルダー>/upgrade/` に `__TESTROOT__` を展開して置き、受けなければの替えを UQ-2 に付けた（UG-4） |
| Claude C-6 | C | `git archive <commit> mac` の期待する木のハッシュの出し方と VM の段が無い | 受けた。`legacy-tree-hash --commit` と VM の `upgrade-tree-hash`（同じ並べ方）を決め、自己テストに足した（UG-2、8 章、7 章） |
| Codex v3 A1 | A | UG-4 が `__TESTROOT__` を半分ごとの `Build/Products` に展開するので、1.x の半分では `build` で組まない UI テストの実行役と xctest の束が無くなる。展開は UG-5 の「ほかの鍵は元と同じ」とも食い違う | 受けた（v3.1）。展開は両方の写しで今の組み立ての置き場にし、半分ごとに替えるのはアプリの道と framework の探し先だけにした。UX-3 は展開して正規化した元と比べる（UG-4・UG-5・UX-3）。実際に起動するかは UQ-2 で見る |
| Claude C-7 | C | `launchCopy == NTK_EXPECTED_COPY` を UB2 だけでなく UA2・UC2・UC2b でも、前半では動いている 1.x の束の印も見るべき | 受けた（UG-5 の (5)、5.1〜5.4）。`NSRunningApplication` は信頼する部分の中ですでに使っている |
| Claude C-8 | C | 「UM-4・UM-5 は組み立てを使い回す」口が無い。13 分の数も誤り | 受けた。使い回しをやめて 1 つの変異を 1 回の実行（約 18 分）にし、段 8 の VM の時間を 1.5 時間に直した（7 章、12 章） |
| Claude C-9 | C | DoD の回は信頼する部分のハッシュが合わなければ止まる。段 7・8 の扱いが無い | 受けた。段 7・8 は仮のハッシュ（コミットしない）、段 9 で取り直す（UG-21） |
| Claude C-10 | C | UQ-6 の逃げ道はテストのメソッドを足すので「設計に戻る」にすべき | 受けた。逃げ道はそのまま使わず設計に戻ると書いた（10 章） |
| Claude C-11 | C | VM に渡すランナーのファイルは 2 つ。22 分は 23.5 分の誤り。結果のフォルダーの名前が今の `${RUN_ID}-${WHERE}` と違う | 確かめた（F-22）。2 つに直し（UG-11）、約 24 分に直し（12 章）、フォルダーの名前は今のままにした（8 章、9 章） |

## 15. 前提の確かめの結果（2026-12-05、v4）

VM の中だけ、使い捨ての写しで測り、測った後に消した（10 章の決まり）。

| ID | 15（15.8.3、Xcode 26.3） | 26（26.6.2、Xcode 26.6） |
|---|---|---|
| UQ-1 | そのとおり。1.14.0（`eaa20819`）の木を ad-hoc で組めた（約 21 秒、警告はランナーの数え方で 0）。束の framework は `mac.library.MacLibrary.MacLibrary` / `1.3.0`。`Contents/Frameworks/MacLibrary.framework/Resources/Info.plist`（リンク経由）で読める | 同じ（約 28 秒、警告 0） |
| UQ-2 | そのとおり。`.xctestrun` の鍵の名前は仮の実装（`UPGRADE_XCTESTRUN_KEYS`）と同じ。`__TESTROOT__` を展開した写しを `xcodebuild` が受け、置いた場所のアプリが起きた（実行役は今の組み立て）。置いたアプリは `DYLD_FRAMEWORK_PATH` で組み立ての置き場の framework を読む（26 で `lsof`）ので、UG-4 の探し先の替えは欠かせない | 同じ |
| UQ-6 | そのとおり。3 回続けて始めの状態（`notDetermined`・予約 0・表示 0・category 無し）。戻し方: サンプルを止める → `com.apple.ncprefs` の `apps` からサンプルの項目を除いて `killall cfprefsd` → `usernoted` の `db2/db` で `delete from app where identifier='<サンプルの id>'`（DB のトリガー `app_deleted` が `record`・`requests`・`delivered`・`displayed`・`snoozed`・`categories` を消す）→ `killall usernoted NotificationCenter` と 5 秒 | 15 と同じ戻し方では 3 回のうち 1 回 category が残った（DB は空。`usernotificationsd` が止まらずに持っていたと見る）。**26 用の戻し方で新しく 3 回続けて始めの状態**: 設定は group container の `group.com.apple.usernoted.plist`（`defaults export`→ サンプルの項目を除く →`defaults import`）、DB は同じ `delete from app …`（26 は `snoozed` の表が無い）、立て直しは `killall usernoted NotificationCenter usernotificationsd` と 5 秒 |
| UQ-4 | ad-hoc のまま（v3 の形）は**潰れ**: 許可と category は残り、予約と表示中は 2.0.0 から 0 件。切り分け: 同じ束の置き直しは 4 つとも残る。違う ad-hoc の束では予約と表示中だけ見えない。元の束に戻すと見える（`ncprefs` の `src` が要件ごとに増える）。自己署名の証明書で揃える形は AMFI が起動を拒み（-423）、信頼の設定は ssh から入らない（GUI の認可が要る）ので採らない。**1.x を識別子だけの要件で当て直す形（UG-2 の v4）で、2 回とも 4 つが残った**。対照（2.0.0 は `cdhash` の要件のまま）でも残ったので、効くのは 1.x が登録したときの要件。確認の窓は出ない | 1.x を識別子だけの要件で当て直し、2.0.0 は当て直さない形で 2 回とも 4 つが残った（`src` 1、保存された要件は識別子だけ）。発火の後は表示中に入る。確認の窓は出ない（画像 12 枚を見た）。`record` の `presented` は 26 では 0 のままなので、発火は `delivered_date` と GetDelivered で見る |
| UQ-7 | 余裕の最小（3 回）: 組 A 39.9 秒、組 B 46.1 秒、組 C 45.7 秒。読みは減らしていない | 組 A 40.1 秒、組 B 45.5 秒、組 C 45.1 秒 |

- UQ-7 の内訳（fireAt の何秒前か。どの回もほぼ同じ）: 押した 59.0、1.x のテストが終わった 57.0、置き換えが終わった 56.0、2.0.0 のテストが始まった 54.4、段が終わった A 約 40・B と C 約 45.5。押したのは秒の窓の始め（1.0 秒）で、窓の終わり（4 秒）なら約 3 秒減る（A の最悪は約 37 秒の見込み）。試しは軽い口（押すごとの通知センターの確かめと画像なし）で、本物の Support では押すごとに数百ミリ秒〜1 秒長くなる見込み（A は 6 段）。どれも 15 秒の基準に余る
- **戻し方の副作用**: 両 VM で、組 B の後の戻し（止まったサンプルの通知を `usernoted` が扱っている最中に DB の行を直に消した）の直後に、`usernoted` が `Database failure, attempting to remove and re-create it` で DB を作り直し、ほかのアプリの `app` の行も 0 になった（許可は設定のファイルにあるので残る。今日の測りの前にも同じ作り直しの跡があった）。普段の `prepare` もほかのアプリの記録を消すので実害は小さいが、実装では **DB の行を消す前に 3 つのプロセスを止め、消した後に立て直す**順にし、作り直しが起きたかを `log show` で数えて記録する（13.2 に R-10 として足す）
- 起動したばかりの VM では最初のバナーが出ないことがある。`killall NotificationCenter usernoted` と 5 秒の後は毎回出た（UG-10 の組の始めの立て直しは欠かせない）
- ssh からの `screencapture` は画面の収録の許可が無く窓を写さない。窓はテストの中で `XCUIScreen.main.screenshot()` を添付して見る
- DoD の記録（12.1）に足すこと: VM の 1.x は識別子だけの要件で当て直した ad-hoc の束で、配布の署名（Developer ID・同じ Team）での更新は測っていない。署名の要件が変わる更新（ad-hoc の組み直しなど）では、予約と表示中の通知は新しい束から見えない（OS の振る舞い。マニュアルの移行ガイドに書く）

## 16. 実装のレビューの対応（2026-12-06）

実装（`8c8f44ea` まで。`4e403034`・`356aff35` を含む）への Codex（A4、変異の判定に B）と Claude のサブエージェント（B と C）の指摘を、ソースで確かめて直した。直しは `d5e405d7`（スクリプトと信頼する部分）と `a6d2623f`（変異の判定）。ライブラリと 1.x の側は変えていない。サンプルは注釈の文だけ。

### 16.1 対応

| ID | 重さ | 問題 | 対応 |
|---|---|---|---|
| Codex A1 | A | R-10 の「止めてから消す」が更新の戻しだけで、普段の `prepare` の DB の削除は止めていない。止まったかを確かめない。作り直しの数は `clean`・`prepare` の後から数えている | 受けた。DB の削除はすべて 1 つの口 `vm_nc_db_delete` を通す（自己テストで、`sqlite3` の削除の文がほかに無いことも見る）。DB が無い・`usernoted` か `NotificationCenter` が動いていない・`kill -STOP` の後に状態 `T` と見えない（ほかの pid が無いことも見る）なら、**消さずに段を失敗**にする。消した後に止まったままかを見直してから `kill -KILL`、全部が新しい pid で戻るのを最長 30 秒待ち（戻らなければ失敗）、5 秒置く。作り直しの数は `clean` の前の `upgrade-begin` が書く始まりから数え、始まりが無ければ `?` |
| Codex A2 | A | `upgrade-active` の印は実行の id を書くが比べていない。別の実行の印も消しうる。残った印を戻せなくても実行が進む | 受けた。印は `set -C` で書き、ほかの実行の印は書き換えない。戻し（UX-7）は自分の印か印が無いときだけ消し、ほかの実行の印があれば何もせず失敗にする。`vm_clean` は残った印があれば、その実行のフォルダーの下の登録を外して確かめ、状態を戻し、印を消す。できなければ**何も変えずに実行を止める**（型を問わない）。`on_exit` の戻しは `clean` を通った実行だけ |
| Codex A3 | A | `lsregister -u` の後に登録が消えたかを見ていない | 受けた。`registered-under`（新しいランナーの口。束の id 2 つで、`realpath` が根か根の下の道を数える）で外す前と後の `-dump` を読み、後が 0 でなければ UX-7 を失敗にし、印と束を残す。`vm_finish` も更新の型の実行では実行のフォルダーの下を同じく確かめ、残ればフォルダーと印を残して失敗（次の `vm_clean` が戻す） |
| Codex A4 | A | 15 の設定の読みに失敗しても「消えた」と同じ扱い。立て直しの待ちが切れても進む。DB が無くても進む | 受けた。`vm_nc_has` が「ある（0）・無い（1）・読めない（2）」を返し、読めなければ戻しを失敗にする（15 は `defaults export com.apple.ncprefs` を `plistlib` で読む。26 は今の口）。待ちの期限切れと DB が無いのも失敗 |
| Codex B | B | 変異の判定が緩い。UM-5 は `runStopped` でも通る。UM-1・UM-2 は「どこかで落ちた」で通る | 受けた。判定の表を「組・テスト・符号・`only`・種類」にし、`<組>#upgradeReset` がちょうど 1 回通ったこと、期待した種類（既定は `failed`）、期待した符号がすべてあること、`only` なら符号がちょうどそれだけであることを見る。UM-1 は `A/legacy#upgradeFramework`（符号なし）と UA1（`NTK-RUNNER:upgradeFireAt` だけ）、UM-2 は `A/upgraded#upgradeFramework` と UA2（符号なし）。初めは UA1 を `NTK-STEP:legacyApp`、UA2 を `NTK-STEP:openScreen` と置いたが、15 の VM で半分が XCTest の起動で落ちる（dyld）と分かって直した（16.4）。UM-5 は UA1 の `NTK-STEP:upgradeStep` と `NTK-RUNNER:upgradeFireAt` ちょうど、UA2 は `runStopped`・`NTK-STOP:noResult` |
| Claude B | B | UC2b が `Open` の前にサンプルを背面にしないので「前面に来た」が何も示さない。1.x の段の文がテストの中に散り、`SupportRuleTests` の段の列と別物。`LegacyButton` の重複の確かめは死んだ枝 | 受けた。UC2b は `hostPresented` の後に Finder を前に出し、背面を確かめてから `Open`（5.4）。1.x の段は信頼する部分の静的な表 `LegacySteps`（`ua1`・`ub1`・`uc1`）に置き、テストと `SupportRuleTests` が同じ表を使う（5.1）。重複の確かめは消した |
| Claude C | C | 始まりの確かめが `.lastEvent` の後。`waitForHostValue`・クリックの時刻が 2 か所。`isLegacy` が既定の枝。`_ =`。注釈がテストとサンプルに重なる。名前。`realpath` が Foundation 経由。余裕が見えない | 受けた。`requireBeforeFire("the start")` を `.lastEvent` の前に置き、`waitForHostValue` と `lastClickTime(of:)` を `NotificationScreen` に移し、`isLegacy` を `switch` に、`_ =` を消し、注釈はサンプルの `NotificationSampleView` だけに、`hoverOnLegacyResult` に改名、`realpath(3)` にした。余裕は `NTK-TIMING upgradeMargin` の行で出し、VM の段が Mac の画面に出す（公開の語彙の外。5.1） |

### 16.2 決めたこと（設計から決めきれず、安全な方を採った）

- `usernotificationsd`（26）は要るときに起きるので、動いていなくても削除を止めない。動いていれば止まったことを確かめる。`usernoted` と `NotificationCenter` は動いていることを要件にする
- 残った印を `vm_clean` が戻せないときは、普段の型の実行でも止める（他人の状態を変えたまま測らない）
- `vm_finish` が登録の残りでフォルダーと印を残すのは、更新の型の実行だけ（`upgrade-log-start` があるとき）。普段の実行の終わりは変えない
- 余裕の行は Mac の画面の `NTK-VM` の行にだけ出し、`results.jsonl`・`upgrade.json`・`environment.json` の閉じた語彙には足さない
- 信頼する部分（`LegacySampleApp.swift`・`NotificationScreen.swift`）のハッシュとサンプルの profile の digest は、下のレビューの後に固定し直した

### 16.3 信頼する部分の差分のレビュー

信頼する部分の差分（`LegacySampleApp.swift`・`NotificationScreen.swift`・`UpgradeUITests.swift`・`SupportRuleTests.swift`・`NotificationEventUITests.swift`）を、Claude のサブエージェントが私の結論を渡さずに読んだ。**A は 0**。B1: 5.1・5.4 の文（UC2b の Finder、始まりの確かめ、余裕の行）を直す → 直した。B2: UC2b は Finder を前に出すのがバナーが出た後なので N23 より遅く、バナーの期限に近づきうる → 26 の回で見た（16.4）。C はどれも小さく、UC2 の注釈を直した。

### 16.4 VM の確かめ

直しの後の木（`a6d2623f` と、判定の直しの作業の木）で、錠を持って両 VM で流した。

| 回 | 15（`ntk-macos-15-new`、15.8.3） | 26（`ntk-macos-26`、26.6.2） |
|---|---|---|
| `--upgrade`（全組） | `20261205T192506Z-f52b19`: 27 件すべて通った（UC2b は `osOnly` で除外）。組 A・B・C とも PASS。通知の UI の立て直し 0、DB の作り直し 0 | `20261205T182846Z-4f31ae`: 27 件すべて通った（UC2 は `osOnly` で除外）。組 A・B・C とも PASS。立て直し 0、作り直し 0。UC2b（Finder を前に出してから `Open`）は通り、バナーの期限に当たらなかった（16.3 の B2） |
| `--feature Notification` | `20261205T195738Z-1fa635`: 69 件すべて通った。基準と比べて changed=0、removed=0（added=4 は更新のテストの `SupportRuleTests` の 4 件）。立て直し 3 | 1 回目 `20261205T183840Z-5b7ead`: N21・N22 が `NTK-STEP:notificationRoot`（知られた揺れ。バナーが 25 秒出ない）。VM を立ち上げ直して 2 回目 `20261205T190150Z-442ace`: 69 件すべて通った。changed=0、removed=0（added=4 は同じ）。立て直し 3 |

余裕（`fireAt −` 段の終わり、秒。各回 1 回の値）:

| 後半 | 置き換え | 始まり | 最後の発火前の段 |
|---|---|---|---|
| UA2（15 / 26） | 54.0 / 54.0 | 45.0 / 44.9 | 取り消し 38.8 / 38.0 |
| UB2（15 / 26） | 55.0 / 54.0 | 45.7 / 44.9 | 停止 40.9 / 39.5 |
| UC2（15）・UC2b（26） | 54.0 / 54.0 | 45.0 / 44.9 | 読み 40.4 / 39.8 |

どれも 15 章の UQ-7 の測り（A 約 40、B と C 約 45.5）と同じ幅で、15 秒の基準に余る。

変異（15、1 つの変異を使い捨ての写しで 1 回。判定は直した作業の木の `--judge-upgrade`）:

| 変異 | 回 | 判定 | 落ちた記録 |
|---|---|---|---|
| UM-1 | `20261205T193442Z-2940eb` | CAUGHT | `A/legacy#upgradeFramework`（符号なし）、UA1（`NTK-RUNNER:upgradeFireAt` だけ）、UA2 は `runStopped` |
| UM-2 | `20261205T193811Z-ef3226` | CAUGHT | `A/upgraded#upgradeFramework`、`A/upgraded#upgradeCopies`（置いた場所と実行のフォルダーの 2 つが登録）、UA2（符号なし） |
| UM-3 | `20261205T194417Z-d7ece2` | CAUGHT | `B/upgraded#upgradeCopies`（符号なし）だけ |
| UM-4 | `20261205T194835Z-363a76` | CAUGHT | UA2（`NTK-STEP:precondition`・`NTK-PRECONDITION:upgradeTiming`。置き換えの余裕 −15.0 秒） |
| UM-5 | `20261205T195319Z-97643d` | CAUGHT | UA1（`NTK-STEP:upgradeStep`・`NTK-RUNNER:upgradeFireAt` ちょうど）、UA2（`runStopped`・`NTK-STOP:noResult`） |

- **設計からのずれ（UM-1・UM-2）**: 7 章は、UX-4 の後に半分の中の守り（UG-5 の (3)、`menu.notification` の待ち）が 2 本目として落ちると見ていた。実際は、各半分の `.xctestrun` の写しが自分の半分の framework を探し先に持つ（UG-4）ので、取り違えたアプリは dyld が記号を見つけられず起動の前に止まる（15 の VM の診断の記録: UM-1 は `ShareManager` の 2.0.0 の記号、UM-2 は `DialogManager` の 1.x の記号）。XCTest の起動の失敗（`does not have a process ID`・`Failed to get launch progress`）は符号を持たないので、初めの厳しい判定（`legacyApp`・`openScreen`）では SURVIVED と出た。半分は確かに落ちていて、取り違えを示すのは UX-4 なので、判定を「段・前提・止まりの符号が無い失敗」（UA1 は `fireAt` を出せないので `NTK-RUNNER:upgradeFireAt` だけ）に直し、同じ記録で両方 CAUGHT を確かめた。後の段や前提での失敗、`runStopped`、通過は今も退ける（自己テスト）。UG-5 の (3) は framework も取り違えたときの守りとして残る
- 自己テスト: `test_mac_ui_runner` 295 件（skipped 8）、`test_mac_ui_runner_mutations` 7 件、`bash -n`、`audit-check`（42 suites、expired=False）がすべて通った
- 終わりに両 VM とも止め、`~/ntk/state` に `upgrade-active` の印が無く、`~/ntk/runs` が空であることを見た。15 の変異の回の失敗の結果の束は、書き留めた後に消した（ほかの実行の束には触れていない）。26 の 1 回目の Notification の回の束（N21・N22）は揺れの手がかりとして VM に残した
