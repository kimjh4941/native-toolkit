# 段階 7（E）の設計: 公開面の文書の直しを 1.16.0 に入れる

- 記録日: 2026-12-19
- 範囲の決定: 利用者（2026-12-19）。E の文書の直し（E の本体、N13、N32〜N35、N37。N33 はヘッダーの側を直す）を 1.16.0 に入れ、N2・N24・N20・N10 は 1.16.0 の後に回す
- ブランチ: `feature/NTKIT-20`（Windows の H は `feature/NTKIT-20-windows` で並んで進む）
- 関連: [項目の表](../plans/2026-12-06-sdk-maintenance-items.md) の E・N13・N32〜N35・N37、[Windows への依頼](../plans/2026-12-14-windows-agent-tasks.md)

## 0. 利用者に決めてもらうこと

| # | 問い | 推奨 | 理由 |
|---|---|---|---|
| Q1 | ヘッダーと DocC が変わる配布物の、OS ごとの版 | **4 つの OS とも 2.0.1 にする** | 1.15.0 の 2.0.0 と中身の違う配布物に同じ番号を付けると、NuGet・Gradle のキャッシュが版の番号で取るので、利用者の手元で古いヘッダーが残る。動きは変わらないので、上げるのは patch |
| Q2 | 公開のコメントに書かれた設計の番号（`OP-13.` `NTF-63` `AP-2` など） | **公開ヘッダーと公開の DocC から消し、規則に「書かない」と足す** | 利用者には意味が無く、サイトの API リファレンスにそのまま出る。設計書は L で畳むと消えるので、番号は辿れなくなる |
| Q3 | Android の雛形のリソース（`hello_blank_fragment`、`fragment_native_dialog`） | **TODO のコメントだけ消し、リソースは残す** | AAR のリソースは今すべて公開で、消すと公開面が減る（2.0.1 の patch で消すのは SemVer に合わない）。消すのは `resourcePrefix` を付ける N20（次の major）でまとめて行う |
| Q4 | Windows の予約の警告のログ（5 分より先なら「落とされうる」） | **警告を消す** | 正しい条件（予定の時刻に PC が切れていて、5 分を超えて切れたまま）は予約するときに分からない。残すと、5 分より先の予約のたびに誤った警告が出る |

Q1 を 2.0.0 のままにする場合は、4 章の版の直しを外す。そのとき `dist/1.16.0` の 2.0.0 は 1.15.0 の 2.0.0 とヘッダーが違うことを、リリースノートに書く。

## 1. 守ること

1. **宣言を変えない。** 直すのはコメントだけ。関数・型・列挙の値・構造体の並びは 1 文字も変えない。公開面の照合 5 本（`check_c_abi_contract_*`、`check_cpp_api_contract.py`）はコメントを除いて照らすので、宣言が変われば止まる
2. **動きを変えない。** 例外は 2 つだけ: Q1 の版の番号と、Q4 の警告のログ
3. **書くのは確かめた事実だけ。** 元は、K で書いて検査を通したガイド（`website/src/content/docs/guide/<os>/`）と、実装。ガイドと実装が違う所を見つけたら、直さずに記録して利用者に知らせる（その場で決めない）
4. **公開ヘッダーは ASCII だけ。** 照合が見る
5. **書き方は OS の規則に合わせる。** C のヘッダーは `mac.md`・`ios.md` の「C（C ABI の公開ヘッダ）」の形（宣言ごとの `/** */`、欄は `/**< */`、まとめはメンバーグループ）。Windows は `windows.md` の形（`@brief`・`@retval`）
6. **知られた抜けの一覧を空にする。** `website/api-known-gaps-*.txt` の行は、直したら消す。`build_api.py` は、一覧に無い抜けと、もう正しくない行の両方で止まるので、消し忘れも直し忘れも残らない。どうしても説明の要らない名前（例: `reserved0`）にも 1 行書き、一覧は 4 つとも空にする

## 2. OS ごとの直し

### 2.1 Android（`android_library_capi`）

| 項目 | 何を | 件数 |
|---|---|---|
| N13 | 関数の説明（何をするか、出力の引数、読み取りの関数は NULL や範囲外のとき何を返すか） | 118 |
| N13 | 構造体の欄（`struct_size`・`reserved*` を含む） | 66 |
| N13 | typedef（エラーの型、callback、ハンドル） | 25 |
| N13 | 構造体そのもの | 9 |
| N13 | マクロ（`NTK_CALL`、`NTK_VERSION_MAJOR` など） | 4 |
| N13 | エラーの列挙の値に、意味を 1 行ずつ | 5 つのヘッダー |
| N37 | `Dialog.h` の `@brief`「Dialogs.」を、何が入っているかの 1 文に | 1 |
| Q2 | 設計の番号（`AP-2` など） | 3 行 |
| E | `strings.xml`・`fragment_native_dialog.xml` の TODO のコメント（Q3） | 2 |
| E | サンプルの `data_extraction_rules.xml` の雛形のコメントを、サンプルが何を預けるかの説明に | 1 |

**返すエラーの書き方**（N13 の「返すエラーを関数ごとに書く」）:

- 0〜5（`NONE`・`INVALID_PARAMETER`・`NOT_INITIALIZED`・`NOT_SUPPORTED`・`UNKNOWN`・`OUT_OF_MEMORY`）はすべての関数で同じ意味なので、列挙の値のコメントに 1 回だけ書く
- 6 以降（機能ごとの値）は、返しうる関数に `@retval` で書く。完了の callback で届くものは、callback の typedef か関数の説明に「完了で届く」と分けて書く
- 元は、Android の C の節のガイドのエラーの表と、受け口の実装（`capi.jni` の入口の検査と写しの表）。両方が合っていることを関数ごとに見る

`Common.h` は Windows の `Common.h` と宣言が同じ（照合が見る）。コメントも Windows の側に合わせ、OS で違う所（`ntk_last_system_code` は Android では常に 0）だけ書き分ける。

### 2.2 iOS（`IosLibrary`・`IosLibraryCApi`）

| 項目 | 何を |
|---|---|
| Q2 | 公開の DocC の設計の番号。実装の初めに、公開の宣言に付いたものだけを数える（ソース全体では `///` の 37 行のうち一部。内部の宣言のものは API リファレンスに出ないので触らない） |
| Q1 | 版 |

`update`・`registerCategory`・`removeCategory` の DocC は、iOS ではもう足りている（`content.id` を使わないこと、順に適用すること。iOS には読み返しの失敗が無い）ので直さない。

### 2.3 macOS（`MacLibrary`・`MacLibraryCApi`）

| 項目 | 何を | 場所 |
|---|---|---|
| N13 | C ヘッダーの構造体の欄 | 118 |
| N32 | エラーの列挙の説明「The numbers are those of every OS (scripts/c_abi_error_numbers.json)」を、「macOS の値。Windows は同じ名前でも番号が違うことがある」に。ファイルの場所の誤りも消す | `Clipboard.h`・`Dialog.h`・`Notification.h`・`Share.h` |
| N35 | 貼り付けボタンの DocC: 一般の貼り付け板が空のときに作ると、無効のまま戻らない（ガイドと同じ事実） | `PasteButtonFactory.swift:18`、`MacClipboardManager.swift:62` |
| E | `update` の DocC: 置き換わる要求の識別子は `content.id` で、`identifier` は使わない。同じ値を渡す（ガイドの Update Notification と同じ） | `MacNotificationManager.swift:445` |
| E | `registerCategory`・`removeCategory` の DocC: 読み返したときに変更が見えなければ `invalidCategory`（`isCategoryNotReadBack`）で失敗し、変更はそれでも効いていることがある | `MacNotificationManager.swift:631・666` |
| Q2 | 公開の DocC と C ヘッダーの設計の番号 | iOS と同じ数え方 |
| Q1 | 版 | |

`update` の `identifier` と `content.id` が違うときにログを出すことは、入れない（動きの変更。必要なら別の項目にする）。

### 2.4 Windows（`WindowsLibrary`・`WindowsLibraryCApi`。ファイルは Mac で直す）

| 項目 | 何を | 件数・場所 |
|---|---|---|
| N13 | C ABI のヘッダーの抜け | 36（欄 14、typedef 9、引数 5、マクロ 4、関数 4） |
| N13 | C++ のヘッダーの抜け | 60（欄 42、関数 17、クラス 1） |
| N33 | `Clipboard.h` の `@retval Empty`「The clipboard holds nothing.」を実装に合わせる: 空でも、その形式が無ければ `FormatUnavailable` | `WindowsLibrary/include/NativeToolkit/Clipboard.h:254`。C ABI の `NTK_CLIPBOARD_ERROR_EMPTY` の説明も同じに |
| N34 | `Schedule` の説明を Microsoft の文書に合わせる（予定の時刻に PC が切れていて、その後 5 分を超えて切れたままだと捨てられる）。`CancelScheduled` に、tag と group を両方空にすると予約がすべて消えることを書く。過ぎた時刻は `HResultFailure`（実測していないので「はず」と書かず、「OS が断る」と書く） | `Notification.h:358・372`、C ABI の同じ関数 |
| N34・Q4 | 警告のログ `WarnIfOutsideDeliveryWindow` と、その 2 か所の呼び出しを消す | `WindowsNotificationManager.cpp:29-37` |
| N37 | `@brief` から設計の番号を消す。`BuildStamp.h` に `@file`・`@brief` を足す | C の `Clipboard.h`・`Dialog.h`・`Notification.h`、C++ の `BuildStamp.h` |
| Q2 | 設計の番号（C ABI 50 行、C++ 28 行） | 6 つのヘッダー |
| Q1 | 版 | |

Windows の組み立てとテストは Mac ではできない。Windows 側の agent が H の中で `feature/NTKIT-20` を取り込み、組み立てと Notification のテストを流す（5 章）。

## 3. 規則に足すこと

- `android.md` に「C（C ABI の公開ヘッダ）」の節を足す。中身は `mac.md`・`ios.md` の同じ節と同じで、照合のスクリプトの名前と、0〜5 の書き方（2.1）だけを Android に合わせる（N13 の「`android.md` に規則が無い」）
- Q2 を採るなら、`common.md` の公開面の節に 1 行: 公開の宣言のコメント（ヘッダー・DocC・KDoc）に設計の番号を書かない。設計の決まりを書くときは、中身を文で書く

## 4. 版を 2.0.1 にする（Q1 を採るとき）

直す所（実装の初めに `git grep` で洗い直す）:

- `android/gradle.properties` の `libraryVersion`、`AndroidLibraryExample/releaseProbe` の `versionName`
- 4 つの `Common.h` の `NTK_VERSION_PATCH` と `NTK_VERSION`（`0x020001`）
- Xcode の `MARKETING_VERSION`（iOS・macOS の各ターゲット）
- 5 つの `Doxyfile` の `PROJECT_NUMBER`
- Windows の版（`.rc`・nuspec など。Windows の版の決まりの場所を `windows.md` で確かめる）
- `website/release.json`（リリースの手順のステップ 3 の前で直す。ここでは触らない）

`ntk_version()` のテストはマクロから組むので、直さずに通るはず。直す所の一覧と、`dist/1.15.0` との違いの見込みを、実装の結果に書く。

## 5. Windows 側との順番

1. Mac で E を入れ、`feature/NTKIT-20` に push する（利用者の許可を得て）
2. Windows への依頼の 5 章の「ヘッダーの説明の直し（N13・N33・N34）」の行を、「Mac で済ませた。H の作業の中で取り込み、ふつうの構成と ASan の構成の両方で組み、Notification のテストを流す」に直す
3. Windows の配布物は、H と E の両方が入った後、1.16.0 を出すときに Windows 側で組む

H の作業と同じファイルに触る見込みは小さい（H はテストの構成と、見つけた誤りの直し）。重なったら、Windows 側が `git merge` で取り込む（rebase しない）。

## 6. 確かめ

| 確かめ | 合格 |
|---|---|
| 公開面の照合 5 本 | 終わりの値 0、FAIL 0（`symbols` の SKIP は許す） |
| API リファレンス | `build_api.py make --version 1.16.0 --only android/c --only ios/c --only mac/c --only windows/cpp --only windows/c --any-tools` が通る。`api-known-gaps-*.txt` が 4 つとも空。入口のページ（N36）の説明がすべて読める文になる |
| DocC | `build_api.py` の iOS・macOS の DocC が警告を増やさずに組める |
| 組み立て | Android の `android_library_capi`（`assembleRelease`）と、ネイティブのテスト（`android_library_capi_test`）の関係するもの。iOS・macOS の C ABI の照合の `--require-compile` |
| Windows | Windows 側で組み立てと Notification のテスト（5 章） |
| マニュアル | `verify_manual.sh` が 0 件 |
| 文の正しさ | 別のモデルのレビュー（OS ごとに、書いたコメントを実装とガイドに照らす） |

配布物（`dist/1.16.0`）はここでは組まない。リリースの手順のステップ 3 で組み、`check_*_dist.py` で見る。

## 7. 順番と見込み

| 順 | 中身 | 見込み |
|---|---|---|
| 1 | Q1〜Q4 の答えを受けて、この設計を直す | — |
| 2 | Android（N13 が大半）と規則 | 半日 |
| 3 | macOS・iOS | 2〜3 時間 |
| 4 | Windows のヘッダーと警告 | 2〜3 時間 |
| 5 | 版（Q1） | 1 時間 |
| 6 | 確かめとレビュー、記録 | 半日 |

コミットは OS ごとに分け、それぞれ中身を見せてから行う。結果は `results/<日付>-stage7-e-result.md` に書き、項目の表の E・N13・N32〜N35・N37 を「済み」に直す。
