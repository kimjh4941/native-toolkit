# 2026 年の更新（iOS 27・macOS 27・Xcode 27・Android 17）

- 記録日: 2026-12-29
- 分類: 横断課題（毎年の更新の 1 回目。機能追加ではない）
- 状態: 進行中。iOS の分（Xcode 27.3 と iOS 27.3 のシミュレーター）を、1.16.0 の前に始めた。Xcode 27.3 で組む所（順 1、2、4）は済んだ。次は iOS 27.3 のシミュレーターで全件（順 3）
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
| iOS 27 の SDK で組んだアプリは、シーンの形でないと起動しない | サンプル・C の UI テストの App・C のスモークは、どれもシーンの形 | 順 3 で起動する |
| iOS 27 の SDK で組んだアプリは、起動画面の宣言が要る | どのアプリも `UILaunchScreen` を自動で作る設定 | 順 2 の `Info.plist` を見る |
| iOS: `canOpenURL:` が非推奨 | 使っていない | - |
| iOS: 表示した画面の `traitCollection` が、途中のビューから受け継がれる | ダイアログ・共有の画面に響きうる | 順 3 の Dialog と Share |
| macOS 27 の SDK で組んだアプリは、`NSOpenPanel` の `allowedContentTypes` と `treatsFilePackagesAsDirectories` を設定すると、`canChooseFiles` と `canChooseDirectories` が変わる | **当たる。** `mac/MacLibrary/MacLibrary/Dialog/Presentation/PanelPresenter.swift` は `canChoose…` を先に、型を後に設定するので、利用者の指定が上書きされうる | 順 5。1.16.0 で先に直せるかは、macOS 27 の SDK で確かめてから決める |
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
