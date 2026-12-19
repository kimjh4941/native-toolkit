# 段階 7（E）の設計 v2: 公開面の文書の直しを 1.16.0 に入れる

- 記録日: 2026-12-19
- 範囲の決定: 利用者（2026-12-19）。E の文書の直し（E の本体、N13、N32〜N35、N37。N33 はヘッダーの側を直す）を 1.16.0 に入れ、N2・N24・N20・N10 は 1.16.0 の後に回す
- Q1〜Q7 の決定: 利用者（2026-12-19）。すべて推奨どおり（0 章の表）
- ブランチ: `feature/NTKIT-20`（Windows の H は `feature/NTKIT-20-windows` で並んで進む）
- 関連: [項目の表](../plans/2026-12-06-sdk-maintenance-items.md)、[Windows への依頼](../plans/2026-12-14-windows-agent-tasks.md)、[v1](2026-12-19-stage7-e-design-v1.md)、[v1 のレビュー](../reviews/2026-12-19-stage7-e-design-review-v1.md)（v2 を Codex がもう 1 回確かめた分も同じファイルの最後）

## 0. 利用者に決めてもらうこと（決定済み）

承認された範囲の中で決めること（Q1・Q3・Q5）と、範囲の外に広げる提案（Q2・Q4・Q6・Q7）を分ける。2026-12-19 に利用者がすべて推奨どおりで決めた。

| # | 問い | 推奨 | 理由 |
|---|---|---|---|
| Q1 | 中身が変わる配布物の、OS ごとの版 | **中身が変わる OS の patch を上げる。今回は 4 つとも変わるので、4 つとも 2.0.1** | 1.13.0〜1.15.0 の間、Android・Windows の 2.0.0 は同じバイトだった（「同じ版なら同じバイト」）。2.0.0 のまま中身を変えると初めて崩れる。NuGet は id と版で手元に取っておくので、2.0.0 のままでは古いヘッダーが残る。社内の Maven に上げている利用者は、同じ版の上書きを断られる。動きは変わらないので patch |
| Q3 | Android の雛形のリソース（`hello_blank_fragment`、`fragment_native_dialog`） | **TODO のコメントだけ消し、リソースは残す** | AAR のリソースは今すべて公開で、消すと公開面が減る（patch で消すのは SemVer に合わない）。消すのは `resourcePrefix` を付ける N20（次の major）でまとめて |
| Q5 | Android の C ヘッダーに「どの関数が何のエラーを返すか」を書くか | **書かない。エラーの値の意味をヘッダーに書き、どの関数が返すかはガイドの表に任せる**（前の回のご説明から変えた点） | 関数ごとの `@retval` は、ガイドのエラーの表と同じ中身を、照らす検査の無いまま 2 か所目に持つことになり、機能を足すたびに食い違う。iOS・macOS のヘッダーも値の意味だけで、Android もそろう。Windows のヘッダーは今の `@retval` のまま |
| Q2（範囲の外） | 公開のコメントにある設計の番号（`OP-13.`、`NTF-63`、`CLP-05`、`N-7`、`AP-2` など。ヘッダーではおよそ Windows の C ABI 50 行、C++ 45 行、Android 3 行。正確な数と iOS・macOS の公開の DocC は、実装の初めに 3 章の検査の形で数える） | **消す。あわせて、公開ヘッダーに番号の形があれば止める検査を照合に足す** | 承認されたのは N37 の `@brief` だけ。ただ、本文の番号も利用者には意味が無く、タグの後は直せない API リファレンスに出る。設計の記録はタグ `records/*` に残るが、読み手が辿るものではない。規則に書くだけでは守られないので、検査で止める |
| Q4（範囲の外） | Windows の予約の警告のログ（5 分より先なら「落とされうる」。条件が誤り） | **1.16.0 では触らず、ログの項目 N4 と一緒に直す**（v1 から変えた） | 触らなければ 1.16.0 は文書だけの変更になり、Windows で動きの確かめが要らない。ヘッダーは正しい条件に直すので、読み手は誤らない |
| Q6（範囲の外） | ガイドの「in 2.0.0」の文（約 90 か所。「New in 2.0.0」「not checked in 2.0.0」など） | **直さない** | どれも 2.0.1 でも正しい（2.0.1 は動きが同じ）。1.16.0 のリリースノートの「Version」の節に「ライブラリは 2.0.1。2.0.0 からの違いは文書だけ」と書けば、読み手は迷わない |
| Q7（外に出す操作） | `unity-native-plugin` に知らせるか、いつ | **`dist/1.16.0` ができたら、ファイル名が 2.0.1 に変わることを知らせる。そのときに改めて許可をいただく。unity の確かめはリリースの関門にしない** | ファイル名に版が入っている（`windows-native-toolkit-capi-2.0.1.dll` など）ので、向こうの差し替えと `.meta` に響く。動きは変わらないので、確かめを待つ理由は無い |

## 1. 守ること

1. **宣言を変えない。** 直すのはコメントと版の番号だけ。6 章の差分の関門で確かめる（照合だけでは足りない: 1.15.0 と比べず、Swift・リソースを見ない）
2. **動きを変えない。** 例外は Q1 の版の番号だけ
3. **書くのは確かめた事実だけ。** 元は、K で書いて検査を通したガイドと、実装。**ガイドと実装が違う所や、確かめられない所を見つけたら、その欄・関数は書かずに知られた抜けの一覧に残し、利用者に知らせる**（タグの前に決める）
4. **公開ヘッダーは ASCII だけ**（C ABI の照合が見る）。Windows の C++ の照合（`check_cpp_api_contract.py`）は `@retval` と説明の有無もコメントから読むので、これも通す
5. **書き方は OS の規則に合わせる**（`mac.md`・`ios.md` の「C（C ABI の公開ヘッダ）」、`windows.md` の Doxygen）
6. **知られた抜けを無くす。** 直したら `website/api-known-gaps-*.txt` の行を消す。空になったファイルは消し、`website/api-roots.json` の `known_gaps` も消す（`build_api.py` は、キーが無ければ抜けを 1 つでも見つけると止まる。自己テストは今のまま通る）

## 2. OS ごとの直し

### 2.1 Android

| 項目 | 何を | 件数・場所 |
|---|---|---|
| N13 | 関数の説明（何をするか、出力の引数、読み取りの関数は NULL や範囲外のとき何を返すか） | 118 |
| N13 | 構造体の欄（`struct_size`・`reserved*` を含む）、typedef、構造体、マクロ | 66・25・9・4 |
| N13・Q5 | エラーの列挙の値に意味を 1 行ずつ（0〜5 は全機能で同じ。6 以降は機能ごと） | 5 つのヘッダー |
| N37 | `Dialog.h` の `@brief`「Dialogs.」を中身の 1 文に | 1 |
| Q2 | 設計の番号 | 3 行 |
| E | `strings.xml`・`fragment_native_dialog.xml` の TODO のコメント（Q3） | `android_library/src/main/res/` |
| E | サンプルの `data_extraction_rules.xml` の雛形のコメントを、サンプルが何を預けるかの説明に | `AndroidLibraryExample/app/src/main/res/xml/` |
| 規則 | `android.md` に「C（C ABI の公開ヘッダ）」の節（`mac.md` と同じ形。照合のスクリプトの名前と Q5 の書き方だけ Android に） | N13 の「規則が無い」 |

`Common.h` は Windows の `Common.h` と宣言が同じ（照合が見る）。コメントも Windows の側に合わせ、OS で違う所（`ntk_last_system_code` は Android では常に 0）だけ書き分ける。

### 2.2 iOS

| 項目 | 何を | 場所 |
|---|---|---|
| E | `update` の DocC に、要求の識別子は `identifier` で、`content.id` は使わないこと（ガイドと同じ） | `IosNotificationManager.swift:331` |
| E | `registerCategory`・`removeCategory` の DocC（callback と `async` の両方）: 今は「登録された後」「消された後」に完了すると書いているが、実装は書き込んで読み返した後に完了し、読み返しで変更が見えなくてもログに書くだけで完了する（失敗を返さない）。「書き込みと読み返しが終わった後。反映は保証しない」に直す | `IosNotificationManager.swift:694` ほか、`NotificationCategoryQueue.swift:125・166` |
| Q2 | 公開の DocC の設計の番号 | 実装の初めに数える |

### 2.3 macOS

| 項目 | 何を | 場所 |
|---|---|---|
| N13 | C ヘッダーの構造体の欄 | 118 |
| N32 | エラーの列挙の説明「The numbers are those of every OS (scripts/c_abi_error_numbers.json)」を、macOS の値であること（Windows は同じ名前でも番号が違うことがある）に。誤ったファイルの場所も消す | `Clipboard.h`・`Dialog.h`・`Notification.h`・`Share.h` |
| N35 | 貼り付けボタンの DocC: 一般の貼り付け板が空のときに作ると、無効のまま戻らない | `PasteButtonFactory.swift:18`、`MacClipboardManager.swift:62` |
| E | `update` の DocC: 置き換わる要求の識別子は `content.id` で、`identifier` は使わない。同じ値を渡す | `MacNotificationManager.swift:444` |
| E | `registerCategory`・`removeCategory` の DocC: 読み返したときに変更が見えなければ `invalidCategory`（`isCategoryNotReadBack`）で失敗し、変更はそれでも効いていることがある | `MacNotificationManager.swift:631・666` |
| E（ガイド） | 移行の手引きに「利用者がすること」: 自分の `os.Logger` で書くログ、`ClipboardLog` を使っていた所の秘密の値は自分で伏せる、アプリの bundle id を変えない、古いアプリのコピーを別の場所に残さない | `guide/macos/migrate-2-0.md`（en・ja・ko） |
| E（ガイド） | 通知の注（第 1 部 MP1-12）: 集中モードではバナーが出ない、許可に答える前にアプリが終わると拒否になる | `guide/macos/notification.md`（en・ja・ko） |
| Q2 | 公開の DocC と C ヘッダーの設計の番号 | 実装の初めに数える |

ガイドの 2 行は配布物に入らない（タグの後も文書の改訂で直せる）が、E の本体なのでここで行う。MM-1 の注は K で `dialog.md` に書き済み。macOS の終わりの記録 18 の「食い違いのログ」（`identifier` と `content.id` が違うときのログ）は、ログを足すのは動きの変更なので入れず、N4 に書き足す。

### 2.4 Windows（ファイルは Mac で直す）

| 項目 | 何を | 件数・場所 |
|---|---|---|
| N13 | C ABI のヘッダーの抜け | 36（欄 14、typedef 9、引数の警告 5 件（足りない引数 6）、マクロ 4、関数 4） |
| N13 | C++ のヘッダーの抜け | 60（欄 42、関数 17、構造体 `CopyControl<false>` 1） |
| N33 | 読む 5 つの操作（`Clipboard.h:254・276・297・323・345`）の `@retval Empty` と `@retval FormatUnavailable` を実装に合わせる: その形式が無ければ、空でも `FormatUnavailable`。形式はあるが中身を取れなければ `Empty`。C ABI の `NTK_CLIPBOARD_ERROR_EMPTY`・`FORMAT_UNAVAILABLE` の説明も同じに | `WindowsLibrary`・`WindowsLibraryCApi` の `Clipboard.h` |
| N34 | `Schedule` の説明を Microsoft の文書に合わせる（予定の時刻に PC が切れていて、その後 5 分を超えて切れたままだと捨てられる）。過ぎた時刻は OS が断る（`HResultFailure`）。`CancelScheduled` に、tag と group を両方空にすると予約がすべて消えることを書く。C ABI の同じ関数も | `Notification.h` |
| N37 | C の 3 つの `@brief` から設計の番号を消す。`BuildStamp.h` に `@file`・`@brief` を足す | |
| Q2 | 本文の設計の番号 | C ABI 50 行、C++ 37 行 |

警告のログ（`WarnIfOutsideDeliveryWindow`）は Q4 のとおり触らない。

## 3. 規則と検査に足すこと

- `android.md` の節（2.1）
- Q2 を採るなら: `common.md` の公開面の節に「公開の宣言のコメント（ヘッダー・DocC・KDoc）に設計の番号を書かない。決まりは中身を文で書く」。検査は、照合が共有する `scripts/common/` の関数に足し、4 つの C ABI の照合と C++ の照合から呼ぶ（公開ヘッダーで `\b[A-Z][A-Z0-9]{0,3}-\d+\b` の形が出たら FAIL。`N-7` のような 1 文字の接頭辞も拾う。`UTF-8` のように番号でない語は、検査の中の短い除外の一覧に置く）。自己テストに `N-7`・`CLP-141`・`UTF-8`（通る）を入れる。DocC は検査の外（Swift のソースのどこが公開かを見分けるのは重いので、規則とレビューで守る）

## 4. 版を 2.0.1 にする（Q1）

| 対象 | 場所 |
|---|---|
| Android | `android/gradle.properties:26`、`AndroidLibraryExample/releaseProbe/build.gradle.kts:30`、`android_library_capi/.../Common.h:29-33` |
| iOS | `IosLibraryCApi/include/NativeToolkitC/Common.h:35-39`、2 つの `project.pbxproj` の `MARKETING_VERSION`（16 か所） |
| macOS | `MacLibraryCApi/include/NativeToolkitC/Common.h:35-39`、2 つの `project.pbxproj` の `MARKETING_VERSION`（16 か所） |
| Windows | `WindowsLibraryCApi/include/NativeToolkitC/Common.h:33-37`、`WindowsLibrary/include/NativeToolkit/BuildStamp.h:19-21`（上げないと `build_windows_library_dll.ps1` が `2.0.1` を拒む）。`.rc` は組み立てのスクリプトが、nuspec は `nuget pack -Version` が書き直すので触らない |
| Doxygen | 5 つの `Doxyfile` の `PROJECT_NUMBER` |
| 版を固定したテスト | iOS・macOS の `CommonEntryTests.swift:17`（`0x020000`）、iOS の `CApiRoundTripUITests.swift:20・50`、macOS の `EntryFoundationTests.swift:112`（`"2.0.0"`） |
| 版を固定したランナーと自己テスト | `scripts/mac/mac_ui_runner.py:4500`（4870・4978 で照らす）、`scripts/mac/tests/test_mac_ui_runner.py:4649`、`scripts/mac/tests/test_build_mac_library_xcframework.py:58・124`、`scripts/ios/tests/test_ios_capi_runner.py:425・472・483`、`scripts/android/tests/test_check_c_abi_contract_android.py:346`（本物の Windows の `Common.h` の `0x020000` を書き換える変異） |
| iOS・macOS の照合と付録 A | `check_c_abi_contract_ios.py:954`（macOS も同じ）は、ヘッダーの前処理の行（版の `#define` の値を含む）を設計書の付録 A と比べる。付録は閉じた課題の設計書にある。**版の値は付録と比べないように照合を直す**（版の部品と `NTK_VERSION` が合っていることは、今の検査が見る）。版を上げるたびに閉じた設計書を書き換えずに済み、宣言の正本をヘッダーに移す N31 の向きとも合う。自己テストを合わせて直す |
| サイト | `website/release.json` は、リリースのステップ 3 の前に `set_release.py` が配布物から作る。手では直さない |

**固定した版は、版を変えるたびに壊れる。** テストは `NTK_VERSION_*` や framework の `CFBundleShortVersionString` から期待値を作る形に、ランナーと自己テストは今のヘッダーから版を読む形に直す。次の版からは版の行を変えるだけで済む。

この決定は、版の決め方の方針がまだ無い（N3）ので、その先例として N3 に書き足す: 「動きを変えずに中身が変わった OS は patch を上げる」。

## 5. 順番（Windows 側・配布物）

1. Mac で E と版を入れ、OS ごとに中身を見せてコミットし、`feature/NTKIT-20` に push する
2. **Windows 側への新しい依頼**を書き、利用者から Windows の agent に伝えてもらう（依頼の文書を書き換えるだけでは、作業中の agent は読まない）。中身: H の中で `feature/NTKIT-20` を `git merge` で取り込む。ふつうと ASan の構成で組み、照合 2 本と全件のテストを流す。版の変更で止まる所が Windows にあれば知らせる
3. H と E が両方 `feature/NTKIT-20` に入ったら、Windows のソースをそこで止める。Windows 側が `-LibraryVersion 2.0.1` で `dist/1.16.0/windows` を組む（依頼の 5 章で 1.16.0 まで延ばした `build_windows_library_dll.ps1` の確かめも、ここで行う）
4. Mac で `dist/1.16.0` の Android・iOS・macOS を組む
5. この後で Windows のソースを変えたら、Windows の配布物を組み直す（`check_windows_dist.py` の `source` が古い組み立てを止める）
6. リリースの手順（ステップ 3 で `set_release.py` → 照合）

sdk-maintenance の README と項目の表は Mac の側だけが直す（Windows 側は H の結果を `memory-sanitizers/` に書く）。

## 6. 確かめ

| 確かめ | 合格 |
|---|---|
| **差分の関門**（宣言と動きを変えていない） | 製品のソースとリソース（`android/`・`ios/`・`mac/`・`windows/` のうち、テストとサンプルを除くもの）を、タグ 1.15.0（`4eca7e3f`）と今で、変えたファイルごとにコメントを除いて比べる（C・C++・Swift は `//` と `/* */`、XML は `<!-- -->`）。残る差分が 4 章の版の行だけ。テスト・ランナー・照合の変更はこの関門の外で、自己テストとレビューで見る。加えて、組んだ Android の AAR の `R.txt` が `dist/1.15.0` と同じ、iOS・macOS の `.swiftinterface` が `dist/1.15.0` と同じ（版の行を除く） |
| 公開面の照合 5 本 | 終わりの値 0、FAIL 0（`symbols` の SKIP は許す）。Q2 を採れば、番号の検査も通る |
| API リファレンス | `build_api.py make --version 1.16.0 --out <空の場所> --only android/c --only ios/c --only mac/c --only windows/cpp --only windows/c --any-tools` が通り、`known_gaps` がどこにも残らない（1 章の 6）。手元の Doxygen は CI と版が違いうるので、リリースの PR の `site-build`（`api`）でも通ることを関門にする（リリースの手順のとおり） |
| DocC | 同じ `build_api.py` の iOS・macOS（`--only ios/swift --only mac/swift`）が通る |
| テスト | 版を読む形にしたテスト: iOS・macOS の C ABI の単体テスト（`CommonEntryTests`・`EntryFoundationTests`）、Android の `android_library_capi_test` の `CommonTest`、関係するスクリプトの自己テスト（`test_build_api.py`、`test_build_mac_library_xcframework.py`、`test_ios_capi_runner.py`、照合の自己テスト）。iOS の UI テスト（`CApiRoundTripUITests`）は、版の行を変えるだけなので、リリースの全件で流す |
| 組み立て | Android の `android_library_capi`・`android_library`（`assembleRelease`）。iOS・macOS は照合の `--require-compile` |
| Windows | 5 章の 2 |
| マニュアル | `verify_manual.sh` が 0 件 |
| 文の正しさ | 別のモデルのレビュー（OS ごとに、書いたコメントとガイドの文を、実装とガイドに照らす） |

## 7. 順番と見込み

| 順 | 中身 | 見込み |
|---|---|---|
| 1 | Q1〜Q7 の答えでこの設計を直す | — |
| 2 | Android（N13 が大半）と `android.md` | 半日 |
| 3 | macOS・iOS（DocC・ヘッダー・ガイド 3 言語） | 3〜4 時間 |
| 4 | Windows のヘッダー | 2〜3 時間 |
| 5 | 版と、版を読む形のテスト・ランナー（Q1） | 2〜3 時間 |
| 6 | Q2 の番号と検査 | 1〜2 時間 |
| 7 | 確かめ・レビュー・記録 | 半日 |

合わせて 2 日半ほど。コミットは OS ごとに分け、それぞれ中身を見せてから行う。結果は `results/<日付>-stage7-e-result.md` に書き、項目の表の E・N13・N32〜N35・N37 を「済み」に、N4 と N3 に書き足す。

## v1 のレビューの反映

| 指摘 | 反映 |
|---|---|
| Codex 1（空の一覧を自己テストが拒む） | 1 章の 6: 空になったら一覧とキーを消す |
| Codex 2・3、サブエージェント C5（版を固定したテスト・ランナー、`BuildStamp.h`） | 4 章の表と、版を読む形に直すこと |
| Codex 4（`--out` が要る） | 6 章 |
| Codex 5、サブエージェント B3（ステップ 3 は組まない、`set_release.py`） | 5 章・4 章 |
| Codex 6・11（件数・呼び出しの数・番号の理由） | 0 章・2.4。警告は Q4 で触らないことにした |
| Codex 7（照合の保証の書きすぎ） | 1 章の 1・4、6 章の差分の関門 |
| Codex 8（N33 は 5 つの操作と 2 つの値） | 2.4 |
| Codex 9（iOS の `update`） | 2.2 |
| Codex 10、サブエージェント C2（移行の手引き・MP1-12 の注が残っている） | 2.3。v1 と前の回のご説明で「K で済み」としたのは誤りで、済んでいたのは MM-1 の注だけ |
| サブエージェント A1（宣言を変えないことの証明） | 6 章の差分の関門 |
| サブエージェント B1（Q1 の理由、OS ごと） | Q1 |
| サブエージェント B2（unity） | Q7 |
| サブエージェント B4（リリースノート、「in 2.0.0」） | Q6 |
| サブエージェント B5（範囲の外を明示） | 0 章を範囲の中と外に分けた |
| サブエージェント B6（Q4 を後に回す選択肢） | Q4 の推奨を変えた |
| サブエージェント B7（`@retval` の複製、規則だけでは守られない） | Q5、3 章の検査 |
| サブエージェント C1（違いを見つけたとき） | 1 章の 3 |
| サブエージェント C3（README の衝突） | 5 章の最後 |
| サブエージェント C4（`site-build`、テストの名前） | 6 章 |
| v2 の確かめ 8（付録 A の版、変異テスト・ランナーの自己テスト） | 4 章の表に 2 行 |
| v2 の確かめ 9（iOS の `registerCategory` の DocC が反映を約束している） | 2.2 |
| v2 の確かめ 10（差分の関門が照合の変更を拒む） | 6 章: 関門は製品のソースとリソースだけ |
| v2 の確かめ 11（`N-7` を拾えない） | 3 章の形と除外の一覧 |
| v2 の確かめ 12（`## 0.1` の番号） | 見出しから番号を外した |
