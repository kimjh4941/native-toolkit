# 更新のテストの設計（macOS: 1.14.0 のサンプルから 2.0.0 へ）

- 日付: 2026-12-05
- 状態: **v2（範囲を決めた後。レビューの前）**。v1 は 4 つの組（A〜D）・14 の変異の下書きだった。2026-12-05 に利用者が「絞って作る」と決めた。v2 では組を A・B・C の 3 つ（7 件）にし、組 D は 1.15.0 では対象外にした（1 章）。変異は 5 つに絞り（7 章）、未決の問い Q-1〜Q-5 を決めた（13.1）。見積もりと段の順も直した（12 章。VM の前提のうち、やり方そのものを潰しうる UQ-4・UQ-6・UQ-7 を最初に測る）。ほかの UG-n は推奨の案のままで、別のモデルのレビュー（Codex と Claude のサブエージェント）を通してから決める
- 対象: DoD（`plans/2026-11-22-macos-c-abi-dod.md`）の「1.x（1.14.0 のサンプル）から 2.0.0 への更新のテストで、予約した通知・category・表示中の通知が壊れない（起動したコピーの道を記録している）」。UI テストの設計書（`designs/2026-11-23-macos-c-abi-ui-test-design.md`）の 1 章の「対象外」の行で、「1b の後に別に設計する。iOS の更新のテストの設計書と同じ扱い」とした
- 期待値の元: Swift の API の設計書（`designs/2026-11-30-macos-c-abi-swift-api-design.md`）の SW-23（1.x が OS に保存したものには何もしない。1.x の通知は取り消し・一覧で今と同じに扱い、クリックはホストの delegate が `didReceive` を持てばホスト、無ければライブラリのイベント。1.x が登録した category は残る）、SW-20（印の無い通知の userInfo）、SW-17・SW-18（delegate を入れる口と起動のきっかけ）。決定の文書の D-12 と 0g の作業の記録（`results/2026-11-29-macos-c-abi-stage0g-working-notes.md` の 16 行: サンプルのアプリの bundle id は、この更新のテストのために変えなかった）
- 手本: iOS の更新のテスト。設計書 `artifact/topics/ios-c-abi/designs/2026-11-21-ios-c-abi-upgrade-test-design.md`（`3b497665`、結果は `48189073` で 9 章に足した）、実装 `d6e7375a`（`scripts/test_ios_upgrade.sh`、`UpgradeUITests.swift`、`Support/LegacySampleApp.swift`、`ios_ui_runner.py` の `SCRIPT_ONLY_CLASSES`・`UPGRADE_STEPS`・`upgrade-judge`）、単体テスト `baa07dcb`（印の無い 1.x の要求が一覧にそのまま出て、`identifier` で取り消せる）
- 土台にするもの: UI テストの設計書 6.3（`scripts/test_mac.sh` と `scripts/mac_ui_runner.py`。VM の資格・受け渡し・同一性の束ね・判定・通知の UI の立て直し）、`scripts/ntk_vm_lock.py`（共用の VM の錠）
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

| 含む | 含まない（理由） |
|---|---|
| 15 の VM（`ntk-macos-15-new`、15.8.3）と 26 の VM（`ntk-macos-26`、26.6.2）での自動のテスト（UG-1） | この Mac（D-21 の見直しの後、UI テストはこの Mac で流さない。アプリの置き換え、通知の許可と記録の消去はどれも私物の通知センターに触れる） |
| 予約と表示中の通知の一覧・取り消し・削除、権限の残り（組 A。表示中の通知が壊れないことはここで見る） | **更新の前に 1.x が表示した通知を、更新の後に通知センターから押すこと**（v1 の組 D。1.15.0 では対象外: 通知センターの一覧を開いて押す口が無く（F-11）、VM で押せるか（v1 の UQ-9）を測っておらず、作る時間を取らない（2026-12-05、利用者の「絞って作る」）。応答の経路は組 B と同じ `didReceive` で、表示中の通知が一覧に出て消せることは組 A で見る。iOS の 1 章の同じ除外と同じ扱い。更新の前に配られた通知の記録から、置き換えた後のコピーが起きるかは確かめていないと DoD の記録に書く） |
| 止まった 2.0.0 に向けての 1.x の予約の発火と、バナーのクリックからのコールドスタート（組 B） | 1.14.0 より前（`MacLibrary` 1.3.0 は 1.10.0 から 1.14.0 まで同じ。1.0〜1.2 は対象外） |
| 前面の 2.0.0 での 1.x の予約の発火と、1.x の category のアクション（15 は返信、26 は `Open`。UG-9）（組 C） | C ABI と Unity（`unity-native-plugin` の側。1.x の `UnityMacPlugin` も通知は 1.x の `MacLibrary` で出すので、OS に残るものはこの文書と同じ。向こうには頼まない。13.1 の Q-4） |
| 起動したコピーの記録（登録されたコピーの数と、起きたプロセスの `notification.launchCopy`） | Dialog・Share・Clipboard（DoD は通知だけ。Clipboard の名前付きの貼り付け板は DoD の外） |
| | ホストの delegate が無いときの印の無い通知の扱い（サンプルはいつもホストの delegate を置く。F-5。その枝はルーターの単体テストが見る。UG-7、13.1 の Q-1） |
| | 一覧の userInfo（macOS の一覧の型は userInfo を持たない。F-6。iOS の U-8 に当たる単体テストは要らない） |
| | 1.x の category の `customDismissAction`（1.x のサンプルは持たない）。時刻・位置を変える操作（UG-6） |

## 2. 読んで確かめた事実

| ID | 事実 | 出どころ |
|---|---|---|
| F-1 | タグ `1.14.0` は軽いタグで、コミット `eaa20819`（2026-11-22 のマージ）を指す。その木の `MacLibrary` は `MARKETING_VERSION = 1.3.0`、framework の bundle id `mac.library.MacLibrary.MacLibrary`、Swift 5。今の木は 2.0.0 で、bundle id は 0g の後のもの（`…nativetoolkit.MacLibrary`。全文は 0g の記録の 13 行） | `git show 1.14.0:mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj` |
| F-2 | **サンプルのアプリの bundle id は 1.14.0 と今で同じ**（`test_mac.sh` の `SAMPLE_ID`、ランナーの `SAMPLE_BUNDLE_ID`）。0g が変えたのは framework だけ。サンプルの `MARKETING_VERSION` は両方 `1.0.0`、`CURRENT_PROJECT_VERSION` は両方 `1`（LaunchServices が版で見分けられない）。sandbox の entitlements と `ENABLE_HARDENED_RUNTIME` も同じ | 両方の木の `project.pbxproj` と `MacLibraryExample.entitlements`、0g の記録の 16 行 |
| F-3 | 1.14.0 のサンプルにはアクセシビリティの識別子が無い（0b の前）。ボタンは文字（`RequestPermission`、`ShowTimeInterval(10s)`、`ScheduleCalendar(+1m)` など）で、結果は 1 つの `Text` の `✅ \nResult: <本文>` / `❌ \nResult: <本文>`、番号は無い。メニューは `NavigationLink` のカード（題 `Notification Example`）。1.x の受け手は画面の `onAppear` で設定する | `git show 1.14.0:mac/MacLibraryExample/MacLibraryExample/NotificationSampleView.swift`・`ContentView.swift` |
| F-4 | 1.x と 2.0.0 のサンプルで、通知の id（`mac-sample-notification`、`mac-sample-scheduled`、`mac-sample-notification-<秒>`）、題と本文（`BannerAnchor` の 7 つと同じ）、副題 `MacLibraryExample`、category の id `mac-sample-category` とアクション（`open` は前面、`reply` は入力）が同じ。**違うのは返信の欄の placeholder だけ**（1.x は `Type message`、2.0.0 は `MacLibraryExample reply`）。1.x の userInfo は `source`・`id` で印が無い。`ScheduleCalendar(+1m)` は「今 + 1 分」を分で切る（秒 = 0）ので、秒 s で押すと 60 − s 秒後に出る | 同上と `Support/NotificationRules.swift` の `BannerAnchor` |
| F-5 | 2.0.0 のサンプルは `App.init` で自分の delegate（`SampleHostNotificationDelegate`）を先に置き、その後 `installDelegate()` を呼ぶ（MM-7）。SW-23 のとおり、**印の無い通知の `willPresent` と `didReceive` はホストの delegate に渡り**、`notification.hostPresented`（`#<n> notificationIds=…`）と `notification.hostEvent`（`#<n> notificationId=… actionId=…`）に出る。ライブラリのイベント（`notification.lastEvent`）は `#0` のまま。**ホストの記録は返信の文字を持たない**。iOS のサンプル（既定でホストの delegate なし。iOS の UB2 は `hostDelegate=off` と `path=hub` を見た）と違う | `MacLibraryExampleApp.swift`、`SampleHostNotificationDelegate.swift`、N25 |
| F-6 | 2.0.0 の `getScheduled`・`getDelivered` は印で絞らず、結果の型（`ScheduledNotification`・`ActiveNotification`）は userInfo を持たない。`NotificationRepositoryImpl` の通知センターは具体の `UNUserNotificationCenter` を返す provider で、一覧を偽の中心で単体テストする口が無い | `NotificationRepositoryImpl.swift` の 184〜213・323〜339 行 |
| F-7 | ルーターの単体テスト（`NotificationDelegateRouterTests`）が、前の delegate の振る舞い × 通知の種類（`legacy` を含む）の表で、印の無いものは前の delegate に、前が無ければライブラリに来ることを見ている。`LibraryNotificationEventSinkTests.aReplyReachesTheTextReceiver` は印の無い返信の文字を受け手に渡す | `MacLibraryTests/Notification/Delegate/` |
| F-8 | VM の道は ad-hoc の署名で組む（`vm_build`）。`vm_prepare` は今の実行のフォルダーの外の登録を外し（`vm_unregister_outside`）、DerivedData のサンプルの印を `expected-copy.txt` に書く。コールドスタートの NC1〜NC3 は、起きたプロセスの `notification.launchCopy`（`Bundle.main.bundlePath` の SHA-256 の先頭 12）をその印と照らす | `test_mac.sh`、`NotificationEventLog.swift` の `SampleLaunchCopy` |
| F-9 | VM で `xcodebuild test-without-building` 1 回の起動の手間は約 12 秒 | 0d の作業の記録の 183 行（見積もり） |
| F-10 | 26 の VM では、返信の N24・NC3 が `macDeferred` で基準から除かれている（`mac26-reply` が `unknown`）。メニューの項目の押下（`Open`）は 26 で確かめ済み（`MAC_VERIFIED_TARGETS`） | DoD の段階 0 の行、`mac_ui_runner.py` |
| F-11 | 通知センターの一覧から起こす NC4 は UI テストの設計書 5.9 の案のままで、`NotificationCenterUI` に一覧を開く口は無い（VM で `Reply` を選ぶと一覧の中で広がる扱いは N24 にある） | `Support/NotificationCenterUI.swift` |
| F-12 | VM の取り違えの確かめは、`kern.bootsessionuuid` の一致と `kern.boottime` の秒の 5 秒の幅（`vm_identity_check`）。VM の時計を動かすと `kern.boottime` が動き、この確かめが止める | `test_mac.sh` |
| F-13 | VM は `unity-native-plugin` と共用で、VM に触れる前から終わりまで `ntk_vm_lock.py` の 1 つの錠を持つ。通知の UI の立て直し（`vm_restart_notification_ui`）は、落ちた通知のテストの後と、組の前に行い、回数を `notificationUIRestarts` に記録する | `test_mac.sh` の `vm_lock_take`・`vm_ui`・`run_vm` |
| F-14 | 1.14.0 のリリースの `dist/1.14.0/mac/` に 1.3.0 の `mac-native-toolkit-1.3.0.xcframework` がある（UQ-1 が通らないときの逃げ道） | `ls dist/1.14.0/mac` |

## 3. この文書での「更新」

- **同じアプリ**: アプリの bundle id が同じなので、OS（`usernoted`、LaunchServices、sandbox のコンテナー）から見て 1.x と 2.0.0 は同じアプリである（F-2）。予約・表示中の通知・category・通知の権限は framework でなく、アプリ（main bundle）の bundle id に結びつく。だから 0g の framework の bundle id の変更は、OS に残ったものの持ち主を変えない。アプリの bundle id が変われば OS には別のアプリで、何も引き継がれない（移行ガイドに書く。11 章）
- **置き換え**: macOS には「入れる」操作が無く、アプリは置き場所にある束である。利用者の更新は「古い `.app` を消し、新しいものを同じ場所に置く」（Finder の置き換え）なので、テストもそれを写す: 実行のフォルダーの中の決まった場所（`<実行のフォルダー>/install/MacLibraryExample.app`。以下「置いた場所」）に 1.x を置き、前半の後に消して 2.0.0 を同じ場所に置く（UG-3）
- **起動したコピー**: 通知から起こすアプリは LaunchServices が bundle id から選ぶ。同じ bundle id のコピーが 2 つ以上登録されていると、どれが起きるか決まらない（版も同じ。F-2）。そこで、各半分の前に「サンプルの bundle id で登録されたコピーが、置いた場所のちょうど 1 つ」であることを確かめ（UX-5）、組 B で起きたプロセスの `notification.launchCopy` が置いた場所の印と同じことを確かめる。この 2 つと、置いた場所の種類（実行のフォルダーからの相対の道）を結果に記録する。これを DoD の「起動したコピーの道を記録している」に当てる

## 4. 決めること

範囲に当たる UG-7・UG-8・UG-14・UG-16 は、2026-12-05 の利用者の決め（13.1）で**決めた**。ほかは推奨の案で、レビューの後に決める。

| ID | 決めること | 案 | 推奨・決め | 理由 |
|---|---|---|---|---|
| UG-1 | 流す環境 | A: 15 と 26 の両方の VM。B: 15 の VM だけ | **A**（推奨） | 通知センターの木と返信の扱いが 15 と 26 で違う（F-10、`OS_ONLY_TESTS`）。1 回は約 22 分（12 章）。この Mac では流さない（ランナーが `--where mac` を拒む） |
| UG-2 | 1.x のサンプルの組み方 | A: この Mac で `git archive <固定のコミット> mac` を作り、`ssh` で VM の `<実行のフォルダー>/legacy/` に流し、VM の Xcode で組む（`xcodebuild build`、ad-hoc、Debug）。B: この Mac に `git worktree` を作り、この Mac で build だけして束を渡す。C: この Mac の `git worktree` のソースを渡す | **A**（推奨） | 2.0.0 と同じ Xcode・同じ署名の形で組める。ワークツリーを作らないので片付けが要らない。この Mac では何も起動しない。タグが動いていないことは UX-1 で照らす（コミットを `mac_ui_runner.py` に固定する）。組めなければ F-14 の dist の 1.3.0 で 1.x のサンプルを組む（UQ-1） |
| UG-3 | 「上から入れる」の形 | A: 置いた場所で置き換える（`rm -rf` → `ditto` → `lsregister -f`）。組み立ての置き場（DerivedData）の 2 つのサンプルの登録は外し、登録がちょうど 1 つであることを各半分の前に確かめる。B: 前半は 1.x の、後半は 2.0.0 の DerivedData の束をそれぞれ起動する。C: `/Applications` に置く | **A**（推奨） | B は場所が違う 2 つのコピーで、LaunchServices には「更新」にならない（3 章）。C は実行のフォルダーの外に残りうる。A は実行のフォルダーの中なので `vm_finish` で消え、前の実行の残りは `vm_clean` と `vm_unregister_outside` が外す |
| UG-4 | 半分ごとの起動の口 | A: 両方の半分で `.xctestrun` の写し（元と同じフォルダー）を使う。UI テストの target の `UITargetAppPath` と `DependentProductPaths` の中のアプリの道を置いた場所に、`UITargetAppEnvironmentVariables` の framework の探し先（`DYLD_FRAMEWORK_PATH`・`DYLD_LIBRARY_PATH`・`__XPC_DYLD_FRAMEWORK_PATH`・`__XPC_DYLD_LIBRARY_PATH`・`__XCODE_BUILT_PRODUCTS_DIR_PATHS`。名前は UQ-2 で実物から取る）を、その半分の組み立ての置き場に替える。B: 探し先の鍵を消し、束の中の framework だけを読ませる | **A**（推奨） | iOS の C-1（探し先を替えないと、1.x のアプリが今の組み立ての 2.0.0 の framework を読んだ）。A は普段の実行と同じ形の環境を保つ。Hardened Runtime で `DYLD_*` が効くかは UQ-3 で見るが、A ならどちらでも 1.x は 1.x を読む |
| UG-5 | 入った版の確かめ | 次の 4 つをすべて行う: (1) スクリプトが 2 つの写しを読み、替えた鍵が置いた場所とその半分の置き場だけを指し、ほかの鍵が元と同じであること（UX-3）。(2) 各半分の直前に、置いた束の中の `MacLibrary.framework` の `CFBundleIdentifier` と `CFBundleShortVersionString`（前半は `mac.library.MacLibrary.MacLibrary` と `1.3.0`、後半は 0g の後の id と `2.0.0`）（UX-4）。(3) 前半のテストが、1.x の画面で `notification.`・`menu.` で始まる識別子が 0 個であること（iOS の K-1）。(4) 振る舞い: 1.x が出した通知が 2.0.0 で印の無いもの（ホストの delegate に渡る）として扱われること自体が、1.x の framework が出したことを示す | **4 つとも**（推奨） | 差し替えが効かずに 2.0.0 → 2.0.0 になると全部が通ってしまう（iOS U-4）。(2) は束の中を見るだけで、実際に読んだものは (1) と (4) で守る（2.0.0 の framework を読んでいれば通知に印が付き、`lastEvent` に出て B・C が落ちる） |
| UG-6 | 発火のさせ方 | A: 1.x の `ScheduleCalendar(+1m)` を、時計の秒が 1〜4 の間に押す（発火は 56〜59 秒後。F-4）。後半の待ちは後半の始まりからの期限で決める。B: VM の時計を進める。C: 1.x の 10 秒の予約 | **A**（推奨） | B は F-12 の同一性の確かめが止め、署名・TLS の時刻にも効く。C は置き換えの前に発火する。iOS は位置の条件で発火の時刻をスクリプトが決めたが、macOS の VM には位置を動かす口が無く、1.x のサンプルに位置のボタンも無い。A の余裕: 押してから後半が一覧を読めるまで 25〜40 秒の見込み（F-9 と 8 章の手順）で、UQ-7 で最初に測る。後半が発火に間に合わなかったと分かったとき（予約が無く、表示中にある）は `NTK-PRECONDITION:upgradeTiming` で止め、製品の失敗と分ける（`coldStartTiming` と同じ扱い。PASS ではない） |
| UG-7 | 印の無い通知の行き先（どの枝を UI で見るか） | A: サンプルを変えない。1.x の通知はホストの delegate に渡る枝（F-5）を見る。ホストが無い枝（ライブラリのイベント）は F-7 の単体テストに任せる。B: サンプルに「ホストの delegate を置かない」切り替えを足し、組 B をホストなしで流す | **A（決めた。2026-12-05、Q-1）** | サンプルとライブラリを変えずに済む。A でも、印の無い通知を見分けて前の delegate に渡すのはライブラリ（ルーター）の仕事で、それが更新を越えて働くことを UI で見る。Unity の形（ホストの delegate なし）の枝はルーターの単体テストに残す |
| UG-8 | 更新の前に表示された通知を押すか | A: VM で通知センターの一覧を開き、サンプルの項目を押す（v1 の組 D）。B: 通知の形を「通知パネル」にして画面に残す。C: iOS と同じく対象外にする | **C（決めた。2026-12-05、Q-2）** | 1.15.0 では、一覧を押す口を作る時間を取らず、押せるかも測っていない。理由は 1 章の表 |
| UG-9 | 26 の組 C の操作 | 15 は `Reply` で返信（UC2）、26 は `Open`（UC2b） | **そのとおり**（推奨） | 26 の返信は N24・NC3 と同じく保留のまま（F-10）。`mac26-reply` が解けたら 26 にも UC2 を足す。category が 1.x のものであることは、どちらでも `Options` のメニューの項目で見る |
| UG-10 | 組の分け方と始めの状態 | 3 つの組（A〜C）。組ごとに VM の中で始めの状態に戻す（サンプルを止め、置いた束を消し、サンプルの通知の記録・予約・category と通知の設定の項目を消し、`NotificationCenter` と `usernoted` を立て直す。消し方は UQ-6 で決める）。始めの状態は、前半の最初の読み（`notDetermined`、予約 0、表示 0）と、組 C の対照（category の無い通知に `Options` が無い）で確かめる | **そのとおり**（推奨） | 1.x のサンプルは予約の id が 1 つで、ボタンは互いに置き換える（iOS の U-6）。普段の実行で 2.0.0 のサンプルが同じ id の category（placeholder が違う）を登録しているので、消さないと組 C が 1.x の category を見たと言えない。**前半と後半の間には立て直しも片付けもしない**（「更新を越えて残る」と「`usernoted` の立て直しを越えて残る」を混ぜない）。前半が落ちたら、その組の後半は流さず FAIL |
| UG-11 | スクリプトの形 | A: `scripts/test_mac.sh` に `--upgrade` の型を足す（`--capi`・`--capi-ui` と同じ並び）。B: 別の `scripts/test_mac_upgrade.sh`（UI テストの設計書 1 章の名前）。C: A に薄い入口 `test_mac_upgrade.sh` を足す | **A**（推奨） | 資格・錠・受け渡し・同一性・`capped_group`・記録・要約をそのまま使える。VM に渡して照らすランナーのファイルは `RUNNER_FILES` の 3 つで、別のスクリプトを足すと受け渡しとハッシュの照合も増える。C は名前が 2 つになるだけ。A にしたら UI テストの設計書 1 章の名前を `test_mac.sh --upgrade` に直す |
| UG-12 | ランナーへの組み込み | 新しいクラス `UpgradeUITests` を今の UI テストの target に足す。表 `SCRIPT_ONLY_CLASSES = (("UpgradeUITests", "Notification"),)` を設け、`check_enumeration` の既知のクラスに含め、`select_tests` は除外の理由 `scriptOnly`（`EXCLUSION_REASONS` に足す）で除く（VM でも）。宣言はすべて `notification`・`ncsettings`、UB2 は `coldstart` も。`CLASS_MINIMUMS` に `{"notification", "ncsettings"}`。区分（3.3 の 10 個）は足さない。テストは環境変数 `NTK_UPGRADE_STEP` が自分の段の名前のときだけ動き、それ以外は `XCTSkip`（iOS の U-10）。`test_mac.sh` の先頭で消す変数の表に `NTK_UPGRADE_STEP`・`NTK_UPGRADE_INSTALLED_AT` を足す（`TEST_RUNNER_*` は今も消している）。普段の `vm_ui` はこの 2 つを渡さない | **そのとおり**（推奨） | iOS の U-7・U-10 と同じ重ね方。区分を足すと、10 個の印の型・`TEST_RUNNER_NTK_ALLOW`・基準の `allowed` がすべて変わる。普段の計画では除外の理由が一覧と要約に出る |
| UG-13 | 計画と判定 | 組の段を `invocations`（段 `upgrade`）にした計画を作り、`only-testing`・`record`・`accept`・`summary` を使い回す。スクリプトの確かめ（UX-n）は `MacLibraryExampleUITests#upgrade<名前>-<組>` の記録（今の `#privacyRestore` と同じ形）にする。基準は取らない（`--upgrade` と `--baseline` を一緒に渡すと止まる） | **そのとおり**（推奨） | 判定を新しく作らず、`record_invocation` の確かめ（ちょうど 1 件・名前の一致・`Passed`・終了コード 0・時間切れなし・宛先）をそのまま当てる（iOS の `upgrade-judge` に当たる）。全部の記録が `passed` で初めて PASS |
| UG-14 | 普段の基準への影響 | A: 次に要る全件の回まで待つ。B: 更新のテストのクラスを入れた後の最後の全件の回で、両 VM の普段の基準を取り直す | **B（決めた。2026-12-05、Q-3）** | 普段の計画で `UpgradeUITests` の 7 件が `scriptOnly` で除かれ、前の基準との比べで「除外の追加」の差になる（6.3: 失敗には数えない）。最後の全件の回（12 章の段 9）でこの差を認め、両 VM の基準を取り直す |
| UG-15 | 信頼する部分 | 新しい `Support/LegacySampleApp.swift`（1.x の画面を文字で押す口、結果の `Text` を読む口、2.0.0 の識別子を数える口、段の門 `UpgradeStep`、秒の窓 1〜4）。`Support/NotificationCenterUI.swift`（返信の欄の placeholder を引数にする。既定は今の `MacLibraryExample reply`）。`Support/SystemLabels.swift`（1.x の placeholder `Type message`）。`Support/StepCode.swift`（`legacyApp`・`legacyResult`・`upgradeStep`・`upgradeTiming`）。`TRUSTED_FILES` に足し、ハッシュは**実装のレビューの後**に取り直す | **そのとおり**（推奨） | `XCUIApplication` と `typeKey` などの危ない名前は信頼する部分の中だけ（6.1）。返信の欄の placeholder は、見える版では 1.x の category の印になる（15.8.3 の木では空。F-4、`replyField`）。組 D を外したので、一覧を開く口は作らない |
| UG-16 | コールドスタートの形（組 B） | A: NC1 の形（後半はまず 2.0.0 を起動して確かめ、`terminateForColdStart` で止めてから押し、`adoptWokenProcess` で受ける）。B: 後半は起動せずに待ち、通知で 2.0.0 が初めて起きる | **A（決めた。2026-12-05、Q-5。B は足さない）** | 今の口と同じ形で、起動していないアプリを XCUITest が追えるかという新しい前提を持ち込まない |
| UG-17 | やり直し | 自動のやり直しはしない。落ちた半分の後は、次の組の前に通知の UI を立て直し（回数を記録）、残りの組は流す。`--group <A\|B\|C>` で 1 つの組だけ流せる（調べるためと変異のため） | **そのとおり**（推奨） | バナーが出ない揺れ（0d の 6b）を隠さない。**DoD の記録は、各 VM で 3 つの組を 1 回の実行で通したもの**にする（`--group` の回をつないだものは使わない） |
| UG-18 | 終わりの片付け | 組の始めと同じ戻し（UG-10）を行い、置いた束の登録を外して消し、`vm_finish` を呼ぶ。サンプルの通知の許可は `notDetermined` で残る（次の普段の実行は権限の段で許可する）。戻せなかったら `#upgradeRestore` を失敗にする | **そのとおり**（推奨） | 1.x の category（同じ id）や許可を残すと、次の普段の実行の前提が変わる |

## 5. 組と手順

### 5.1 共通

- 各組は前半（1.x。`LegacySampleApp`）と後半（2.0.0。今の `SampleApp`・`NotificationScreen`・`NotificationCenterUI`）の 2 つのテスト。前半の後に、スクリプトが置いた場所の束を 2.0.0 に置き換える（UG-3）
- **どちらの半分でも `NotificationCleanup` を呼ばない**（1.x の残りを消すので）。後半は権限を直さず、`AuthorizationStatus` が `authorized` であることを要件にする（権限も 1.x が OS に残したものの 1 つ。iOS の K-8）
- 1.x の結果の行は番号が無い（F-3）ので、`LegacySampleApp` は「期待した全文になるまで 0.5 秒ごとに最長 10 秒読む」。**同じ文が続く段は置かない**（`SupportRuleTests` で段の列を照らす。iOS の K-12）。反映を待つ押し直し（前の文から変わるのを待つ）は、文が変わったことで新しい結果と分かる
- 1.x の問い合わせの答えは NP1 と同じ口（`answerPermissionPrompt`、`NCSettingsToken`）
- 後半の待ちの期限は**後半のテストの始まりから**数える（発火は前半で押した 56〜59 秒後で、後半の始まりはその後）: 根の待ち 75 秒、「出ない」の確かめ 65 秒
- 後半は、根が出た時刻が `NTK_UPGRADE_INSTALLED_AT`（スクリプトが置き換えを終えた時刻。エポック秒）より後であることを確かめる（B・C）。予約が置き換えの後に発火したことを、時刻の作りだけでなく記録で示す
- 2.0.0 の画面では、ホストの記録（`notification.hostEvent`・`notification.hostPresented`）とライブラリのイベント（`notification.lastEvent`・`notification.lastEventLaunch`）を、N25 の口（`expectDelivered(librarySequence:hostEvent:hostPresented:at:)`・`expectNoFurtherDelivery`）で読む
- 1.x の通知のバナーの label は 2.0.0 と同じ形（`MacLibraryExample, <題>, MacLibraryExample, <本文>`。F-4）なので、根の錨は今の `BannerAnchor` をそのまま使う

### 5.2 組 A: 予約と表示中の通知の一覧・取り消し・削除と権限

| 段 | テスト | 手順 | 確かめること |
|---|---|---|---|
| 前半 | `testUA1_legacySchedulesAndShows` | 1.x を起動 → カード `Notification Example` → AuthorizationStatus → GetScheduled → GetDelivered → RequestPermission → 問い合わせで `Allow` → ShowTimeInterval(10s) → 根（`10s Notification`）を押してから 25 秒まで待つ → 根が消えるのを待つ → GetDelivered → 秒の窓（1〜4）→ ScheduleCalendar(+1m) → GetScheduled | 2.0.0 の識別子が 0 個。始めの状態 `[authorizationStatus] notDetermined`、`[getScheduled] count=0, ids=[]`、`[getDelivered] count=0, ids=[]`。`[requestPermission] granted`。`[getDelivered] count=1, ids=[mac-sample-notification]`。`[scheduleCalendar] success`。`[getScheduled] count=1, ids=[mac-sample-scheduled]` |
| 後半 | `testUA2_upgradedListsCancelsAndRemoves` | 2.0.0 を起動 → `menu.notification` → 状態の行 → AuthorizationStatus → GetScheduled → GetDelivered → CancelScheduledById → GetScheduled（反映を待つ。U-6）→ RemoveDeliveredById → GetDelivered（反映を待つ）→ 後半の始まりから 65 秒まで `Scheduled Calendar` の根が出ない | `notification.setup` が `installDelegate=installed events=added`。`authorized`。予約が `count=1, ids=[mac-sample-scheduled]`（無く、表示中にあれば `NTK-PRECONDITION:upgradeTiming`。どちらにも無ければ失敗）。表示中が `count=1, ids=[mac-sample-notification]`。取り消しと削除の後 `count=0, ids=[]`（SW-23）。取り消した 1.x の予約が発火しない。`hostEvent`・`hostPresented` が `-`、`lastEvent` が `#0 kind=none …` |

### 5.3 組 B: 止まった 2.0.0 に向けての発火とバナーのクリック

| 段 | テスト | 手順 | 確かめること |
|---|---|---|---|
| 前半 | `testUB1_legacySchedulesForTheUpgrade` | 1.x を起動 → 始めの状態の 3 つの読み → RequestPermission → `Allow` → 秒の窓（1〜4）→ ScheduleCalendar(+1m) → GetScheduled | 2.0.0 の識別子が 0 個。始めの状態。予約が `count=1, ids=[mac-sample-scheduled]` |
| 後半 | `testUB2_upgradedLaunchesFromTheLegacyBanner` | 2.0.0 を起動 → `menu.notification` → `notification.launchCopy` を読んで V1 とする → GetScheduled → `terminateForColdStart` → 根（`Scheduled Calendar`）を後半の始まりから 75 秒まで待つ → 1 秒 → 本文をクリック（止まっている）→ `adoptWokenProcess` → `menu.notification` → 読む | V1 が `NTK_EXPECTED_COPY`（置いた場所の印）と同じ。予約に 1.x のもの（無ければ `upgradeTiming`）。根が出たのは止めた後で、`INSTALLED_AT` の後（止める前に出たら `upgradeTiming`）。起きたプロセスの `launchCopy` が V1（**置いた場所のコピーが起きた**）。`hostEvent` が `#1 notificationId=mac-sample-scheduled actionId=com.apple.UNNotificationDefaultActionIdentifier`。`lastEvent` が `#0`、`lastEventLaunch` が `-`、`hostPresented` が `-`（止まっている間に出たので `willPresent` は来ない）。`setup` の行。2 秒待っても増えない |

### 5.4 組 C: 前面での発火と 1.x の category

| 段 | テスト | 手順 | 確かめること |
|---|---|---|---|
| 前半 | `testUC1_legacyRegistersTheCategoryAndSchedules` | 1.x を起動 → 始めの状態の 3 つの読み → `Allow` → **対照**: ShowImmediate → 根（`Immediate Notification`）→ hover → `Options` が 2 秒出ない → 根が消えるのを待つ → RemoveAllDelivered → RegisterCategory → ShowTimeInterval(10s) → 根 → hover → `Options` → 開いたメニューに `Open` と `Reply` がちょうど 1 つずつ（押さない。`checkMenuItemWithoutPressing`）→ Escape → 根が消えるのを待つ → RemoveAllDelivered → 秒の窓（1〜4）→ ScheduleCalendar(+1m) → GetScheduled | 2.0.0 の識別子が 0 個。**始めに category が無い**（普段の実行で 2.0.0 が登録した同じ id の category が消えている。UG-10）。1.x の時点で category が効く。`[registerCategory] Registered. …`。予約が 1 つ |
| 後半（15） | `testUC2_upgradedRepliesThroughTheLegacyCategory` | 2.0.0 を起動（前面のまま）→ 状態の行 → AuthorizationStatus → GetScheduled → 根（`Scheduled Calendar`）を後半の始まりから 75 秒まで待つ → `hostPresented` を読む → `Options` → `Open`・`Reply` がちょうど 1 つずつ → `Reply` → 根の中の `TextView`（placeholder が見えるなら `Type message`）に `upgraded` → Return → サンプルを `activate` → 読む | 前面でバナーが出る（ホストの delegate が `[.banner, .list]` を返す）。`hostPresented` が `#1 notificationIds=mac-sample-scheduled`。メニューは 1.x の category（2.0.0 のサンプルはこの流れで category を登録しない。placeholder が見える版では 1.x の文でも区別する）。`hostEvent` が `#1 notificationId=mac-sample-scheduled actionId=reply`。`lastEvent` が `#0`。2 秒待っても増えない。**返信の文字はホストの記録に出ないので見ない**（F-5。UG-7） |
| 後半（26） | `testUC2b_upgradedOpensThroughTheLegacyCategory` | UC2 と同じで、`Reply` の代わりに `Open` | `hostEvent` が `#1 notificationId=mac-sample-scheduled actionId=open`。サンプルが前面にある（`open` は前面のアクション）。ほかは UC2 と同じ |

### 5.5 テストとスクリプトの確かめの一覧

| ID | メソッド / 確かめ | 組 | 半分 | 宣言 | 流す VM |
|---|---|---|---|---|---|
| UA1 | `testUA1_legacySchedulesAndShows` | A | 1.x | `notification`、`ncsettings` | 15・26 |
| UA2 | `testUA2_upgradedListsCancelsAndRemoves` | A | 2.0.0 | `notification`、`ncsettings` | 15・26 |
| UB1 | `testUB1_legacySchedulesForTheUpgrade` | B | 1.x | `notification`、`ncsettings` | 15・26 |
| UB2 | `testUB2_upgradedLaunchesFromTheLegacyBanner` | B | 2.0.0 | `notification`、`ncsettings`、`coldstart` | 15・26 |
| UC1 | `testUC1_legacyRegistersTheCategoryAndSchedules` | C | 1.x | `notification`、`ncsettings` | 15・26 |
| UC2 | `testUC2_upgradedRepliesThroughTheLegacyCategory` | C | 2.0.0 | `notification`、`ncsettings` | 15 |
| UC2b | `testUC2b_upgradedOpensThroughTheLegacyCategory` | C | 2.0.0 | `notification`、`ncsettings` | 26 |
| UX-1 | タグ `1.14.0` が固定したコミット `eaa20819…` を指す（この Mac、読むだけ） | 全体 | - | - | - |
| UX-2 | VM に渡した 1.x のソースの木のハッシュが、固定したコミットの `mac/` と同じ | 全体 | - | - | 15・26 |
| UX-3 | 2 つの `.xctestrun` の写しの鍵（UG-5 の (1)） | 全体 | - | - | 15・26 |
| UX-4 | 置いた束の framework の id と版（UG-5 の (2)） | 各組 | 各半分の前 | - | 15・26 |
| UX-5 | サンプルの bundle id で登録されたコピーが置いた場所のちょうど 1 つ（3 章） | 各組 | 各半分の前 | - | 15・26 |
| UX-6 | 始めの状態に戻した（通知の設定の項目と記録が無い） | 各組 | 前半の前 | - | 15・26 |
| UX-7 | 終わりに戻した（UG-18） | 全体 | - | - | 15・26 |

列挙は 7 件で、1 つの VM で流すのは 6 件。段の表（ランナーの `UPGRADE_STEPS`）は VM ごとに持つ: 15 は `UA1 UA2 UB1 UB2 UC1 UC2`、26 は UC2 の代わりに UC2b。列挙の 7 件と宣言の表と段の表の一致を `upgrade-check` で照らす。

## 6. 判定と失敗の見分け

**判定**: 各半分について、`record_invocation` の確かめ（`xcodebuild` が期限の内に終わり終了コード 0、結果がちょうど 1 件で名指しと完全に一致して `Passed`、宛先が VM、`summary_problems` が空）と、その半分の前後の UX がすべて通ったときだけ `passed`。skip、0 件、2 件以上、別の名前はどれも失敗（iOS の 4 章と同じ）。`NTK-PRECONDITION:upgradeTiming` は失敗に数える。実行の全体は、選んだ組のすべての記録と UX-1〜UX-3・UX-7 が `passed` のときだけ PASS。

| 起きたこと | 結果 |
|---|---|
| 後半だけを流した、または前半と後半の間で通知の状態を消した | 組 A は許可（`authorized` でない）と一覧で、B・C は予約の確かめで失敗（skip にはしない） |
| 差し替えが効かず前半にも 2.0.0 が入った | UA1 などの 2.0.0 の識別子の確かめ、UX-3・UX-4 で失敗（UM-1） |
| 置き換えが効かず後半も 1.x のまま | UX-4（2.0.0 の前）と、後半の `menu.notification` の待ちで失敗（UM-2） |
| 前半の 1.x のアプリが 2.0.0 の framework を読んだ（探し先の替え忘れ） | UX-3。すり抜けても、通知に印が付き `lastEvent` に出るので B・C が失敗 |
| 環境変数が届かない（綴りの誤りなど） | 半分が skip になり、判定が失敗にする（UM-5） |
| 2.0.0 の一覧が 1.x の予約・表示中の通知を出さない、取り消せない、消せない | 組 A（予約は B・C の最初の確かめでも） |
| 2.0.0 が印の無い通知の応答を捨てる、ホストに渡さない | 組 B・C |
| 2.0.0 が前面で印の無い通知を出さない（`willPresent` を渡さない） | 組 C |
| 1.x の category が消えた | 組 C（1.x の時点で効いたことは前半で確かめてある） |
| 権限が消えた | 組 A の後半 |
| 置いた場所でないコピーが登録されている、起きた | UX-5 で後半の前に止まる。すり抜けても UB2 の `launchCopy` で失敗（UM-3） |
| 後半が発火に間に合わなかった（VM が遅い） | `NTK-PRECONDITION:upgradeTiming` で失敗（製品の失敗と分けて数えるが、PASS ではない。UM-4） |
| バナーが出なかった（通知の UI の揺れ） | その半分が `NTK-STEP:notificationRoot` で失敗。次の組の前に通知の UI を立て直し、回数を記録（UG-17） |

## 7. 壊して確かめること（変異）

範囲を絞ったので（2026-12-05）、**壊れた更新を PASS にしてしまう道**を塞ぐ 5 つだけを確かめる。使い捨ての写しで入れ、`--group` で 1 つの組を 15 の VM で流し、落ちることを見る（common.md の「検査の書き方」）。壊すのは VM の中か写しだけで、終わったら戻し、`git status` が空であることを確かめる。

| ID | 壊し方 | 落ちるはずの所 | 選んだ理由 |
|---|---|---|---|
| UM-1 | 前半にも 2.0.0 を置く（差し替えをしない） | 組 A: UA1 の 2.0.0 の識別子の確かめと UX-4 | 2.0.0 → 2.0.0 になると、ほかの確かめが全部通ってしまう（iOS の UM3 と同じ、いちばん危ない取り違え） |
| UM-2 | 後半の前の置き換えを飛ばす（後半も 1.x のアプリ） | 組 A: 後半の前の UX-4 と、UA2 の `menu.notification` の待ち | 「後半が 1.x を動かした」まま一覧などが通ると、更新を見ていないのに PASS になる |
| UM-3 | 置いた場所の外に 2.0.0 のコピー（DerivedData）を登録したまま残す | 組 B: 後半の前の UX-5 | 起動したコピーの取り違え（DoD の括弧）。LaunchServices がどちらを選ぶかは決まらない（F-2）ので、UB2 の `launchCopy` だけでは確実に落ちない。UX-5 が止めることを見る |
| UM-4 | 前半と後半の間に 70 秒の待ちを挟む（発火に間に合わない形） | 組 A: UA2 が `NTK-PRECONDITION:upgradeTiming` を出し、実行が FAIL になる | 時間の前提が崩れたのを PASS や skip に数えないこと |
| UM-5 | `NTK_UPGRADE_STEP` を渡さない（段の門で半分が skip する） | 組 A: 判定が skip を失敗にする | 半分が流れていないのに PASS にしないこと。段の門そのものも見る |

加えて、ランナーの自己テスト（VM は使わない）で次を確かめる: 判定が「`Passed` 1 件でも終了コードが 0 以外」「skip 1 件」「0 件」「2 件」「別の名前」「宛先が違う」「時間切れ」「UX の記録が 1 つ失敗」「`upgradeTiming`」をそれぞれ失敗にすること。`.xctestrun` の写し（UX-3）が探し先の替え忘れを問題として返すこと。登録のコピーの数え方（UX-5）が置いた場所の外のコピーを数えること。

**v1 から外した変異**（理由）: 2.0.0 のライブラリの振る舞いを壊すもの（一覧が印で絞る、取り消し・削除が印の無いものを無視する、ルーターが応答を捨てる・`willPresent` に `[]` を返す、サンプルが category を消す、戻しが category を消さない）。どれも「壊れた更新を PASS にする道」でなく「テストがライブラリの退行を捕まえるか」の確かめで、印の無い通知の扱いはルーターと一覧の単体テストと、各組の期待値（全文で比べる）が受け持つ。1 つ約 13 分の VM の時間がかかるので、1.15.0 では流さない。

## 8. 流し方

`scripts/test_mac.sh --where vm|vm26 --upgrade [--vm <名前>] [--group A|B|C] [--keep-vm-run]`。`--feature`・`--skip-unit`・`--baseline`・`--qualification`・`--name-each-test`・`--capi`・`--capi-ui` と一緒に渡すと止まる。`--where mac` では止まる。単体テストは流さない（普段の実行が受け持つ）。

**この Mac**（何も起動しない。git・tar・ssh と、ランナーの純粋な関数だけ）:

1. 選び方の確かめ。共用の VM の錠を取る（`vm_lock_take`。取れなければ持ち主を出して止まる）
2. UX-1。閉じた形のソースの規則（`check-sources`）、信頼する部分のハッシュ、宣言の表の照合
3. 資格の確かめ（`vm_qualify`）と同一性の束ね。今の `mac/` とランナーを渡し（`vm_push`）、`git archive <固定のコミット> mac` を `<実行のフォルダー>/legacy/` に渡す。両方の木のハッシュを記録する（UX-2）
4. 以下の VM の段を `vm_op` で呼び、結果の行を `accept` する。終わりに `summary`（基準なし）を出し、公開してよい値だけを `mac/MacLibraryExample/build/test_mac/<実行の ID>-upgrade-<where>/` に置く（3.4 の一覧。テストのキー、結果、段の符号、秒、コピーの数・印・置き場所の種類、framework の id と版、立て直しの回数）
5. `EXIT` の trap（今の `on_exit`）: VM の `upgrade-restore` と `finish`、錠を放す

**VM**（`--in-vm`。今の前置きの事実の確かめの後）:

1. `clean`・`build`（今のまま）と、新しい `upgrade-legacy-build`（`legacy/mac` で `xcodebuild build -workspace MacWorkspace.xcworkspace -scheme MacLibraryExample -configuration Debug -destination platform=macOS,arch=arm64 -derivedDataPath <実行のフォルダー>/dd-legacy`、ad-hoc の 4 つの指定。`capped_group` の 40 分）
2. `enumerate`・`check-build`（今のまま。列挙に 7 件が入る）と、新しい `upgrade-check`（段の表・宣言・列挙の照合）
3. `prepare`（今のまま: `dndMirrored`、ほかのアプリの記録を消す、通知の UI の立て直し、外のコピーの登録を外す）と、新しい `upgrade-xctestrun`（2 つの写しを作り UX-3。DerivedData の 2 つのサンプルの登録を外す）
4. 組ごとに 1 回の `upgrade-group <組>`（組の途中でこの Mac に戻らない。`ssh` の往復が発火の余裕を食わないように）:
   1. 始めの状態に戻す → UX-6
   2. 1.x を置いた場所に置く（`ditto`、`lsregister -f`）→ UX-4（1.x）、UX-5
   3. 前半: 1.x の写しの `.xctestrun`、`-only-testing` でその 1 つ、`TEST_RUNNER_NTK_HOST=vm`・`TEST_RUNNER_NTK_ALLOW`（今の 10 個）・`TEST_RUNNER_NTK_EXPECTED_COPY`（置いた場所の印）・`TEST_RUNNER_NTK_UPGRADE_STEP=<段>`。`capped_group` の 15 分 → `record`。落ちたら後半を流さず、次の組の前に通知の UI を立て直す
   4. サンプルを止める（`vm_stop_sample`）→ 置いた束を消し、2.0.0 を同じ場所に置く（`ditto`、`lsregister -f`）→ 終えた時刻を記録 → UX-4（2.0.0）、UX-5
   5. 後半: 2.0.0 の写しの `.xctestrun`、同じ変数と `TEST_RUNNER_NTK_UPGRADE_INSTALLED_AT=<時刻>` → `record` → サンプルを止める。落ちたら次の組の前に通知の UI を立て直す
5. `upgrade-restore`（UX-7）→ `finish`（今のまま。置いた束の登録も外して消す）

## 9. 変えるもの

| ファイル | 変更 |
|---|---|
| `MacLibraryExampleUITests/UpgradeUITests.swift`（新） | 7 つのテスト（5 章）。`final class UpgradeUITests: SampleUITestCase`、閉じた形の規則に従う |
| `MacLibraryExampleUITests/Support/LegacySampleApp.swift`（新。信頼する部分） | UG-15 |
| `Support/NotificationCenterUI.swift`・`SystemLabels.swift`・`StepCode.swift`（信頼する部分） | UG-15（返信の欄の placeholder の引数と、段の符号だけ） |
| `Support/DeviceRequirements.json` | 7 つの宣言（5.5） |
| `MacLibraryExampleUITests/SupportRuleTests.swift` | 秒の窓 1〜4 の計算、1.x の結果の文の読み方、段の列に同じ文が続かないこと |
| `MacLibraryExample.xcodeproj/project.pbxproj` | 2 つの新しいファイルを UI テストの target に足すだけ |
| `scripts/mac_ui_runner.py` | `SCRIPT_ONLY_CLASSES`、`EXCLUSION_REASONS` に `scriptOnly`、`PRECONDITION_NAMES` に `upgradeTiming`、`CLASS_MINIMUMS`、`TRUSTED_FILES`、固定のコミット（`LEGACY_TAG`・`LEGACY_COMMIT`）、`UPGRADE_STEPS`（VM ごと）、`upgrade` の計画、`upgrade-check`・`upgrade-xctestrun`・`upgrade-copies`・`upgrade-framework` |
| `scripts/tests/test_mac_ui_runner.py` とフィクスチャ | 列挙の件数、除外の理由、計画と判定、写しと登録の数え方の自己テスト（7 章の後半） |
| `scripts/test_mac.sh` | `--upgrade` の型と VM の段（8 章）、先頭で消す変数 |
| `scripts/README.md` | `--upgrade` の使い方 |
| 普段の基準 `scripts/test_mac.baseline.vm-15.8.3.json`・`…vm26-26.6.2.json` | 最後の全件の回で取り直す（UG-14） |
| UI テストの設計書 1 章・3.4（`scriptOnly`）、DoD、README の状態の行、この文書の結果の章 | 結果と表 |

サンプルとライブラリのコードは変えない（UG-7）。

## 10. 前もって確かめること（実装の前に VM で）

どれも VM の中だけで、使い捨ての写し（コミットしない）で確かめ、確かめたら消す（iOS の 8 章、UI テストの設計書 9.0 と同じ）。15 と 26 の両方で行う。**順は 12 章の段 2・3**: やり方そのものを潰しうる UQ-4・UQ-6・UQ-7 を最初に測り（UQ-1 はその準備）、1 つでも潰れたら実装に進まず設計に戻る。

| ID | 前提 | 確かめ方 | 違ったら | 潰しうるか |
|---|---|---|---|---|
| UQ-1 | 1.14.0 のサンプルが VM の Xcode（15 は 26.3、26 は 26.6）で、`git archive` の木から ad-hoc で組める | UG-2 の命令で組む。警告の数を記録する | F-14 の dist の 1.3.0 の xcframework で 1.x のサンプルを組む形に替え、UX-2 と UX-4 をそれに合わせる | いいえ（逃げ道あり）。UQ-4・UQ-7 の準備として最初に行う |
| UQ-4 | 置き換え（`rm -rf` → `ditto` → `lsregister -f`）の後も、通知の許可、+1 分の予約、表示中の通知、category が残る。ad-hoc の署名が違う 2 つの束が同じコンテナーを使っても、確認の窓が出ない | 1.x で 4 つを残し、置き換え、2.0.0 を起動して読む。窓は画面で見る | 窓が出るなら、VM で窓を押さずに止める形と、利用者の更新で署名の主体（Team）を変えないことを移行ガイドに書く形を決め直す（13.2 の R-2）。残らないなら、それ自体が製品の問題として調べる | **はい** |
| UQ-6 | 始めの状態への戻し方。サンプルの予約・表示中の記録・category・通知の設定の項目がどこにあり、何を消せば 1.x から見て `notDetermined`・予約 0・表示 0・category 無しになるか（15 は `com.apple.ncprefs` と `usernoted` の `db2/db`、26 は group container の設定。`vm_reset_permission`・`vm_nc_drop_other_apps` の延長） | `db2/db` の表の構造を読み、サンプルの行だけを消して立て直し、1.x で読む。category の無いことは、category の id を持つ通知に `Options` が出ないことで見る | DB を直に消せないなら、2.0.0 のサンプルの `RemoveCategory`・`CancelAllScheduled`・`RemoveAllDelivered` を DerivedData の束で押す段（その後で登録を外す）を戻しに使う。それもだめなら組の分け方（UG-10）を決め直す | **はい** |
| UQ-7 | 1.x で `ScheduleCalendar(+1m)` を秒 1〜4 で押してから、後半の GetScheduled と（B は）`terminate` が終わるまでが、発火（56〜59 秒）より十分前（目安 15 秒以上の余裕） | 8 章の順を手で写した試しで、押した時刻からの秒を測る（両 VM で各 3 回） | 余裕が足りなければ、前半の最後の読みと後半の最初の読みを減らす。それでも足りなければ発火のさせ方（UG-6）を決め直す | **はい** |
| UQ-2 | 写しの `.xctestrun` で置いた場所のアプリが起動し、`XCUIApplication()` がそれを指す。`.xctestrun` の鍵の名前（macOS の UI テストの target の `UITargetAppPath`・`DependentProductPaths`・`UITargetAppEnvironmentVariables` の中身） | 実物の `.xctestrun` を読み、写しで 1 件の試しのテストを流す | 鍵の名前を実物に合わせる。置いた場所を受けないなら、UG-3 を「DerivedData の束を置き換える」に替える | いいえ |
| UQ-3 | 前半で 1.x のアプリが読む `MacLibrary.framework` が 1.3.0 | 前半の途中で、VM の中で動いているサンプルの読んだ像を `vmmap` か `lsof -p` で読む（試しのときだけ） | 探し先の替え方（UG-4）を直す | いいえ |
| UQ-5 | DerivedData の 2 つのサンプルの登録を外した後、`lsregister -dump` のサンプルのコピーが置いた場所だけで、`xcodebuild test-without-building` が DerivedData のコピーを登録し直さない。バナーのクリックで置いた場所のコピーが起きる | 各段の後に `lsregister -dump` を読む。NC1 の形で 1 回起こし、`launchCopy` を見る | 登録し直すなら、UX-5 を後半の `xcodebuild` が始まった後（起こす直前）にも行う形に替える | いいえ |
| UQ-8 | 前面の 2.0.0 で、印の無い 1.x の通知がホストの delegate を通ってバナーで出て、`Options` に 1.x の category の `Open`・`Reply` が出る。15 で `Reply` の入力と Return が `hostEvent` の `actionId=reply` になる（26 は `Open`） | 組 C の手順を試しのテストで | 15 で返信が通らなければ、15 も `Open` にし（UG-9）、返信は確かめていないと記録する | いいえ |

v1 の UQ-9（通知センターの一覧から押す）と UQ-10（起動していないアプリを追う）は、組 D と UG-16 の B を外したので測らない。

## 11. 移行ガイドに書くこと（マニュアルの macOS の 2.0.0 の移行ガイド。段階 4）

この設計で分かったことと、テストで確かめたことから、次を書く（3 言語）。

- **アプリの bundle id を変えない**。通知の予約・表示中の通知・category・通知の許可はアプリの bundle id に結びつく。2.0.0 で変わったのは `MacLibrary.framework` の bundle id（`mac.library.MacLibrary.MacLibrary` から 0g の後の id）だけで、OS に残ったものには効かない。framework を bundle id で探すコード（`Bundle(identifier:)` など）は直す。1.x と 2.0.0 の framework は同じアプリに入れられない
- **1.x が残した通知**（印が無い）: 一覧に出て、`identifier` で取り消し・削除できる。前面の表示とクリックは、`installDelegate()` の前に自分の delegate を置き、それが `willPresent`・`didReceive` を持てばその delegate に、無ければライブラリのイベントに届く（SW-23）。ライブラリのイベントの userInfo は文字列の値だけ（SW-20）。Unity（ふつうホストの delegate を持たない）ではライブラリのイベントに届く（この枝はルーターの単体テストで確かめた。UG-7）
- **1.x が登録した category** は残る。2.0.0 で同じ id の category を登録すると置き換わる
- **通知の許可**は残る。もう一度許可を求める必要は無い
- **アプリの置き換え方**: 古い `.app` を消して新しいものを同じ場所に置く。古いコピーを別の場所に残すと、通知のクリックでどのコピーが起きるかは LaunchServices が決め、古いコピーが起きうる（版が同じならなおさら）
- **署名の主体（Team）を変えない**（UQ-4 の結果しだいで、変えたときに出る確認の窓のことを書く）

## 12. 見積もりと段の順

範囲を絞った後の見積もり（目安 1.5 日）。段は上から順に進め、**段 2 で 1 つでも潰れたら段 3 以降に進まず、設計に戻る**。

| 段 | 中身 | 作業 | VM の時間 |
|---|---|---|---|
| 1 | この設計書のレビュー（Codex と Claude のサブエージェント）と直し | 約 1 時間 | - |
| 2 | **潰しうる前提を先に測る**: UQ-1（1.x を組む。準備）→ UQ-4（置き換えの後に残るか、確認の窓）→ UQ-6（始めの状態への戻し）→ UQ-7（発火の余裕）。15 の VM で済ませてから 26 の VM | 約 2 時間 | 約 1.5 時間 |
| 3 | 残りの前提 UQ-2・UQ-3・UQ-5・UQ-8（1 件の試しのテストにまとめ、両 VM で） | 約 0.5 時間 | 約 0.5 時間 |
| 4 | テストの側（`LegacySampleApp`、`UpgradeUITests` の 7 件、`NotificationCenterUI` の返信の欄、`SupportRuleTests`） | 約 2 時間 | - |
| 5 | ランナー（表、計画、確かめの段）と自己テスト | 約 2 時間 | - |
| 6 | `test_mac.sh --upgrade` と VM の段 | 約 1.5 時間 | - |
| 7 | 最初の通しと直し（15 → 26） | 約 1 時間 | 約 1 時間 |
| 8 | 変異 UM-1〜UM-5（15 の VM、1 つの組ずつ。UM-4・UM-5 は組み立て済みの実行の中で続けて流す） | 約 0.5 時間 | 約 1 時間 |
| 9 | 実装のレビュー、直し、信頼する部分のハッシュの取り直し。最後の通し: 両 VM の `--upgrade`（DoD の記録）と、両 VM の普段の全件で基準を取り直す（UG-14） | 約 1.5 時間 | 約 2.5 時間（更新のテスト 2 × 約 22 分、普段の全件 2 × 約 50 分） |
| 10 | 記録（この文書の結果の章、DoD、UI テストの設計書、README） | 約 0.5 時間 | - |
| 計 | | **約 12.5 時間（約 1.5 日）** | **約 6.5 時間**（作業と一部重なる） |

1 回の通し（1 つの VM）の内訳の見込み: 資格と受け渡し 3 分、組み立て 10 分（2.0.0 の build-for-testing と 1.x の build）、組 A 約 3.5 分、組 B 約 2.5 分、組 C 約 3.5 分、片付け 1 分で、**約 22 分**。秒の窓の待ち（最長約 60 秒）と、後半の「出ない」の 65 秒が多くを占める。

## 13. 決めたことと危険

### 13.1 決めたこと（2026-12-05、利用者の「絞って作る」）

| ID | 問い | 決め |
|---|---|---|
| Q-1 | ホストの delegate が無い枝（Unity の形）も UI の段で見るか（UG-7 の B） | **見ない**。その枝はルーターの単体テスト（F-7）に残す。サンプルは変えない |
| Q-2 | 組 D（更新の前に表示された通知を一覧から押す）をどうするか（UG-8） | **1.15.0 では対象外**（1 章の理由）。DoD の記録に、更新の前に配られた通知のクリックは確かめていないと書く |
| Q-3 | 普段の基準をいつ取り直すか（UG-14） | **更新のテストのクラスを入れた後の最後の全件の回で、両 VM の基準を取り直す**。そこで `scriptOnly` の 7 件の除外の追加を認める |
| Q-4 | `unity-native-plugin` に、1.x の `UnityMacPlugin` から 2.0.0 の C ABI への更新を確かめてもらうか | **頼まない** |
| Q-5 | 「2.0.0 の最初の起動が 1.x の通知から」の形（UG-16 の B）を足すか | **足さない** |

### 13.2 危険

| ID | 危険 | 手当て |
|---|---|---|
| R-1 | 発火の時刻を細かく決められない（UG-6）。VM が遅いと後半が間に合わない | UQ-7 を最初に測る。`upgradeTiming` で製品の失敗と分け、PASS にはしない（UM-4） |
| R-2 | 2 つの ad-hoc の束（cdhash が違う）が同じ sandbox のコンテナーを使うと、確認の窓が出るかもしれない（利用者の更新では署名の主体が同じなので起きにくい） | UQ-4 を最初に測る。出たら、VM の確かめの形と移行ガイドの文を決め直す |
| R-3 | `xcodebuild` や `usernoted` が DerivedData のコピーを登録し直し、別のコピーが起きる | UX-5 を各半分の前に（UM-3）。UQ-5 |
| R-4 | 始めの状態の戻し（`usernoted` の DB を直に消す）が `usernoted` を壊す | UQ-6 を最初に測る。VM だけで行い、消す範囲をサンプルの行だけに限り、消した後に立て直して読む。壊れたら VM を作り直す手順（0a 1 章の出どころ）に戻る |
| R-5 | バナーが出ない揺れで組が落ちる | 自動のやり直しはせず、立て直しの回数を記録し、全体を流し直す（UG-17） |
| R-6 | 返信の文字はホストの記録に出ないので見ていない（F-5） | ホストの delegate に渡すのは OS の応答そのもので、文字はライブラリを通らない。ライブラリのイベントの枝の文字は F-7 の単体テスト |
| R-7 | 更新の前に配られた通知のクリック（組 D）を確かめていない | 1.15.0 では受け入れる（Q-2）。応答の経路は組 B と同じ。DoD の記録に明記する |
| R-8 | ライブラリの退行を捕まえるかの変異を流していない（7 章で外した） | 各組の期待値を全文で比べ、印の無い通知の扱いは単体テストが受け持つ。退行が見つかれば、その時に該当の変異を足す |
| R-9 | Hardened Runtime の下で `DYLD_*` が効かない、または効く | どちらでも UG-4 の A なら前半は 1.x を読む。UQ-3 で読んだ像を確かめる |
