# 毎年の更新（OS・ビルドの道具・依存の版）

年に 1 回、4 つの OS をまとめて新しい版に合わせる手順。1 年分をまとめるのは、確かめの大半（全件のテスト、VM と端末の用意）が、版を 1 つ上げても全部上げても同じだけ掛かるため。

- **いつ**: 11 月。Apple の新しい OS は 9 月、Android は夏までに出るので、最初の直し（`.1`、`.2`）が出た後になる
- **機能の追加と混ぜない**。落ちたとき、版のせいか機能のせいかが分からなくなる
- 待てないものだけは、気づいたときに行う: 脆弱性の直し、ストアの期限、利用者のビルドが新しい道具で通らないとき

## 1. 期限を先に見る

公式のページを開き、下の表の「今の値」と日付を書き直す。**期限が次の 11 月より前なら、それまでに終わるように始める。** 記憶や検索の要約で書かない。

| 見るもの | 公式のページ | 今の値（確かめた日） |
|---|---|---|
| App Store に出すアプリの SDK の下限 | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) | 2027 年 4 月から、iOS 27 の SDK 以上（2026-12-29）。macOS は書かれていない |
| Google Play の `targetSdk` の下限 | [Target API level](https://developer.android.com/google/play/requirements/target-sdk) | 出たばかりの版の 1 年遅れが目安。API 36 は 2026-08-31 から（2026-12-29。検索の結果で見ただけなので、次に始めるときに開いて確かめる） |
| Windows App SDK のサポート | [Release channels](https://learn.microsoft.com/en-us/windows/apps/windows-app-sdk/release-channels) | 今のライブラリが使う 2.7.2 を含め、2 系はどの版も 2027-04-29 まで。サポートには最新のパッチが要る（2027-01-02） |
| Windows 11 のサポート | [Windows 11 release information](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information) | 次に始めるときに書く |

利用者のアプリの側の期限でも、こちらに響く。利用者は新しい Xcode・Android Studio・Visual Studio で組むので、**その道具でライブラリを読めること**を、期限より前に確かめておく。

## 2. 版が書いてある所

版の数は、この表には写さない（写すと古くなる）。上げるときは、古い数で `git grep` して、残りが無いことを確かめる。

| OS | 上げるもの | 書いてある所 |
|---|---|---|
| Android | AGP・Kotlin・AndroidX など | `android/gradle/libs.versions.toml`。変えたら `scripts/android/update_dependency_checksums.py` |
| | Gradle | `android/gradle/wrapper/gradle-wrapper.properties` |
| | `compileSdk`・`targetSdk`・NDK・CMake | `android/` の各 `build.gradle.kts`。`aarMetadata` の `minCompileSdk` は、利用者に求める版なので別に決める |
| | 利用者の Kotlin の版 | `libs.versions.toml` の `kotlinConsumer`（公開する POM に出る） |
| iOS・macOS | 配布物を組む Xcode | `scripts/common/test_feature.py`、`scripts/ios/ios_ui_runner.py`、`scripts/mac/` の `mac_ui_runner.py`・`test_mac.sh`・ビルドのスクリプト、`README.md` |
| | 利用者に求める Xcode の下限 | ガイドの iOS・macOS の前書き。`run_mac_capi_smoke.sh interface` が、その版で組めることを見る |
| | Xcode の推奨の設定 | 各 `project.pbxproj` の `LastUpgradeCheck` |
| | テストの端末と VM | `ios_ui_runner.py` の `BASELINE_ENVIRONMENTS`、`mac_ui_runner.py` の `VM_PROFILES`、`agent-rules/device-testing.md` |
| Windows | Toolset・Windows SDK・Windows App SDK・C++/WinRT | `windows/` の各 `.vcxproj` と `packages.config`、`scripts/windows/nuget/`、`windows/WindowsLibrary/build/` の `.props` |
| 文書のサイト | Node・Astro・API リファレンスの道具 | `website/.nvmrc`、`website/package.json`、`website/api-tools.json`、`.github/workflows/` の `runs-on` |

## 3. 進め方

1. `artifact/topics/<年>-yearly-update/README.md` を作り、1 章と 2 章を今の数で埋めた表と、上げる・上げないの案を書く。1 つずつ推奨と理由を付け、利用者に決めてもらう
2. 用意する。Xcode・VM・端末のイメージは、1 つで数十 GB になる。空きを見てから、利用者の許可を得て入れる。VM は、今のものを写して、写しの方を上げる。前の VM は、全件が合格するまで消さない。作り方は [test-environment.md](test-environment.md) の 4 章。手順と違った所は、そこを直す
3. **まず、何も変えずに新しい道具で組む。** 利用者が明日ぶつかるのはこの形なので、ここで落ちたものは最優先で直す
   - iOS・macOS: 出してある `dist/` を新しい Xcode のアプリに入れて組む。それから、ライブラリを新しい Xcode で組む
   - Android: 出してある AAR を、新しい `compileSdk` と AGP のアプリに入れて組む
   - Windows: 出してある nupkg を、新しい Toolset のアプリに入れて組む
   - 組めたら、新しい OS で全件を流す（下の「新しい Xcode で iOS のテストを流す」）。組めても、起動しない・動きが変わるものはここでしか見つからない
4. 版を上げる。OS ごと、道具と依存を別のコミットにする。警告はエラーになるので、新しい警告は直すか、理由を書いて許す
5. 非推奨になった API を探す
   - Android・Windows: 新しい SDK で組めば警告に出る
   - iOS・macOS: **普通に組んでも出ない。** 非推奨になった版が最低の版より新しいと、コンパイラが黙るため。最低の版を今年の OS にして、仮に組む:
     `xcodebuild build -project <project> -scheme <scheme> -destination 'generic/platform=macOS' -derivedDataPath <空のフォルダー> CODE_SIGNING_ALLOWED=NO MACOSX_DEPLOYMENT_TARGET=<今年の版> SWIFT_TREAT_WARNINGS_AS_ERRORS=NO GCC_TREAT_WARNINGS_AS_ERRORS=NO`
     （iOS は `generic/platform=iOS` と `IPHONEOS_DEPLOYMENT_TARGET`）。設定は保存しない
   - 見つけたものは、置き換えるか、いつまで使えるかを書いて残すかを、1 つずつ決める
6. 新しい OS で動きが変わったものを探す。OS のリリースノートのうち、通知・クリップボード・共有・ダイアログ・権限の項目を読み、当たるものはテストを足して確かめる
7. テストする OS は、**最低の版と、今年の版**の 2 つ。全件を流し、基準を取り直す。`agent-rules/manual-checks.md` のうち、画面の見た目が変わる行も見る
8. 最低の版を上げるかを決める（4 章）
9. 文書を直す: 仕様の「Versions and support」の表、ガイドの前書き（求める道具の版、確かめた OS の版）、`README.md`。3 言語とも
10. 出す。版の上げ方は `agent-rules/coding-rules/common.md` の「版と非推奨」に従う。求める OS か道具の版が上がるなら、少なくとも minor

### 新しい Xcode で iOS のテストを流す

`scripts/ios/test_ios.sh` の C ABI の形（`--capi`・`--capi-ui`）は、`ios_ui_runner.py` の `CAPI_UI_XCODE` の版の Xcode でしか流れない。**試すだけの間は、リポジトリのこの値を変えない。** 作業用のフォルダーに `git clone --shared` で写しを作り、写しの値だけを変え、`DEVELOPER_DIR` に新しい Xcode を指定して流す。`xcode-select` も変えない。

落ちたら、次の順で切り分ける（2026 年に分かったこと）:

1. **アプリが起動しない**: 新しい SDK で組むと要るものが増えることがある。テスト用の App（`IosLibraryTestHost`・`IosLibraryCApiTestHost`）も忘れずに見る。iOS 27 では、シーンの宣言だけでなく、シーンのデリゲートも要った
2. **OS のせいか、SDK のせいか**: 前の Xcode で組んだテストを、新しい OS のシミュレーターで流す（`build-for-testing` の後に `test-without-building -xctestrun`）。同じように落ちれば OS の変化で、**すでに出した版の利用者にも起きる**
3. **シミュレーターの不具合か**: 端末のログ（`simctl spawn <udid> log`）で、OS のどの部分が断ったかを見る。ライブラリの値が正しければ、テストは飛ばさずに落ちたままにして、記録に理由を書く

Xcode 27 からは、`Simulator.app` の代わりに Device Hub が、Mac のクリップボードをシミュレーターと分け合う。テストのスクリプトは、どちらかが開いていれば止まる。

## 4. 最低の版を上げるか

**上げないのが基本。** 上げてよいのは、仕様のページに書いた 3 つのどれかに当たるときだけ:

- その版でテストできなくなった（VM・シミュレーター・エミュレーターが手に入らない）
- ビルドの道具が、その版を落とした
- 入れる機能が、新しい版を要る

上げるときは、**先のリリースのノートで予告し、次のリリースで上げる**。上げた後は、`if #available`・`SDK_INT` などの、要らなくなった分かれ道を消す。

## 5. 終わりの条件

- [ ] 1 章の表と日付が今年のものになっている
- [ ] 古い版の数が、`artifact/` の記録と、過去の版の文書のほかに残っていない（`git grep`）
- [ ] 最低の版と今年の版で、4 つの OS の全件が合格し、基準を取り直した
- [ ] 残した非推奨の API に、いつまで使えるかが書いてある
- [ ] 前の VM・端末のイメージ・Xcode を消すかを、利用者に聞いた

## 6. 行った記録

| 年 | 記録 |
|---|---|
| 2026 | [artifact/topics/2026-yearly-update](../artifact/topics/2026-yearly-update/README.md)。iOS の分は 1.16.0 の前に始めた。残りは 1.16.0 の後、2027 年 4 月の Apple の期限より前に行う |
