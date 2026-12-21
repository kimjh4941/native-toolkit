# 段階 7（E）の設計 v1 のレビュー

- 記録日: 2026-12-19
- 対象: [設計 v1](../designs/2026-12-19-stage7-e-design-v1.md)
- レビュアー: Codex（事実をソースに照らす）、Claude のサブエージェント（計画の筋）。見る所が違うので 2 本にした
- 反映: [設計 v2](../designs/2026-12-19-stage7-e-design-v2.md) の「v1 のレビューの反映」

## Codex

1. **A：一覧を空にすると自己テストが失敗する（設計26・122行）。** `build_api.py`は未登録の抜け・修復済みの古い行で停止し、空一覧も許します（build_api.py:229（`website/scripts/build_api.py:229`））。一方、test_build_api.py:262（`website/scripts/tests/test_build_api.py:262`）は一覧が非空であることを要求します。**修正：空一覧を許すテスト変更を追加する。** このテストはリリース必須検査に含まれます。

2. **A：版テストはマクロ由来ではない（設計107行）。** 次の固定値が2.0.1への更新後に失敗します。**修正：版更新の対象へ追加する。**
   - iOS CommonEntryTests.swift:17（`ios/IosLibraryCApiTests/CommonEntryTests.swift:17`）、macOS CommonEntryTests.swift:17（`mac/MacLibraryCApiTests/CommonEntryTests.swift:17`）：`0x020000`
   - CApiRoundTripUITests.swift:20（`ios/IosLibraryCApiUITests/CApiRoundTripUITests.swift:20`）、同50行：`0x020000`を含む文字列
   - EntryFoundationTests.swift:112（`mac/MacLibraryCApiTests/EntryFoundationTests.swift:112`）：実フレームワーク版が`"2.0.0"`

3. **A：版変更に追随すべきランナー・自己テストも不足（設計4章）。** mac_ui_runner.py:4500（`scripts/mac/mac_ui_runner.py:4500`）は更新後の版を2.0.0に固定し、4870・4978行で照合します。test_build_mac_library_xcframework.py:58（`scripts/mac/tests/test_build_mac_library_xcframework.py:58`）は実ヘッダーをコピーし、124行では2.0.1を不一致と期待します。test_ios_capi_runner.py:425（`scripts/ios/tests/test_ios_capi_runner.py:425`）も実ヘッダーをコピーし、472・483行で2.0.0の引数・出力名を期待します。**修正：現在版を取得する方式にするか、期待値を更新する。**

4. **A：API検証コマンドが引数不足（設計122行）。** build_api.py:311（`website/scripts/build_api.py:311`）で`--out`は必須です。**修正：新規または空の出力先を指定する。**

5. **A：リリース工程の説明が誤り（設計105・129行）。** release/workflow.md:37（`agent-rules/workflows/release/workflow.md:37`）のステップ3は配布物を組まず、4 OS分が既に存在することを要求します。38行で`set_release.py`から`release.json`を生成し、手編集も禁じています。**修正：「事前に配布物を作り、ステップ3で版情報を生成・検査する」に変更する。**

6. **A：Windows C++ヘッダーの設計番号は28行ではなく37行（設計86行）。** Clipboard 11、Dialog 15、Notification 11行です。通常の`//`見出し3行（Clipboard.h:229（`windows/WindowsLibrary/include/NativeToolkit/Clipboard.h:229`）、407・443行）を除いてもDocコメント34行です。Android 3行・Windows C 50行は一致します。**修正：数えるコメントの種類を明記して訂正する。**

7. **B：検査器の保証を広く書きすぎている（設計21・24行）。** C ABIの宣言解析はコメントを除去しますが、C++検査器はコメントの`@retval`:423（`scripts/windows/check_cpp_api_contract.py:423`）と説明の有無:478（`scripts/windows/check_cpp_api_contract.py:478`）を検査します。また全署名・構造体配置の固定やASCII検査はしません。ASCII検査はC ABI側です（Windows C検査器:297（`scripts/windows/check_c_abi_contract_windows.py:297`））。**修正：C ABIとC++の検査範囲を分け、宣言不変は差分でも確認する。**

8. **B：Clipboardの修正範囲が曖昧（設計82行）。** 誤記はClipboard.h:254（`windows/WindowsLibrary/include/NativeToolkit/Clipboard.h:254`）だけでなく276・297・323・345行にもあり、対になる`FormatUnavailable`の「何か入っている場合」という説明も誤りです。実装は形式なし→`FormatUnavailable`、形式あり・取得ハンドルNULL→`Empty`です（WindowsClipboardCore.cpp:202（`windows/WindowsLibrary/src/Clipboard/WindowsClipboardCore.cpp:202`）、208行ほか）。**修正：5操作の両`@retval`とC ABI列挙の両値を対象にする。**

9. **B：iOSの`update` DocCが十分という判断は誤り（設計60行）。** IosNotificationManager.swift:331（`ios/IosLibrary/IosLibrary/Notification/IosNotificationManager.swift:331`）には`content.id`を使わない説明がありません。417行の説明は`Schedule`用です。実装はNotificationRepositoryImpl.swift:116（`ios/IosLibrary/IosLibrary/Notification/Data/Repository/NotificationRepositoryImpl.swift:116`）で`identifier`を使います。**修正：`update`にも明記する。** 「読み返し失敗が無い」は「失敗を返さない」が正確です。実際には読み返し不一致をログ出力（`ios/IosLibrary/IosLibrary/Notification/Data/Repository/NotificationCategoryQueue.swift:166`）します。

10. **B：E本体の移行説明が作業表から抜けている。** 元の終わりの記録:70（`artifact/topics/macos-c-abi/results/2026-12-06-macos-c-abi-closing.md:70`）は、自前の`os.Logger`・`ClipboardLog`利用者の秘匿処理、bundle ID維持、古いコピーを残さないことを要求しています。現行移行ガイド:13（`website/src/content/docs/guide/macos/migrate-2-0.md:13`）には利用者の具体的作業が揃っていません。**修正：残件を作業表へ追加する。** MM-1の未検証注は既にdialog.md:520（`website/src/content/docs/guide/macos/dialog.md:520`）にあるため、対応済みとして記録できます。

11. **C：件数・参照理由の小さな誤記。**
   - known-gaps総数はAndroid **222**、macOS **118**、Windows C **36**、C++ **60**で一致。ただし「引数5」は警告5行・不足引数6個（windows-c.txt:28（`website/api-known-gaps-windows-c.txt:28`））、「クラス1」は構造体`CopyControl<false>`（windows-cpp.txt:33（`website/api-known-gaps-windows-cpp.txt:33`））。**表記を訂正する。**
   - 警告の呼び出しは2か所でなくWindowsNotificationManager.cpp:615（`windows/WindowsLibrary/src/Notification/WindowsNotificationManager.cpp:615`）の1か所。**定義と1呼び出しの削除に訂正する。**
   - iOSの「`///`37行」は対象・検索条件が不明。**集計条件を示すか件数を削除する。**
   - Lで番号を「辿れなくなる」は誤り。artifact/README.md:95（`artifact/README.md:95`）は保存タグを残し、116行に検索方法があります。**公開文書から番号を外す理由と、履歴の保存を分けて説明する。**

12. **B：版設定の一覧を具体化する（設計4章）。** 現在の設定箇所は以下です。特に`BuildStamp.h`を上げないと、Windowsビルド:239（`scripts/windows/build_windows_library_dll.ps1:239`）が`-v 2.0.1`を拒否します。**下表と指摘2・3の固定値を変更対象へ明記する。**

| 対象 | 設定箇所（リポジトリ相対、行番号） |
|---|---|
| Android | `android/gradle.properties:26`、`android/AndroidLibraryExample/releaseProbe/build.gradle.kts:30`、`android/android_library_capi/src/main/cpp/include/NativeToolkitC/Common.h:29–33` |
| iOS | `ios/IosLibraryCApi/include/NativeToolkitC/Common.h:35–39` |
| iOS Xcode | `ios/IosLibrary/IosLibrary.xcodeproj/project.pbxproj:350,384,572,590,615,639`、`ios/IosLibraryCApi/IosLibraryCApi.xcodeproj/project.pbxproj:655,696,719,736,760,783,805,829,845,863` |
| macOS | `mac/MacLibraryCApi/include/NativeToolkitC/Common.h:35–39` |
| macOS Xcode | `mac/MacLibrary/MacLibrary.xcodeproj/project.pbxproj:253,287,472,487`、`mac/MacLibraryCApi/MacLibraryCApi.xcodeproj/project.pbxproj:794,834,876,895,915,936,956,975,994,1013,1027,1043` |
| Windows | `windows/WindowsLibraryCApi/include/NativeToolkitC/Common.h:33–37`、`windows/WindowsLibrary/include/NativeToolkit/BuildStamp.h:19–21`、`windows/WindowsLibraryCApi/WindowsLibraryCApi.rc:10,11,28,33` |
| NuGet | `scripts/windows/nuget/NativeToolkit/NativeToolkit.nuspec:6`、`scripts/windows/nuget/NativeToolkitCApi/NativeToolkit.CApi.nuspec:6` |
| Doxygen | 各51行：`android/android_library_capi/Doxyfile`、`ios/IosLibraryCApi/Doxyfile`、`mac/MacLibraryCApi/Doxyfile`、`windows/WindowsLibrary/Doxyfile`、`windows/WindowsLibraryCApi/Doxyfile` |
| サイト | `website/release.json:4–7`（配布物から生成） |

`.vcxproj`群にSDK自身の2.0.0設定はありません。WindowsLibrary.vcxproj:3（`windows/WindowsLibrary/WindowsLibrary.vcxproj:3`）などの`CppWinRT.2.0.250303.1`は依存ライブラリの版です。`.rc`はビルドスクリプトが書き直し、nuspecの版は`nuget pack -Version`で上書きします。
## サブエージェント

### A

- **A1.** 6 章の確かめでは「宣言を 1 文字も変えない」を証明できない。照合 5 本は 1.15.0 と比べない（両側をそろえた変更、引数の名前、照合が見ない箇所は通る）。Swift の公開 API、Windows の `.cpp`（Q4）、Android のリソースは照合の外。直し: タグ 1.15.0（`4eca7e3f`）とのコメントを除いた差分が版の行（と Q4）だけであることを関門にする。Swift は `.swiftinterface`、Android は AAR の `R.txt`・`public.txt` を `dist/1.15.0` と比べてもよい

### B

- **B1.** Q1（2.0.1）は妥当だが理由を差し替える。`dist/1.13.0→1.14.0→1.15.0` の Android・Windows の 2.0.0 は同じバイト（`diff -rq` が空）で、「同じ版なら同じバイト」が守られてきた。2.0.0 のまま変えると初めて崩れる。NuGet の理由は正しい。Gradle の理由は弱い（`dist/<製品の版>/android/m2` はファイルのリポジトリで、キャッシュしない。言えるのは社内の Maven で上書きを断られること）。xcframework は置いて使うだけ。版は OS ごとに独立なので「中身が変わる OS だけ patch を上げる」と書き、N3 の先例として記録する
- **B2.** `unity-native-plugin` への影響が無い。2.0.1 で配布物のファイル名がすべて変わる（Unity 側の差し替え、`.meta`、`DllImport` の名前やコピーのスクリプト）。知らせる時期、unity の確かめを関門にするかを問う
- **B3.** 誰がいつ `dist/1.16.0` を組むかが無い。リリースのステップ 3 は組まない。順番を書く（E・H・版が入る → Windows のソースを凍結 → Windows 側が `-LibraryVersion 2.0.1` で組む → Mac で 3 つの OS → 以後 Windows のソースを変えたら組み直す）。依頼の文書を書き換えるだけでは作業中の Windows の agent は読まないので、利用者から伝える新しい依頼にする
- **B4.** 1.16.0 のリリースノートの「Version」の節に何を書くか。ガイドの「in 2.0.0」の文（「Not expected in 2.0.0」など）を 2.0.1 でどうするか。範囲の外なので利用者に問う
- **B5.** 承認された範囲を超えるものを 0 章で明示する: Q2 の 4 つの OS の公開コメント全体（承認は N37 の Windows の C の `@brief` だけ）、iOS（Q1・Q2 のためだけ）、`common.md` の規則、Q1、Q4（動きを変える唯一のもの）、Android の関数ごとの `@retval`（N13 の本文にはあるが、222 より大きく、事実の誤りが最も入りやすい）
- **B6.** Q4 に「1.16.0 では触らず N4（ログ）と一緒に後で」の選択肢が無い。選べば 1.16.0 は文書だけになる
- **B7.** Android の関数ごとの `@retval` は、ガイドのエラーの表と同じ中身を照合なしに 2 か所目に書く複製になり、腐る。(a) ヘッダーには値の意味だけを書き、どの関数が何を返すかはガイドに任せる、か (b) 照らす検査を後の項目に立てる。Q2 の規則も、書くだけでは守られないので、公開ヘッダーで `\b[A-Z]{2,4}-\d+` を止める検査を併記する

### C

- **C1.** 1 章の 3（違いは直さず知らせる）と 6（一覧を空にする）がぶつかる。違いを見つけたときの扱いを、タグの前に決めておく
- **C2.** E には設計で扱わない部分がある（移行の手引きの「利用者がすること」、MM-1 の注、終わりの記録の 18 の「食い違いのログ」）。K で済んだのか、別に回すのかを書く
- **C3.** sdk-maintenance の README は Windows 側も直すので、片側だけが直すと決める
- **C4.** `--any-tools` の手元の Doxygen と CI の固定した Doxygen では見つける抜けが違いうる。PR の `site-build` でも確かめる、と書く。Android のテストを名前で書く
- **C5.** 4 章に C++ の `BuildStamp.h`（`NATIVETOOLKIT_VERSION_*`）が無い
- **C6.** Q3 の推奨は妥当

## v2 の確かめ（Codex、2 回目）

A残件があります。以下、`yes` は追加修正不要です。ファイルは変更していません。

1. **A／v1 Codex 1：yes。** 空一覧を残さず、ファイルとキーを削除する方針で解消。v2:29（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:29`）

2. **A／v1 Codex 2：yes。** 指摘されたSwiftテストの固定値を更新対象に追加。v2:97（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:97`）

3. **A／v1 Codex 3：no。** 指摘済みのファイルは追加されたが、別の自己テストが不足。修正は8参照。v2:98（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:98`）

4. **A／v1 Codex 4：yes。** API生成コマンドに空の出力先を追加。v2:122（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:122`）

5. **A／v1 Codex 5：yes。** 配布物の事前ビルド→版情報生成という順序に修正。v2:109（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:109`）

6. **A／v1 Codex 6：yes。** Windows C++の設計番号を37行に訂正。v2:79（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:79`）

7. **A／v1 サブエージェント A1：no。** 比較対象の配布物は存在するが、差分関門の許容範囲に矛盾が残る。修正は10参照。v2:120（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:120`）

8. **A：4章の版更新表はまだ不足。** iOS・macOSは付録Aのマクロ値とも厳密比較するため、ヘッダーだけ2.0.1にするとFAILすることをメモリ上で再現した。比較処理:954（`scripts/ios/check_c_abi_contract_ios.py:954`）、iOS付録:1009（`artifact/topics/ios-c-abi/designs/2026-11-03-ios-c-abi-c-abi-design-part2.md:1009`）、macOS付録:940（`artifact/topics/macos-c-abi/designs/2026-11-29-macos-c-abi-c-abi-design-part2.md:940`）。また、macランナー自己テスト:4649（`scripts/mac/tests/test_mac_ui_runner.py:4649`）と、実Windowsヘッダーの旧版文字列を要求するAndroid検査自己テスト:346（`scripts/android/tests/test_check_c_abi_contract_android.py:346`）も不足。**修正：付録の版比較方針と、関連する固定値・変異テストの追随を表へ追加する。** AndroidのCommonTest:7（`android/android_library_capi_test/src/main/cpp/tests/CommonTest.cpp:7`）は既にマクロ由来。`windows/*Test*`には追加更新が必要な版固定アサーションは見つからなかった。

9. **A：iOSの「現行DocCと合っている」は誤り。** 読み返し不一致でもログ後に完了する点は正しいが、DocCは「登録された後」「削除された後」と成功を保証している。実装:125（`ios/IosLibrary/IosLibrary/Notification/Data/Repository/NotificationCategoryQueue.swift:125`）、不一致処理:166（`ios/IosLibrary/IosLibrary/Notification/Data/Repository/NotificationCategoryQueue.swift:166`）、DocC:694（`ios/IosLibrary/IosLibrary/Notification/IosNotificationManager.swift:694`）。**修正：callback・async双方を「書込み・読み返し処理の完了。反映は保証しない」に修正対象として追加する。**

10. **B：コメント除去後の差分関門が、予定された検査器変更を拒む。** 許容差分が版・テスト・ランナーだけなので、3章で追加する検査器の実装が通らない。v2:86（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:86`）、v2:120（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:120`）。**修正：SDKソース・リソースの不変検査と、検査器自身の変更レビューを分ける。** 配布物比較は実施可能で、1.15.0には公開Swift interfaceがiOS 3個・macOS 2個、両AARに`R.txt`が存在する。

11. **B：Q2の正規表現は設計番号を取りこぼす。** 先頭を2文字以上に限定しており、実在する`N-7`を検出できない。v2:86（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:86`）、Notification.h:234（`windows/WindowsLibrary/include/NativeToolkit/Notification.h:234`）。**修正：1文字の接頭辞も対象にし、`N-7`の自己テストを追加する。**

12. **C：機械照合で1件FAIL。** 末尾の`## 0.1`が章番号逆行になる。v2:144（`artifact/topics/sdk-maintenance/designs/2026-12-19-stage7-e-design-v2.md:144`）。**修正：冒頭へ移動するか、番号なし見出しにする。**

13. **C／確認済み：`known_gaps`削除の説明は正しい。** キーなしは空集合となり、検出した抜けが1件でもあれば停止する。build_api.py:229（`website/scripts/build_api.py:229`）。キー削除をメモリ上で反映し、`TheRealTable`の2テストはPASSした。test_build_api.py:261（`website/scripts/tests/test_build_api.py:261`）。check_site.py:174（`website/scripts/check_site.py:174`）にも削除ファイルへの依存はない。他スクリプトの必須参照も見つからず。**修正不要。ただし生成・サイト検査全体は未実行。**

14. **C／確認済み：2.3・Windows・リリース生成の説明は妥当。** macOSの移行作業・通知注は終わりの記録:70（`artifact/topics/macos-c-abi/results/2026-12-06-macos-c-abi-closing.md:70`）に残件としてあり、現行3言語ガイドにも不足している。Windowsの形式なし→`FormatUnavailable`、取得ハンドルNULL→`Empty`は5操作とも実装どおり。WindowsClipboardCore.cpp:202（`windows/WindowsLibrary/src/Clipboard/Data/WindowsClipboardCore.cpp:202`）。`set_release.py`は実在し、`dist/<版>`の配布物名から版を読む。set_release.py:35（`website/scripts/set_release.py:35`）。**修正不要。**

v2固有の新規Aは確認できませんでした。8・9は今回新たに検出した、v1から継続する漏れです。