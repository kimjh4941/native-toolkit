# 2026 年の更新（iOS 27・macOS 27・Xcode 27・Android 17）

- 記録日: 2026-12-29
- 分類: 横断課題（毎年の更新の 1 回目。機能追加ではない）
- 状態: 進行中。iOS の分（Xcode 27.3 と iOS 27.3 のシミュレーター）を、1.16.0 の前に始めた。iOS の分（順 1〜4）は済んだ（2026-12-30）。残りの順 5 と 6 は 1.16.0 の後に行い、1.17.0 に入れる（2027-01-02、[release-1-17](../release-1-17/README.md)）
- 手順: [`agent-rules/yearly-update.md`](../../../agent-rules/yearly-update.md)
- 関連: [sdk-maintenance](../sdk-maintenance/README.md) の項目 N47

## なぜ 1.16.0 の前に始めるか

App Store に出すアプリは、2027 年 4 月から iOS 27 の SDK で組む必要がある（[公式の知らせ](https://developer.apple.com/news/upcoming-requirements/)）。利用者はそれまでに Xcode 27 に移る。1.16.0 は Windows の PC を待っているので、その間に iOS を確かめ、見つかった不具合を 1.16.0 で直す（利用者の決定、2026-12-29）。

## 範囲と順番

| 順 | すること | いつ |
|---|---|---|
| 1 | 出してある `dist/1.15.0/ios` を、Xcode 27.3 のアプリに入れて組む（Swift と C） | 1.16.0 の前 |
| 2 | 今のソースを、何も変えずに Xcode 27.3 で組む | 1.16.0 の前 |
| 3 | iOS 27.3 のシミュレーターで、ライブラリ・C ABI・サンプルの全件を流す | 1.16.0 の前 |
| 4 | 最低の版を 27.0 にして仮に組み、非推奨になった API を探す | 1.16.0 の前 |
| 5 | macOS 27（`ntk-macos-26-7` を写した VM）と Android 17（エミュレーター） | 1.16.0 の後。VM の複製は利用者の許可を得てから |
| 6 | 道具と依存の版を上げる | 1.16.0 の後 |

**1.16.0 の配布物は、これまでどおり Xcode 26.6 で組む。** 組む Xcode を 27 に上げると、利用者に求める Xcode の下限（いまは 26.3）が変わりうるので、版の更新として別に決める。iOS 27 の実機は無いので、実機でしか見られないものは「未確認」と書く。

## 用意するもの（2026-12-29 に確かめた）

| もの | 版 | ダウンロード | 備考 |
|---|---|---|---|
| Xcode | 27.3（2026-12-14） | 2.07 GB | macOS 26.6 以降の Apple silicon。26.6・26.3 と並べて置き、`xcode-select` は変えない |
| iOS のシミュレーター | 27.3（24C64） | 8.99 GB | Xcode 27.3 から入れる |

空きは 95 GB。展開とテストの出力で増える分は、入れた後に測る。

## リリースノートのうち、こちらに関係するもの

出典: [Xcode 27](https://developer.apple.com/documentation/xcode-release-notes/xcode-27-release-notes)、[iOS 27](https://developer.apple.com/documentation/ios-ipados-release-notes/ios-ipados-27-release-notes)、[macOS 27](https://developer.apple.com/documentation/macos-release-notes/macos-27-release-notes)。「こちら」の列はソースを読んだだけで、動かしてはいない。

| 変わったこと | こちら | 確かめ方 |
|---|---|---|
| iOS 27 の SDK で組んだアプリは、シーンの形でないと起動しない | サンプル・C の UI テストの App・C のスモークは、どれもシーンの形。**テスト用の App 2 つは違った**（下の「結果」2026-12-30） | 順 3 で起動する |
| iOS 27 の SDK で組んだアプリは、起動画面の宣言が要る | どのアプリも `UILaunchScreen` を自動で作る設定 | 順 2 の `Info.plist` を見る |
| iOS: `canOpenURL:` が非推奨 | 使っていない | - |
| iOS: 表示した画面の `traitCollection` が、途中のビューから受け継がれる | ダイアログ・共有の画面に響きうる | 順 3 の Dialog と Share |
| macOS 27 の SDK で組んだアプリは、`NSOpenPanel` の `allowedContentTypes` と `treatsFilePackagesAsDirectories` を設定すると、`canChooseFiles` と `canChooseDirectories` が変わる | **当たっていた。1.16.0 で直した**（2026-12-29）。`mac/MacLibrary/MacLibrary/Dialog/Presentation/PanelPresenter.swift` は `canChoose…` を先に、型を後に設定していたので、利用者の指定が上書きされえた。今は `canChoose…` を最後に設定する | 直しの確かめは下の「結果」。macOS 27 での動きは順 5 |
| macOS 27 では、`NSSavePanel` が拡張子を余分に足す不具合（`.htm` と `.html`）が直った | こちらの直しは要らない | 順 5 |
| 古いリンカー（`-ld_classic`）が無くなった | 順 2 で分かる | 順 2 |

## 結果

### 2026-12-29: Xcode 27.3（27C47、Swift 6.4.4）で組む

| 順 | 確かめたこと | 結果 |
|---|---|---|
| 1 | 出してある `dist/1.15.0/ios` を C のアプリ（`run_ios_capi_smoke.sh --device-build`）に入れて組む | 合格。シミュレーター（arm64、x86_64）と端末。起動はまだ |
| 1 | 出してある 1.15.0 の Swift の API を、iOS（端末とシミュレーター）と macOS のコードから型の検査だけで使う | 合格 |
| 2 | 今のソースから、iOS の 2 つの xcframework を組む | 合格。警告をエラーにする設定のままで、新しい警告は 0 件 |
| 2 | サンプル、C ABI のテスト、C の UI テストの App をテスト付きで組む | 合格。どの App にもシーンと起動画面の宣言がある |
| 4 | 最低の版を 27.0 にして `IosLibrary` を仮に組む | 非推奨の警告は 0 件 |

`IosLibraryCApiTests` には、main actor の値を外から触る警告が出る。Xcode 26.6 でも同じ数が出ていて、27 で増えたものではない（テストだけ。配布物には入らない）。

Xcode の入れ方で分かったこと:

- `.aea` は `archiveutil extractXcodeAEA <file>` で展開できた（約 1 分半）。`.xip` は 27.3 が最後
- ブラウザーで落とした Xcode を、隔離の印（`com.apple.quarantine`）が付いたまま Finder から開くと、macOS が一時的な場所から動かし、Xcode が `xcode-select` の既定をその場所に書き換えた。初回の設定はターミナルの `sudo xcodebuild -license` と `-runFirstLaunch` で行い、終わったら `xcode-select -p` を見る

### 2026-12-29: `NSOpenPanel` の設定の順番を直した

macOS 27 の SDK の `NSOpenPanel.h` は、`allowedContentTypes` か `treatsFilePackagesAsDirectories` を設定すると `canChooseFiles` と `canChooseDirectories` が変わり、迷うなら型の後に設定するよう書いている。変わるのは、リリースノートによれば macOS 27 の SDK で組んだ**アプリ**。配布物を Xcode 26.6 で組んでも、利用者が Xcode 27 でアプリを組めば起きうるので、1.16.0 で直した。

- 響きうるのは、フォルダーだけを選ぶ要求に型を付けたとき（ファイルも選べる）、ファイルだけを選ぶ要求に `app` のようなパッケージの型を付けたときなど。Swift の `showOpenDialog`・`show(.openPanel(…))` と、C の `ntk_dialog_show_open_panel_async` の両方が通る
- 直し: 2 つの設定を、型と `treatsFilePackagesAsDirectories` の後に移した。公開の API は変わらない
- テスト: `OpenPanelPresenterTests`。ヘッダーの説明のとおりに 2 つの値を変える代役のパネルを使うので、macOS 27 でなくても順番の戻りを見つける。順番を戻した版で失敗することも確かめた

| 確かめたこと | macOS 26.7.5 | macOS 15.8.3 |
|---|---|---|
| ライブラリの単体テストの全件と、サンプルの Dialog の UI テスト | 621 件すべて合格 | 619 件すべて合格 |
| C ABI の UI テストの全件 | 29 件すべて合格 | 28 件すべて合格 |
| 開くパネルの絞り込みを目で見る（`agent-rules/manual-checks.md` の macOS の HC7） | 合格 | - |

`MacLibrary` とそのテストは、Xcode 26.3 と 27.3 の両方で組める。**本物の macOS 27 ではまだ動かしていない**（順 5）。

### 2026-12-30: iOS 27.3 のシミュレーター（iPhone 17、24C64）で全件

C ABI のテストは Xcode の版を固定しているので、リポジトリの写しを作り、写しの値だけを 27.3 にして流した（やり方は [`agent-rules/yearly-update.md`](../../../agent-rules/yearly-update.md) の 3 章）。

| 確かめたこと | 結果 |
|---|---|
| 出してある `dist/1.15.0/ios` を入れた C のアプリの起動（スモーク、16 手順） | 合格 |
| 今のソースの C ABI: 単体テスト 479 件 × 3（そのまま・ASan・TSan）、配布物の組み立てと検査、契約の検査、スモーク | 合格（テスト用の App を直した後） |
| C ABI の UI テスト 59 件 | 47 件が合格。残りは、貼り付けの確認 11 件と、設定のリンク 1 件（手順を直して合格） |
| ライブラリとサンプルの全件 743 件 | 734 件が合格。残り 9 件は下の表 |

合わなかったものと、したこと:

| 見つけたもの | 原因 | したこと |
|---|---|---|
| C ABI の単体テストが起動しない | iOS 27 の SDK で組むと、シーンの宣言だけでは足りず、シーンのデリゲートが要る。`IosLibraryTestHost` と `IosLibraryCApiTestHost` に無かった。**配布物には関係しない** | 2 つの App にデリゲートを足した |
| 共有シートを、ライブラリの外（アプリのコード）から閉じると、`dismissedBySystem` ではなく `completed == false` で終わる（単体 3 件、サンプル S19） | **iOS 27 の動きの変化。** iOS 26 までの UIKit は何も知らせず、iOS 27 は `completed=false` を知らせる。表示の途中で閉じても同じ。Xcode 26.6 で組んだテストでも同じなので、組む SDK ではなく OS による。**出してある 1.15.0 でも起きる** | ライブラリは UIKit の知らせをそのまま返す。利用者が閉じたときと同じ値で、見分ける方法が無く、推測で変えると誤りが混ざるため。ガイド（3 言語）・API の説明・テストに、iOS 27 での結果を書いた |
| 権限の状態が、アプリを消しても残る（C ABI の設定のリンク 1 件） | シミュレーターの起動の直後に消すと、通知の設定だけが残ることがある | `test_ios.sh` が、消えたことを確かめ、残っていれば入れ直して消す |
| 貼り付けの確認の画面が出ない（C ABI の 11 件、サンプルの CB1・CB2） | **iOS 27.3 のシミュレーターの不具合。** 貼り付けを受け持つ `pasted` が画面を出そうとし、SpringBoard が権限（`com.apple.springboard.CFUserNotification`）が無いとして断る。ライブラリは「断られた」を正しく返す。リリースノートには無い | 飛ばさずに、落ちたままにする |
| 名前付きのクリップボードが、作ったアプリの終了の後も読める（U10b） | 前から決まっていない動き。ガイドにも「消えるとは限らない」とある。このテストは、消えなければ測った値を残して飛ばす作りで、iOS 27.3 では飛ばした | 変えない |

直した後に流し直したもの（ライブラリの単体の全件、サンプルの単体と Share・共通の UI テスト。641 件）は、iOS 26.2（Xcode 26.6）と iOS 27.3（Xcode 27.3）のどちらでもすべて合格した。C ABI の単体テスト（479 件 × 3）も、直した App で iOS 26.2 ですべて合格した。全件の流し直しはしていない（1.16.0 のリリースの前に、26.2 と 18.3 で流す）。

Xcode 27 には `Simulator.app` が無く、Device Hub がクリップボードを Mac と分け合う。iOS のテストのスクリプトは、Device Hub が開いていても止まるようにした。

**iOS 27 で未確認のもの:**

- 貼り付けの確認の画面が出て、許す・断るを選ぶ流れ。シミュレーターが直るか、実機が手に入ったら流す
- 実機での動き全般（iOS 27 の実機が無い）
- 共有シートのシーンが切り離されたときの結果
