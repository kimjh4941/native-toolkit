# Android の汎用 C ABI — DoD（9 章）

- 2026-12-12 に README から移した（`topic-document-size`、`sdk-maintenance` の段階 3）。中身と章の番号は変えていない。今の状態は [README](../README.md)
- 本文の `results/…`・`reviews/…` などの相対のパスは、トピックのフォルダー（`artifact/topics/<topic>/`）から見たもの

## 9. DoD

- [x] D-1 〜 D-18 を決める（D-4・D-6・D-8・D-9・D-10 の残り・D-13 は、C ABI の設計 第 1 部の AC-1、AC-4〜AC-7、AC-10、AC-12、AC-13 で決めた）
- [x] この README のレビューで区分 A が 0 になっている（3 回。`reviews/` の v1〜v3）
- [x] 段階 0a のスパイクで、UiAutomator と人の確認の分担を確定する
- [x] Clipboard / Notification / Share / Dialog のすべてにサンプルの UI テストがある（段階 0c）
- [x] 段階 1a のスパイクで 8.2 を確かめる（8 項目のうち 7 項目は 1a、Unity の `DllImport` の 1 項目は 2c で確かめた）
- [x] UI テスト・C ABI・Kotlin の API の設計書を書き、別のモデルのレビューを通す（UI テストは v1、C ABI の第 1 部は v5、第 2 部は v2、Kotlin の API は v6 で区分 A が 0）
- [x] Gradle のルートが `android/` で、絶対パスが残っていない（段階 0）
- [x] `scripts/android/test_android.sh` があり、今のコードの結果を API 35 と API 36 で基準として記録している（段階 0d。リリースの前に、Pixel は `--baseline` で取り直した。エミュレータは段階 3 の基準のまま。段階 4 の結果の 8 章）
- [x] パッケージ名に `android.*` が残っていない（`android_library` は段階 0e、ブリッジの `android.unity.*` は段階 3 で消えた。`android.library.*` の文字列は、1.x の予約を消す `LegacyScheduleCleaner` とそのテストだけに意図して残す（D-11））
- [x] ツールチェーンが 8.3 の版で、依存の `minAndroidGradlePluginVersion` の最大と `minCompileSdk` の最大が 8.3 の表（8.9.1 と 36）と一致する。自分の AAR の `minCompileSdk` が 36 で、`minAgpVersion` を書いていない（段階 0g。AAR の `aar-metadata.properties` で確かめる）（2026-10-17 にリリースの前に確かめた: `dist/1.13.0` の 2 つの AAR は `minCompileSdk=36` で、`minAgpVersion` はどの `.kts` にも無い。依存の最大は Gradle のキャッシュの AAR から辿って 8.9.1 と 36）
- [x] 0e〜0h と 1b の前後で、サンプルの UI テストの結果が変わらない（0h で直したテストは理由を記録している）（0h の結果と 1b の結果。0h で直した UI テストは無い）
- [x] 1.2 のロジックがすべて `android_library` にあり、移すロジックに当たるブリッジのテストを書き直して通している（段階 1b。1b の結果の T-22）
- [x] 1.x から 2.0.0 への更新のテストで、保存した予約は取り消され、保存しなかった予約は発火しても何も起きず、新しく予約できる（段階 1b。1b の結果 5.3 の CU-03）
- [x] 32 ビットで入れたサンプル（capi の AAR を含めて組んだもの）が起動し、Kotlin の機能が使える（段階 2b）
- [x] `android_library_capi` が 6 章の振る舞いの集合をすべて公開している（2a の機械照合）
- [x] 公開シンボルが `ntk_*` と `JNI_OnLoad` だけで、libc++ のシンボルを出していない（`nm -D` で確かめる）
- [x] 16 KB のページに合っている（`zipalign -c -P 16` か `llvm-objdump` の LOAD の整列で確かめる）
- [x] smoke がビルドの作った Maven リポジトリだけから組め、R8 を有効にした release で動く。POM の座標（`io.github.kimjh4941`）と依存が D-17 と一致する
- [x] 依存の一覧がビルドから作られ、マニュアルの一覧と一致する（マニュアルの一覧を、ビルドが作る Module Metadata と `check_android_dist.py` が照らす。段階 4）
- [x] 照合のスクリプト（`check_c_abi_contract_<os>.py` と `check_manual_c_examples` の OS ごとの版）が Android でも通る
- [x] `unity-native-plugin` が C ABI を呼ぶ形に移り、Android のテストと Player テストを通している（段階 2c。別リポジトリ）
- [x] `unity_android_plugin` がリポジトリに残っていない（モジュール、スクリプト、README、ルール、`dist/` の新しい版）（段階 3。`dist/` の新しい版は、ビルドのスクリプトがもう作らない）
- [x] マニュアルの Android の章に C ABI の節と 2.0.0 の移行ガイドがあり、`android.library.*` が残っておらず、3 言語で一致している（段階 4。`android.library.*` は移行の表の「1.x」の側だけ）
