# macOS の汎用 C ABI: 終わりの記録（リリースの前）

- 記録日: 2026-12-06
- 対象: `artifact/topics/macos-c-abi/README.md` の全体
- ブランチ: `feature/NTKIT-19`
- 状態: すべての段階と DoD が済み、2026-12-06 に 1.15.0（macOS 2.0.0）でリリースした（タグ `1.15.0` = `4eca7e3f`。6 章）。リリースでこの作業の区切りを終えるので、後の作業のために、古くなった記述の対応（2 章）と、リリースの後に残す項目（3 章）をここにまとめる
- 洗い出し: 利用者の指示（リリースでこのセッションを終えるので、その前に記録の漏れを確かめて残すこと）で、iOS の終わりの記録と同じく観点を 2 つに分けて頼んだ。照らす先が違うため。どちらも読むだけ
  - 課題の中の記録で「残る」と書いたものが後の記録で閉じたか、私のメモリーにしか無い決めがないか（Claude のサブエージェント）
  - 課題の外の文書が 1.15.0 に対して古くないか（Codex）。Codex の指摘は私が本物かを確かめてから直した
- レビュー: この記録と 2026-12-06 の直しの差分を、Codex（設定のモデル、読むだけ）が事実の照合で見た。1 本にしたのは、洗い出しは上の 2 者で済み、要るのは書いた事実がリポジトリと合うかの照合だから。A 2（C ABI の「どのスレッドからも呼べる」に `ntk_notification_install` の例外が抜けていた、`scripts/README.md` の `--library` が両方のアーキテクチャを要るように読めた）・B 0・C 0。2 つとも直した。3 言語のマニュアルの文、スクリプトの直しがコメントだけであること、個人情報、4 章と差分の一致は問題なし

## 1. 出来上がったもの

| 物 | 中身 | 記録 |
|---|---|---|
| `MacLibrary` 2.0.0（Swift の API） | 4 機能の Swift 6 の API（UI テストのターゲットを除いて Swift 6 の言語モード、strict concurrency complete、警告 0）。型付きの `Result`、要求の箱と取り消し、main を止めない Dialog（A'）、起動の中で入れる通知の delegate の転送とイベント、エラーの case の整理、ログの規則（subsystem `com.jonghyunkim.nativetoolkit.MacLibrary`）。最小 macOS 15.0 | 段階 0e〜1b、`designs/2026-11-30-macos-c-abi-swift-api-design.md` |
| `MacLibraryCApi` 2.0.0（C ABI） | `ntk_*` の 104 関数（`@c @implementation`。`ntk_notification_install` は main だけ、ほかはどのスレッドからも呼べ、どれも main を待たない）。ヘッダーは `include/NativeToolkitC/`（5 つ）、Doxygen | 段階 2、設計書の第 1 部・第 2 部、`results/2026-11-30-macos-c-abi-stage2-working-notes.md` |
| 配布物 | `dist/1.15.0/mac` の 2 つの xcframework（`macos-arm64_x86_64`、版付きの framework、リンカーの ad-hoc の署名だけ）とヘッダー。バイナリは `6eda1a40`。`check_mac_dist.py 1.15.0` は 20 項目すべて OK、`check_c_abi_contract_mac.py --library` は 104 の記号・2 つのアーキテクチャで FAIL 0 | 作業の記録の段階 4 の節 |
| 消したもの | `mac/UnityMacPlugin`（Objective-C のブリッジ、Unity 専用の 44 関数） | 段階 3（`a54f61ab`） |
| ドキュメント | `manual/1.15.0`（macOS の章と `### C ABI`、index の組み込み・署名と Library Validation・2.0.0 への移行、3 言語）、DocC、Doxygen、`docs/1.15.0`・`docs/latest`、ルートの README（3 言語） | 段階 4、`reviews/2026-12-05-macos-c-abi-stage4-*.md` |
| テスト | 15 の VM（15.8.3）と 26 の VM（26.6.2）で: サンプルと `MacLibrary` の全件 672・675（基準 `91cb724f`）、C ABI のテスト 315 件 × 4 つの型（通常・ASan・TSan・Rosetta の x86_64）、`--capi-ui` 28・29、smoke の `run` 19 項目（26.6 と 26.3 で組んだ物）、sandbox のパネルから Share の 11 段（26 の VM、人の手）、更新のテスト（1.14.0 のサンプル → 2.0.0、27 件、変異 UM-1〜5） | DoD、作業の記録の段階 4 の節、`designs/2026-12-05-macos-c-abi-upgrade-test-design.md` 16 章 |
| `unity-native-plugin` | 2c（C ABI を呼ぶ形への移行）と、`6eda1a40` の dist の確かめ直し（EditMode 1861/1862、VM の Mono と IL2CPP、git の URL の形の symlink）が済んだ。向こうは、こちらの `main` とタグの後に自分の `main` に入れる | DoD の unity の 2 行、作業の記録の段階 4 の節 |

## 2. 古くなった記述の対応

その場所に「後の経過」か「2026-12-06 の追記」を書き足したもの（2026-12-06）:

- README の状態の行（済んだもの）、「次にすること」（6 を足した。1〜5 は当時の記録）、「文書」の表（設計書・作業の記録・レビュー・この記録）、「関連」の 3 行
- 段階 2 の作業の記録の段階 4 の節の「残り」の行
- Swift の API の設計書の 17 章（DoD の欄 9 つ。中身は済んでいて、欄の印だけが付いていなかった）
- 決定の文書の 8.3 の 26 の VM の行（26.6.2 のまま出す）と `LastUpgradeCheck` の行
- 企画の D-21 の段落（2026-11-28 の見直し）
- DoD の「確かめないと決めたもの」（ほかに確かめなかったものはこの記録の 3 章）

下は、日付の記録としてそのままにしたもの。今の状態はこの表の右の列。

| 場所 | 書いてあること | 今 |
|---|---|---|
| README の状態の行の 11-22〜11-23 の文 | 実装に着手していない、26 はこの Mac | 後の文で覆っている。26 は 11-28 から VM |
| README の「次にすること」2 の末尾 | dist のモードの違いは 2b で決める | 100755 にそろえた（作業の記録 15.2） |
| DoD の 43 行目 | 26 の VM は「26 の最新」 | 26.6.2 のまま出す（3 章の 6） |
| `designs/2026-11-30-macos-c-abi-swift-api-design.md` 20.4、第 1 部の MP1-15 | Share の後に待つ Dialog は測ってから決める | 1b で今の形を保ち OS に任せると決めた（1b の作業の記録 607 行目あたり、親の判断）。設計書は書き換えていない（3 章の 13） |
| UI テストの設計書 2.1 の表、5.9 | この Mac の列が `自動*`。1b の後の層は設計書の改訂として書く | この Mac では UI テストを流さない（D-21 の見直し）。1b の後のテスト（D18〜D21・DH1・S18〜S20・N25・NC4・NC5）は作業の記録とテストのコードにあり、設計書には書いていない（3 章の 14） |
| 段階 0a〜0d・1b の作業の記録の「VM の残り物は次に起こしたときに消す」 | 15 の `~/ntk` の `r-c4`・`r-mm13`・`r-sd.xcresult`・`dd263`・`probe`・`paneltmp`、おとりのアプリと ncprefs の項目、Mail の跡。26 の `~/ntk/mm6` | 消した記録が無い（3 章の 19） |
| `.claude/settings.json` の 29 行目あたり | `-scheme UnityMacPlugin` のビルドの許可 | 利用者の設定なので触っていない（3 章の 22） |

## 3. リリースの後に残す項目

「決定」は利用者が決めたもの、「未決」は決めていないもの、「実装者の判断」は利用者の決定を経ていないもの。未決のものに推奨を添える。

| # | 項目 | 状態 | 記録 |
|---|---|---|---|
| 1 | リリース（`main` への取り込み・タグ `1.15.0`・`/release`）と、その記録に確かめた範囲を書くこと（DoD の 43 行目） | 済み（2026-12-06。タグ `1.15.0` = `4eca7e3f`。6 章）。`unity-native-plugin` に、`dist/1.15.0/mac` が `6eda1a40` から変わっていないこと（差分 0 行）とタグを知らせた。向こうは向こうの利用者の指示で自分の `main` に入れ、版を出す | 6 章、作業の記録の段階 4 の節 |
| 2 | 配布用の署名（Developer ID と公証）と Mac App Store の審査 | 決定: 確かめない（Apple Developer Program に登録していない。D-18）。署名し直しは開発用の証明書と ad-hoc で確かめた | DoD の「確かめないと決めたもの」、決定の文書 8.4 |
| 3 | Flutter・Rust・Godot など、Unity と smoke とサンプル以外の利用者 | 決定: 確かめない。マニュアルに書くと決めていたが漏れていたので、2026-12-06 に `manual/1.15.0/index{,.ja,.ko}.md` の macOS の組み込みに 1 文を足した | 決定の文書 8.4 |
| 4 | macOS 15.0〜15.8.2、26.6.2 以外の 26、macOS 27 | 決定: 確かめない（27 は対応予定）。マニュアルに書いた | 企画の D-21、`manual/1.15.0/index.md` の 589 行目 |
| 5 | MM-1（複数の画面と別の Space の Dialog）。VM では別の Space を作れず測れなかった | 実装者の判断: 確かめない範囲。マニュアルには書いていない。推奨: 次にマニュアルを直すときに「複数の画面は確かめていない」を足す | 1b の作業の記録 8 章、Swift の API の設計書の MM-1 |
| 6 | 26 の VM を 26.6.2 のまま出す（D-21 は「各メジャーの最新」。26.7.3 へは VM の空きが足りず上げられなかった） | 実装者の判断（2026-11-28）。マニュアルの確かめた版は 26.6.2 と書いた。推奨: Cirrus Labs の 26.7 のイメージで VM を作り直し、次の macOS の作業の前に基準を取り直す | 決定の文書 8.3 |
| 7 | `LastUpgradeCheck`（3 つのプロジェクトとも 1620）を 2.0.0 で反映しない | 実装者の判断（0e）。iOS の終わりの記録の 2 と同じ。推奨: 次にビルドの Xcode を上げる課題で、変わる build setting の差分を記録して行う | 0e の作業の記録、決定の文書 8.3 |
| 8 | 人の確認 HC1・HC3・HC5・HC6・HC7 と手順書。通知の Dock のバッジ（N19）は HC3 に回したが、HC を行った記録は無い | 未決。推奨: 人の確認の区切りを設けるときに、VM の窓で手順書から作る | UI テストの設計書 2.2、0c の作業の記録 |
| 9 | 1.15.0 のマニュアルの画像。新しい節の画像は付けず 1.14.0 の写しのまま。レビューの C-15（通知の概観の画像が古い）も撮り直していない。撮る画像の一覧はリポジトリに残っていない | 未決（利用者の返事待ち。2026-12-06 に「返事が無ければ今のままでリリース」と伝えた）。推奨: 1.15.0 は今のまま。撮るなら VM の中で、一覧から作り直す | 作業の記録の段階 4 の節、`reviews/2026-12-05-macos-c-abi-stage4-manual-review.md` |
| 10 | `PasteButtonFactory.swift` の DocC は「stays enabled」だが、0c で、空の一般の貼り付け板で作ると `PasteButton` が無効のまま戻らないことを見つけた（UI テストは書く順で避けた） | 未決（DocC が事実と食い違う）。推奨: 次の `MacLibrary` の版で DocC を直す（今直すと dist の `.swiftdoc` を差し替えることになり、unity の確かめた dist が変わる） | 0c の作業の記録 3.7 |
| 11 | MM-10（`didReceive` が install より前）の本物の構成、MM-12 の 26 の残り 2 つ（入れ直し、後ろにいるプロセスの最初の応答） | 未決。MM-10 は router の単体テストで足りると実装者は見ている（記録は無かった）。推奨: MM-10 は単体テストで足りるとして閉じ、MM-12 は次に 26 の VM を作り直すときに測る | 1b の作業の記録 8 章 |
| 12 | `mac26-reply`（26 で通知のバナーの返信が取れない）。26 の UC2、N24・NC3 は `macDeferred` | 未決。推奨: 26 の新しい版で U-30 の段を流し直し、解けたら足す | 更新のテストの設計 UG-9、UI テストの設計 U-30 |
| 13 | Share の後に待つ Dialog は今の形を保ち、OS に任せる（MM-12 の決め直しを含む）。設計書の 20.4 と MP1-15 は「測ってから決める」のまま。利用者に知らせた記録は無い | 実装者の判断（1b）。推奨: このまま。次に設計書を改めるときに書き換える | 1b の作業の記録、`results/2026-11-30-macos-c-abi-1a-before-1b-plan.md` |
| 14 | UI テストの設計書に 1b の後の層（D18〜D21・DH1・S18〜S20・N25・NC4・NC5）が書かれていない | 実装者の判断で残した。テストのコードと作業の記録が正 | UI テストの設計書 5.9 |
| 15 | この Mac の許可の仕組み（`--where mac` と前提の 4 項目。`mac_ui_runner.py` の 2 項目は `None`）を残すか | 未決。D-21 の見直しで UI テストはこの Mac で流さない。推奨: 単体テストの道として残し、使わないまま 1 年続いたら消す | 0d の作業の記録 21.2、決定の文書の D-21 |
| 16 | 前提の確かめの残り: おとりの通知の 2 回目、VM の集中モード、根まわりの変異、U-8・KILL の 26 での確かめ、`vm-ja`（日本語のラベルは推測の値）、ランナーの共通化（U-24） | 未決。どれも 2.0.0 の振る舞いには掛からない | `results/2026-11-28-macos-c-abi-prereq-*.md`、UI テストの設計書 U-24・9.1 |
| 17 | deprecated にした 1.x の口を 2.x の後に消すか | 未決 | Swift の API の設計書 16 章 |
| 18 | 文書の小さな漏れ: `update` が `content.id` を使うことの DocC と食い違いのログ（マニュアルにはある）、`registerCategory`・`removeCategory` の DocC と第 1 部 5.13 の `notReadBack`、第 1 部 MP1-12 のマニュアルの注（集中モードでバナーが出ない、答える前にアプリが終わると拒否）、移行の手引きの「利用者がすること」（自分の `os.Logger`、`ClipboardLog` を使っていたら自分で伏せる、アプリの bundle id を変えない、古いコピーを別の場所に残さない） | 未決（小さい）。推奨: 次のマニュアルと DocC の版でまとめて足す | Swift の API の設計書 3.4、1b の作業の記録 1.4・583 行目あたり、第 1 部 MP1-12、更新のテストの設計 11 章 |
| 19 | VM の残り物: 2 章の表の行と、26 の `~/ntk/failed/20261205T183840Z-5b7ead`（N21・N22 の揺れの手がかり） | 未。推奨: 次に各 VM を起こすときに消し、消したことを書く | 2 章、作業の記録の段階 4 の節 |
| 20 | この Mac の通知の設定に残る NtkProbe1a9 の項目と crash の記録 | 決定: 消すかは利用者が決める | 0a の作業の記録 |
| 21 | 揺れたテスト: `notificationRoot`（N25 など。VM の再起動で通る）、15 の通知のバナーが出ない揺れ（VM の再起動で直った）、CH1（Copy が無い。上限つきの待ちで通る）、D8 の `directoryURL`（2 回に 1 回のまれな形） | どれも流し直しで通った。実装者の判断でテストは変えていない（利用者の決定ではない）。また落ちたら原因を調べる | 作業の記録 9 章・段階 3・段階 4 の節 |
| 22 | `.claude/settings.json` の 29 行目あたりの `-scheme UnityMacPlugin` の許可 | 決定: 利用者の設定なので触らない（利用者に伝えた）。消すかは利用者が決める | 作業の記録の段階 3 の節 |
| 23 | 段階 3 で増えた設計の照合の失敗（Clipboard の設計 v9 で 0 → 8、サンプルの設計 v5 で 1 → 6。iOS と同じ扱い）、自己テストの discover の失敗（約 520）、`scripts/README.md` の「1335 cases」（今は 968） | 実装者の判断で直さず残した。推奨: 照合の失敗はブリッジの節が消えたことによるもので、古い設計書の照合を外すか、注で受ける | 作業の記録の段階 3 の節 |
| 24 | `build_ios` の守りの確かめ（段階 3 の申し送り） | 未。推奨: 次に iOS の dist を組むときに確かめる（ios-c-abi の側には書いていない） | 作業の記録 15.3・段階 3 の節 |
| 25 | 1.14.0 のマニュアルの index の Android の画像の道の誤り | 実装者の判断: 1.15.0 だけ直し、出した 1.14.0 は直さない | 作業の記録の段階 4 の節、`manual-integrity` |
| 26 | Android・Windows の `dist/1.15.0` の写しに残る組んだ人のパス。照合器に照らしを足していない | 決定: 写しのまま（2026-12-01、利用者）。照合器の件は未決 | 作業の記録 15.2 |
| 27 | 2c の依頼の中身と、第 1 部 10 章の申し送り（起動の印の意味、全画面の上の Dialog・Share、`NOT_FOREGROUND`）と第 2 部 746 行目の数の結果 | 向こう（`unity-native-plugin`）の記録にだけある。こちらは DoD の unity の行に結果の要約を書いた | DoD の unity の行 |
| 28 | 全 OS に掛かる規則の古さ: `agent-rules/coding-rules/common.md` のエラーの流れ（`Manager → (Bool, String?) → Bridge`）と、`agent-rules/workflows/implement-feature/workflow.md` の `isSuccess == true` の検査。2.0.0 の Swift の API（型付きの `Result`）と C ABI（Receiver が C のエラーに変える）に合わない | 未決（規則を変えることになるので、この課題では直していない。Codex の指摘）。推奨: 全 OS の C ABI が済んだので、規則を「Swift / Kotlin の API」「C ABI」「1.x の互換の口」に分けて書き直す課題を起こす | この記録の 4 章 |
| 29 | チケット NTKIT-19 の中身 | 未確認 | README の頭の「チケット」の行 |
| 30 | 決めないこと（企画・決定の文書 8.4）: SwiftPM・CocoaPods、static framework、Unity のエディターの中で呼ぶこと、機能ごとの配布物 | 決定: この課題では扱わない | 決定の文書 8.4 |

メモリーにしか無かった運用の決まり（2026-12-06 にここに写した）:

- `test_mac.sh` は VM を起こさない。先に `tart run <vm> --no-graphics --no-clipboard` で起こす（止まった VM でも `tart ip` が古い番地を返し、ssh が時間切れになる）。VM は 1 台ずつ動かす（この Mac のメモリーが 16 GB、VM は 8 GB）。`scripts/README.md` にも書いた
- Xcode 26.3 は消さない（15 の VM の Xcode、利用者の下限、`unity-native-plugin` の既定）
- `docs/<版>` を作るとき、`publish_docs.sh --os all` は Windows の Doxygen を作り直すので、Windows の生成物はコミット済みのものに戻してから `--skip-build` で写す（1.14.0 と同じく Windows はコミット済みのものを写す）
- 段階 3 の後に、`unity-native-plugin` に VM の利用の終わりを伝えた（共有の VM のロックは `scripts/mac/ntk_vm_lock.py`）

## 4. 課題の外で直したもの（2026-12-06）

課題の外の文書のうち、1.15.0 に対して古いものを直した。日付の記録は本文を残し、2026-12-06 の注を足した。

| 場所 | 直したこと |
|---|---|
| `scripts/README.md` | `test_mac.sh` の行と例（この Mac では UI テストを流さず `--allow` は拒まれる、`vm26`、`--capi`・`--capi-ui`・`--upgrade`）、基準の名前（`vm`・`vm26`）、VM の資格（26 の VM）、VM を先に起こすこと、`Common.h` の照合が macOS の検査で 4 OS になったこと、エラーの番号の表に macOS が入ったこと、`check_c_abi_contract_mac.py` と `check_manual_c_examples_mac.py` の行、C の例のコンパイルの道具に macOS |
| `scripts/build_xcode16_library_xcframework.sh` の頭の例 | 止まる例（引数なし）と古い版（1.1.0）を 2.0.0 に。1.15.0 の dist は `build_mac_library_xcframework.sh` で組むこと（コメントだけ） |
| `scripts/common/publish_docs.sh` の例 | 1.3.0・1.0.0 を 1.15.0 に（コメントと usage の文だけ） |
| `scripts/mac/test_mac.sh` の `--qualification` の注 | 「プローブはまだ無い」を `MacQualificationProbeTests` に（コメントだけ） |
| `scripts/mac/check_manual_c_examples_mac.py` の頭の文 | macOS の C ABI の節は 1.15.0 からある |
| `agent-rules/coding-rules/mac.md` | 同じ見出しの節が 2 つあり、古いほう（「Manager の公開 API は必ず `async throws`」。NTKIT-12 の取り込みから残っていた）を消した |
| `agent-rules/coding-rules/common.md` | XCTest の例外に `mac/MacLibraryCApiTests` と `mac/MacLibraryCApiHostlessTests` |
| `agent-rules/device-testing.md` | ランナーは段階 0d で作った（VM、C ABI、更新のテスト、この Mac は単体テストだけ） |
| `agent-rules/workflows/implement-feature/workflow.md` | macOS のテストは `test_mac.sh --where vm\|vm26` で流す（この Mac で UI テストを流さない） |
| `artifact/README.md` | macos-c-abi・bridge-testing（完了）・memory-sanitizers・feature-scoped-testing・migration の行 |
| `artifact/topics/bridge-testing/README.md` | macOS のブリッジも C ABI のテストに置き換わり、対象が残っていない |
| `artifact/topics/memory-sanitizers/README.md` | macOS の今の状態（VM の `--capi` の 4 つの型） |
| `artifact/topics/feature-scoped-testing/README.md` | macOS は `test_mac.sh --feature` がある（UI テストだけ） |
| `artifact/topics/feature-split-distribution/README.md` | Unity の橋渡しの成果物は無くなり、Swift の API と C ABI の 2 つの分け方になった |
| `artifact/topics/migration/README.md` | macOS も 0e・0f で Swift 6 になり、`UnityMacPlugin` は消えた |
| `artifact/topics/windows-architecture/README.md` | `UnityMacPlugin` も消えた、macOS の C ABI も自分の Doxygen を持つ |
| `artifact/macos/{clipboard,share,notification}/designs/` の最新の設計 4 つ | ブリッジの部分は 2.0.0 の設計に置き換わった、という注（Clipboard のサンプルの設計は ST-06 の今の対象も） |
| `manual/1.15.0/index{,.ja,.ko}.md` と `docs/1.15.0`・`docs/latest` の写し | 確かめた利用者（Swift のサンプル、C と Objective-C の試験のアプリ、Unity）と、Flutter・Rust・Godot などは確かめていないこと（3 章の 3） |

直していないもの: 3 章の 28（全 OS に掛かる規則）。ルートの README（3 言語）、`agent-rules/index.md`、release・design-sample-app・write-manual の手順、skills の包み、`build_mac_library_xcframework.sh`・`check_mac_dist.py` の説明は、Codex が見て古いものが無かった。

## 5. 次に始めるときの入口

- 今の状態: この記録の 3 章と README の状態の行
- 決定の一覧: 決定の文書（D-1〜D-24）、第 1 部（MP1-n）、第 2 部（MP2-n）、Swift の API の設計書（SW-1〜SW-26）、UI テストの設計書（U-1〜U-33）、更新のテストの設計（UG-n）
- テストの流し方: `scripts/mac/test_mac.sh`（`--where vm|vm26`、`--baseline`、`--feature`、`--capi`、`--capi-ui`、`--upgrade`）、`scripts/mac/run_mac_capi_smoke.sh`、`agent-rules/device-testing.md` の macOS の節、`scripts/README.md`（共有の VM のロック）
- 次の課題の候補: 3 章の未決の項目、3 章の 28 の規則の書き直し、`feature-split-distribution`・`feature-scoped-testing`（全 OS の C ABI が済んだので着手できる）、Windows のサニタイザー（`memory-sanitizers`）

## 6. リリースの記録（2026-12-06）

- 利用者の `/release` で行った（`agent-rules/workflows/release/workflow.md`）
- リリースの前のチェック: `check_android_dist.py`・`check_ios_dist.py`・`check_mac_dist.py`・`check_windows_dist.py` の 1.15.0 はどれも FAIL 0・SKIP 0、`verify_manual.sh 1.15.0` は失敗 0・警告 0、`manual/1.15.0` は 3 言語の 16 ファイル、`docs/1.15.0` あり。未コミットの変更は利用者の IDE のファイル（`android/.idea` の 3 つ）だけで、リリースには入れず続けた（推奨で決めた）
- `feature/NTKIT-19` → `develop`: PR #34（merge commit `42bfd051`、ブランチは消した）。`develop` → `main`: PR #35（merge commit `4eca7e3f`。`main` と `develop` の木は同じ）
- タグ `1.15.0` = `4eca7e3f`。GitHub Release `1.15.0`（リリースノートは 1.14.0 と同じ形）
- 配布物: `dist/1.15.0/mac` はタグの時点で `6eda1a40` から変わっていない（差分 0 行）。Android・iOS・Windows は 1.14.0 と同じもの（写し）
- 確かめた範囲（DoD の 43 行目）: macOS 15.8.3（tart の VM `ntk-macos-15-new`、Xcode 26.3）と macOS 26.6.2（tart の VM `ntk-macos-26`、Xcode 26.6）で、サンプルと `MacLibrary` の全件（15 は 672 件、26 は 675 件。基準 `91cb724f`）、C ABI のテスト（4 つの型とも 315 件）、`--capi-ui`（15 は 28 件、26 は 29 件）、smoke の `run`（Xcode 26.6 と 26.3 で組んだ物とも 19 項目）、更新のテスト（両 VM で 27 件）が通った。sandbox のパネルから Share は 26 の VM で人の手で 11 段。dist はこの Mac（macOS 26.7.3、Xcode 26.6）で組んだ。確かめていない範囲は、macOS 15.0〜15.8.2、26.6.2 以外の 26（26.7.3 を含む）、macOS 27（対応予定）、Developer ID の署名と公証、Flutter・Rust・Godot などの利用者（マニュアル `manual/1.15.0/index.md` の 589 行目と 608 行目、ja・ko の同じ所）
- `unity-native-plugin`（`unity-native-plugin-87`）に、タグと dist が変わっていないことを知らせた（2026-12-06）
- `unity-native-plugin` も 1.15.0 をリリースした（2026-12-06。向こうのタグ `1.15.0` = `f9800ea`、PR #36。向こうの報告）。リリースの前に、向こうの照合の macOS の行をこちらのタグ `1.15.0`（`4eca7e3f`）に対して流し、2 つの XCFramework の木のハッシュがタグの dist と同じだった。Windows・Android・iOS の行も通った。これで向こうの 2c（macOS の C ABI への移行）も完了

## 7. 畳んだ記録（2026-12-12）

sdk-maintenance の段階 4b で、完了した課題の文書を畳んだ。

- 保存のコミット: `7668e5fc`（タグ `records/macos-c-abi`）。消したファイルはこのタグから取り出せる: `git show records/macos-c-abi:artifact/topics/macos-c-abi/<パス>`。語で探すときは `git grep <語> records/macos-c-abi -- artifact/topics/macos-c-abi/`
- 残したもの: README、終わりの記録、各文書の最終版、レビューの最後の回、照合器と課題の外のコードが名指しするファイル、残る文書から指されている spike のコード（[artifact/README.md](../../../README.md) の「文書の残し方と畳み方」）
- 残した文書の中で、消したファイルを文字で指している所（パスを書いた文。リンクは無かった）は書き換えていない。記録として読むためで、上のタグで引く
- 課題の外から名指しされていたので残したもの: `results/probes/1b-c7-load-on-26.3/`（`mac/MacLibraryCApiSmoke/InterfaceConsumer/consumer.swift` の元）
- 後で直す参照: 無し

消したパス（71 件。`artifact/topics/macos-c-abi/` から）:

- 作業メモ（8）: `results/2026-11-22-macos-c-abi-stage0a-working-notes.md`、`results/2026-11-23-macos-c-abi-stage0c-working-notes.md`、`results/2026-11-23-macos-c-abi-stage0d-working-notes.md`、`results/2026-11-29-macos-c-abi-stage0e-working-notes.md`、`results/2026-11-29-macos-c-abi-stage0f-working-notes.md`、`results/2026-11-29-macos-c-abi-stage0g-working-notes.md`、`results/2026-11-30-macos-c-abi-stage1b-working-notes.md`、`results/2026-11-30-macos-c-abi-stage2-working-notes.md`
- レビューの途中の版・回（26）: `reviews/2026-11-22-macos-c-abi-plan-review-v1.md`、`reviews/2026-11-22-macos-c-abi-plan-review-v2.md`、`reviews/2026-11-23-macos-c-abi-runner-review-v1.md`、`reviews/2026-11-23-macos-c-abi-runner-review-v2.md`、`reviews/2026-11-23-macos-c-abi-runner-review-v3.md`、`reviews/2026-11-23-macos-c-abi-runner-review-v4.md`、`reviews/2026-11-23-macos-c-abi-runner-review-v5.md`、`reviews/2026-11-23-macos-c-abi-runner-review-v6.md`、`reviews/2026-11-23-macos-c-abi-ui-test-design-review-v1.md`、`reviews/2026-11-23-macos-c-abi-ui-test-design-review-v2.md`、`reviews/2026-11-23-macos-c-abi-ui-test-design-review-v3.md`、`reviews/2026-11-23-macos-c-abi-ui-test-design-review-v4.md`、`reviews/2026-11-23-macos-c-abi-unit-audit-review-v1.md`、`reviews/2026-11-23-macos-c-abi-unit-audit-review-v2.md`、`reviews/2026-11-23-macos-c-abi-unity-handoff-1a9-review-v1.md`、`reviews/2026-11-23-macos-c-abi-unity-handoff-1a9-review-v2.md`、`reviews/2026-11-29-macos-c-abi-unit-audit-review-v3.md`、`reviews/2026-11-29-macos-c-abi-unit-audit-review-v4.md`、`reviews/2026-11-29-macos-c-abi-unit-audit-review-v5.md`、`reviews/2026-11-30-macos-c-abi-design-review-v1.md`、`reviews/2026-11-30-macos-c-abi-unit-audit-review-v10.md`、`reviews/2026-11-30-macos-c-abi-unit-audit-review-v6.md`、`reviews/2026-11-30-macos-c-abi-unit-audit-review-v7.md`、`reviews/2026-11-30-macos-c-abi-unit-audit-review-v8.md`、`reviews/2026-11-30-macos-c-abi-unit-audit-review-v9.md`、`reviews/2026-12-05-macos-c-abi-unit-audit-review-v11.md`
- swiftinterface の写し（26）: `results/swiftinterface/2026-11-29-stage0e.diff`、`results/swiftinterface/2026-11-29-stage0f.diff`、`results/swiftinterface/2026-11-30-stage1b-c1.diff`、`results/swiftinterface/2026-11-30-stage1b-c2.diff`、`results/swiftinterface/2026-11-30-stage1b-c3.diff`、`results/swiftinterface/2026-11-30-stage1b-c4.diff`、`results/swiftinterface/2026-11-30-stage1b-c5.diff`、`results/swiftinterface/2026-11-30-stage1b-c6.diff`、`results/swiftinterface/2026-11-30-stage1b-c6b.diff`、`results/swiftinterface/2026-11-30-stage1b-review-v1.diff`、`results/swiftinterface/2026-11-30-stage2-tb0-review-v1.diff`、`results/swiftinterface/2026-11-30-stage2-tb0.diff`、`results/swiftinterface/2026-11-30-stage2-tb0b.diff`、`results/swiftinterface/MacLibrary-after-0e.swiftinterface`、`results/swiftinterface/MacLibrary-after-0f.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c1.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c2.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c3.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c4.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c5.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c6.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-c6b.swiftinterface`、`results/swiftinterface/MacLibrary-after-1b-review-v1.swiftinterface`、`results/swiftinterface/MacLibrary-after-2-tb0-review-v1.swiftinterface`、`results/swiftinterface/MacLibrary-after-2-tb0.swiftinterface`、`results/swiftinterface/MacLibrary-before-0e-7bcbd341.swiftinterface`
- spike のコード（11）: `results/probes/1a7-share-picker-context/main.swift`、`results/probes/1b-c4-detect-denied/main.swift`、`results/probes/1b-category-readback/main.swift`、`results/probes/1b-mm1-spaces/main.swift`、`results/probes/1b-mm9-bundleless-notification/main.swift`、`results/probes/1b-share-then-dialog/main.swift`、`results/probes/1b-share-then-dialog/uitest/ShareThenDialogTests.swift`、`results/probes/2-cd3-icon/main.swift`、`results/probes/2-cd3-icon/uitest/IconScreenshotTests.swift`、`results/probes/2-tm1-named-share/main.swift`、`results/probes/2-tm1-notification/main.swift`
