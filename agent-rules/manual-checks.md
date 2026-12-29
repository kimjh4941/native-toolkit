# 人（または画面を読める agent）が見て確かめること

自動のテストが合否を決められない確認の一覧。**表の「確かめ直すとき」に当たる変更をしたら、その行だけを確かめ直し、最後の列を書き換える**。当たらなければ、リリースのたびに行わなくてよい。

- 多くは、いつもの UI テストが画面を撮って残す。その 1 枚を見れば済み、画面を操作しない。撮るのは macOS の VM と iOS のシミュレーターだけで、利用者の iPhone では撮らない
- 判定があいまいなら失敗とする
- 確かめたことだけを、ガイドの「Not verified」（3 言語）と仕様のページから外す
- 通知の音は確かめない（どの手段でも確かめられない）。番号 HC2 は欠番

## 画面の取り出し方

画像の名前は `ntk-look-<番号>` で始まる。

- iOS: `scripts/ios/test_ios.sh --udid <simulator> --feature <機能>` の後、`xcrun xcresulttool export attachments --path <run のフォルダーの .xcresult> --output-path <空のフォルダー>`
- macOS: `scripts/mac/test_mac.sh --where vm26 --feature <機能> --keep-vm-run` の後、VM に残った run のフォルダーの `.xcresult` から、VM の中で同じように取り出して写す。見終えたら、残した run のフォルダーを消す

## macOS

| 番号 | 見るもの | 撮るテスト | 期待 | 確かめ直すとき | 最後に確かめた日と OS |
|---|---|---|---|---|---|
| HC1 | アラートの見た目 | `DialogUITests` D1 | アイコンが青地に白の `info.square.fill`。`Don't show this again` のチェックボックス、ヘルプのボタン、3 つのボタンが見える | `AlertPresenter`、`IconConfiguration` を変えた | 合格（2026-12-28、macOS 26.7.5） |
| HC3 | Dock のバッジ | `NotificationUITests` N18 | サンプルの Dock のアイコンに `1` | `setBadgeCount` の経路を変えた | 合格（2026-12-28、macOS 26.7.5） |
| HC5 | 共有のピッカーの画像 | `ShareUITests` S5（1 枚）、S7（2 枚） | ピッカーが開き、見出しに項目がある。OS は `NSImage` を縮小画像ではなく汎用の絵で示す（1 枚でも 2 枚でも同じ） | Share の項目の渡し方を変えた | 汎用の絵のまま（2026-12-28、macOS 26.7.5）。ガイドに書いた |
| HC6 | Mail の作成の画面 | `ShareUITests` S11 | 宛先 `test@example.com`、件名 `Sample Subject`、本文 `Body text`。VM に Mail のアカウントが無く、設定の画面だけが出るなら「確かめられない」 | `shareViaService` を変えた | 確かめられない（2026-12-28、macOS 26.7.5。VM の Mail はアカウントの追加の画面になる） |
| HC7 | 開くパネルの絞り込み | `DialogUITests` D8 | `other.pdf` だけが灰色。`.txt` と `.png` に加え、`.md` も濃い（Markdown はプレーンテキストの一種）。灰色の行も `isEnabled == true` と読めるため、自動では見分けられない | `PanelPresenter` を変えた | 合格（2026-12-29、macOS 26.7.5） |
| MM-1 | 複数の画面と、別の Space の Dialog | 無し（VM の画面は 1 つ） | - | - | 確かめられない |

## iOS

| 番号 | 見るもの | 手段 | 期待 | 確かめ直すとき | 最後に確かめた日と OS |
|---|---|---|---|---|---|
| HC1 | 通知の添付の画像 | シミュレーター。`NotificationUITests` N5 が撮る | バナーにサンプルのアイコンの画像。長押しで広げると大きく出る | 添付の作り方を変えた | 合格（2026-12-28、iOS 26.2 のシミュレーター） |
| HC4 | 通知センターからの起動と消去 | シミュレーターを操作する。手順は UI テストの設計書 4 章の HC4 | 起動の後 `UNNotificationDefaultActionIdentifier`、消去の後 `UNNotificationDismissActionIdentifier` | 通知のデリゲートを変えた | 合格（2026-12-28、iOS 26.2 のシミュレーター） |
| HC7 | 共有した画像の中身 | シミュレーター。ShareImage と ShareMultipleImages で Copy を押し、別のアプリ（テストのランナー）から読む。サンプルの共有シートに「画像を保存」は出ない | 1024x1024 の画像が 1 枚。複数なら 2 項目 | Share の項目の渡し方を変えた | 合格（2026-12-28、iOS 26.2 のシミュレーター） |
| HC8 | テキストと URL が両方届くか | シミュレーター。ShareMultiple で Copy を押し、同じように読む | 2 項目（`Check this out` と `https://www.apple.com`） | 同上 | 合格（2026-12-28、iOS 26.2 のシミュレーター） |
| HC11〜HC13 | 貼り付けのコントロールと許可 | 利用者の iPhone。手順書は `ios/IosLibraryExample/ComputerUse/` の `HC-11`〜`HC-13` | 手順書のとおり | `ClipboardPasteReceiverView`、`loadText` を変えた | 2026-11（iOS 18.7.2） |

UI テストの設計書は `artifact/topics/ios-c-abi/designs/2026-10-18-ios-c-abi-ui-test-design.md`。

利用者の iPhone を使う確認は、流すたびに許可を得る（`device-testing.md`）。
