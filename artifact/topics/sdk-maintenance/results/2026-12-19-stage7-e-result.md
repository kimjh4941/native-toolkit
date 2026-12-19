# 段階 7（E）: 公開面の文書の直しと版 2.0.1

- 日付: 2026-12-19
- 項目: [E、N13、N32〜N35、N37](../plans/2026-12-06-sdk-maintenance-items.md)。Q2（設計の番号を消し、検査で止める）も入れた
- 設計: [設計 v2](../designs/2026-12-19-stage7-e-design-v2.md)（Q1〜Q7 は利用者がすべて推奨どおりで決めた）
- 状態: Mac の側は済み。Windows の側（H と合わせて組み立て・テスト、`dist/1.16.0/windows`）と、1.16.0 での公開が残る

## 1. 何をしたか

| コミット | 中身 |
|---|---|
| `d771c219` | Android: C ABI の公開ヘッダー 6 本の宣言すべてに説明（N13）。エラーの値の意味（Q5）。`android.md` の C の節。雛形の TODO の残骸（Q3）。`website/api-known-gaps-android.txt` を消した |
| `b5b4981b` | iOS・macOS: DocC（`PasteButtonFactory`（N35）、`update`・`registerCategory` など）、macOS の C ヘッダー（N32、N37）。`api-known-gaps-mac.txt` を消した |
| `f74a52b9` | ガイド（英・日・韓）を実装に合わせた（下の 3 章の 1）。仕様の記録を受け入れ直した |
| `e6f0f851` | Windows: C ABI と C++ API の公開ヘッダーの宣言すべてに説明。N33・N34。設計の番号を消した（Q2）。Windows の抜けの一覧を 2 つとも消した |
| `1a17399e` | 版を 4 つの OS とも 2.0.1 に（Q1）。版を固定していたテストとランナーを、ヘッダーから読む形にした。macOS の単体テストの許可表を取り直した（別のモデルのレビュー: `scripts/mac/reviews/2026-12-19-mac-unit-audit-review.md`）。N3 に前例、N4 に Q4 を書き足した |
| `fb82254a` | Q2 の検査: 公開ヘッダーに設計の番号の形があれば、5 つの照合が止める。`common.md` に「公開の宣言のコメント」の節 |

`website/api-roots.json` から `known_gaps` が無くなった。今後、説明の無い宣言を足すと `build_api.py` が止まる。

## 2. 確かめたこと

| 確かめ（設計 6 章） | 結果 |
|---|---|
| 差分の関門: 製品のソースとリソースを、タグ 1.15.0（`4eca7e3f`）とコメントを除いて比べる | 合格。残る差分は 4 つの `Common.h` の `NTK_VERSION_PATCH`・`NTK_VERSION` と、`BuildStamp.h` の `NATIVETOOLKIT_VERSION_PATCH` だけ。組み立てのファイルは版の値（`MARKETING_VERSION`・`libraryVersion`・Doxyfile）のほか、前の段階のコメント 1 行と gradle wrapper のチェックサムの固定だけ |
| Android の AAR（release）を `dist/1.15.0` と比べる | 合格。`R.txt`・中身の並び・`classes.jar` は同じ。`libntk.so` は書き出す記号 155 が同じで大きさも同じ。違うのは `prefab.json` の版と、ヘッダー・レイアウトのコメントだけ |
| iOS・macOS の xcframework（Xcode 26.6、release）を `dist/1.15.0` と比べる | 合格。`.swiftinterface` 10 本は、コンパイラーの行を除いて同じ。中身の並びも同じ。C ABI の `_ntk_` の書き出しは iOS 134・macOS 104 で同じ |
| 公開面の照合 5 本 | 合格（FAIL 0。Android の `symbols` は SKIP）。設計の番号の検査も 5 本とも通る |
| API リファレンス（Doxygen 5 つ、`--any-tools`） | 合格。抜け 0。1 回目は windows/cpp で Doxygen がシグナル 10 で落ちた（xcframework の組み立てと重なっていた）。単独でも、組み立ての後の 5 つまとめても通った。CI の `site-build` でも通ることは、リリースの PR で見る |
| DocC（`--only ios/swift --only mac/swift`） | 合格 |
| iOS: 版を読む単体テスト（`CommonEntryTests`・`EntryFoundationTests`、シミュレーター） | 34 件合格 |
| iOS: `CApiRoundTripUITests`（シミュレーター） | 7 件合格（設計ではリリースの全件で流す予定だったが、先に流した） |
| macOS: C ABI の単体テスト（VM の macOS 15.8.3、Xcode 26.6、`test_mac.sh --where vm --capi`。`CommonEntryTests`・`EntryFoundationTests` を含む） | 合格。ふつう・ASan・TSan・x86_64 の 4 つで各 315 件。テストの名前の基準は増減 0。TSan の組み立てだけ警告が 1 件（中身は VM の後片付けで消え、見ていない。E はコメントと版の値しか変えておらず、ほかの 3 つの構成は 0 件） |
| Android: C ABI のテスト（エミュレーター API 35、`test_android.sh --filter CApi --skip-unit`） | 164 件合格、1 件スキップ（32 ビットの smoke。エミュレーターに 32 ビットの ABI が無い）。`Common.VersionIsTheHeaderVersion` を含む |
| スクリプトの自己テスト | 合格: 照合 5 本（Android 89、iOS 290、macOS 115、Windows C 23、C++ 15）、`test_ios_capi_runner`、`test_build_mac_library_xcframework`、`test_mac_ui_runner`（302）、`test_build_ios_library_xcframework`、`test_build_api` |
| `--require-compile` の C の例 | Android 17、iOS 18 が組める |
| `verify_manual.sh` | 0 件 |
| 文の正しさ | Codex が OS ごとに 1 本、合わせて 3 本。扱いは [実装のレビュー](../reviews/2026-12-19-stage7-e-implementation-review.md) |

## 3. 気づいたこと

1. **ガイドも実装と違っていた（設計 1 章の 3 で利用者に知らせ、ガイドを実装に合わせると決まった）。** 直したのは 5 つ。どれも 3 言語で直した
   - macOS の移行の手引き: 「更新するときにすること」の節を足した。category と許可は bundle id に付くこと、予約・表示中の通知にはコード署名の条件も要ること
   - Android の Clipboard: 初期化の前に確かめるのは NULL・不正な UTF-8・誤った options だけ
   - Android の Notification: NULL で戻るのは省ける項目だけ。必須の引数は `INVALID_PARAMETER`。`JNI_FAILURE` の詳しいことは logcat
   - Android の Share: 初期化の前には Activity も受け取ること。UNKNOWN の詳しいことは logcat
   - iOS の Notification: category の登録の completion は、書いて読み直した後に来るが、失敗を知らせず、登録を約束しない
2. **設計の表の誤り: `releaseProbe` の `versionName "2.0.0"` は上げなかった。** プローブのアプリが「更新後の版」として名乗る値で、ライブラリの版ではない
3. **実装の注（E の外）: Windows の C++ API から `std::bad_alloc` が出うる。** `ShowOpenFile` の緩衝の確保など。ヘッダーは「投げない」をやめ、そう書いた。実装を直すかは未定（項目に足すかは利用者が決める）
4. **Windows の予約の警告のログ（`WarnIfOutsideDeliveryWindow`）は条件が誤っている。** Q4 のとおり 1.16.0 では触らず、N4 に書き足した
5. **付録 A への参照は残した。** Android・iOS・macOS のヘッダーの「Appendix A of the C ABI design part 2」「(C ABI design part 1, chapter 1)」の文。宣言の正本をヘッダーに移す K（N31）で扱う。番号の形ではないので、Q2 の検査には当たらない
6. **iOS・macOS の照合は、版の行を付録 A と名前だけで比べるようにした。** 付録は閉じた設計書にあり、版を上げるたびに書き換えずに済む。版の部品と `NTK_VERSION` が合うことは、共通の検査が今までどおり見る
7. **Android の照合の自己テストは、木のヘッダーを付録 A から作るのをやめ、本物のヘッダーを写すようにした。** 付録 A には設計の番号があり、Q2 の検査に当たるため。版を足場にしていた 4 本は、今のヘッダーの版の行を読むようにした
8. **Windows の `.rc` の版は触っていない。** 設計のとおり、組み立てのスクリプトが `-LibraryVersion` から書き直す
9. 照合の Android は、OS をまたいで版の値を比べない（OS ごとに版を上げる決まりのとおり）
10. **`1a17399e` で入れた不具合を VM で見つけて直した。** `mac_ui_runner.py` が読み込みのときに `Common.h` を自分の場所から探していた。VM では、ランナーは `<run>/runner/`、ソースは `<run>/src/mac/` にあるため見つからず、VM の C ABI のテストが始まる前に止まった（製品には響かない）。今はリポジトリと VM の両方の置き場所を探し、無ければ `None`（更新の後半の版が合わなくなるだけで、読み込みは落ちない）。VM の置き場所での読み込みを自己テストに足した。この Mac の自己テストは同じ置き場所しか通らないので、見つからなかった
11. C の列挙の値ごとの説明と、削除したメンバーの説明は足していない。Doxygen は抜けに数えず、利用者に足す中身も無い

## 4. 残り

- Windows の agent への依頼: H の中で `feature/NTKIT-20` を取り込み、ふつうと ASan の構成で組み、照合 2 本と全件のテストを流す。その後 `-LibraryVersion 2.0.1` で `dist/1.16.0/windows` を組む（設計 5 章の 2・3）
- Mac で `dist/1.16.0` の Android・iOS・macOS を組む（設計 5 章の 4）
- 1.16.0 のリリースノートの「Version」の節に「ライブラリは 2.0.1。2.0.0 からの違いは文書だけ」と書く（Q6）
- `dist/1.16.0` ができたら、`unity-native-plugin` にファイル名が 2.0.1 に変わることを知らせる。そのときに改めて許可をいただく（Q7）
