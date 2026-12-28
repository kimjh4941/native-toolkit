---
title: "iOS"
sidebar:
  order: 1
translation:
  intro: "355f5e74"
---

<!-- id: supported-platform-ios-device-arm64-simulator-arm64-x86-64 src: 05c81b85 -->
## 対応プラットフォーム: iOS（実機: arm64 / Simulator: arm64, x86_64）

iOS ライブラリは 2 つの XCFramework で配布します。

| XCFramework | 対象 | 内容 |
|---|---|---|
| `ios-native-toolkit-{{lib.ios}}.xcframework` | Swift から呼ぶ場合 | Swift の API（`IosLibrary.framework`、モジュール `IosLibrary`）とそのプライバシーマニフェスト |
| `ios-native-toolkit-capi-{{lib.ios}}.xcframework` | C、C++、Objective-C、その他の言語から呼ぶ場合 | C ABI（`IosLibraryCApi.framework`、ヘッダー `NativeToolkitC/`）。Swift の API を呼ぶため、上の XCFramework に依存します。両方を埋め込んでください |

`dist/{{release}}/ios/include/NativeToolkitC/` には、C ABI の XCFramework と同じヘッダーを収めています。ヘッダーからバインディングを生成するツール向けです。

要件:

- アプリの最小デプロイメントターゲットが iOS 18.0 以降
- アプリが Swift の API を使う場合は Xcode 26.3 以降（Xcode がライブラリの Swift インターフェースを読み込むため）。C ABI だけを使うアプリは、どの Xcode 26 でもビルドできます
- ライブラリは UIKit のアプリの中で動きます。App Extension とコマンドラインツールには対応していません
- 2 つのフレームワークはどちらも動的フレームワークで、署名されていません。**Embed & Sign** にすると、Xcode がアプリの証明書で署名します

手順:

1. `ios-native-toolkit-{{lib.ios}}.xcframework` を、作成した Xcode プロジェクト直下の `Frameworks` フォルダ（なければ作成）にコピーします。C ABI を使う場合は `ios-native-toolkit-capi-{{lib.ios}}.xcframework` も同じ場所にコピーします。
2. Xcode 26.3 以降（C ABI だけを使うアプリは任意の Xcode 26）で対象プロジェクトを開き、**Project Navigator** でアプリのターゲットを選択します。
3. **General** タブを開き、**Frameworks, Libraries, and Embedded Content** の **+** を押します。
4. **Add Other...** → **Add Files...** を選択し、`Frameworks/` から XCFramework（または 2 つの XCFramework）を追加します。
5. それぞれの XCFramework の Embed 設定を **Embed & Sign** に変更します。ここで追加した XCFramework のフレームワークとヘッダーは Xcode が自分で見つけるため、`Framework Search Paths` に追加する必要はありません。
6. **Signing & Capabilities** で Team が正しく設定されていることを確認します。
7. **Product** → **Clean Build Folder** を実行してから、**Run** でビルド・起動します。
8. エラーなく起動できれば組み込み完了です。

<!-- id: privacy-manifest src: 6edd0efd -->
### プライバシーマニフェスト

`IosLibrary.framework` にはプライバシーマニフェスト（`PrivacyInfo.xcprivacy`）が含まれています。ファイルのタイムスタンプの API を理由 `C617.1` で宣言しており、収集するデータとトラッキングはありません。アーカイブ時に、Xcode がこれをアプリのプライバシーレポートにまとめます。

<!-- id: notification-delegate src: 3ca3af6c -->
### 通知の delegate

通知イベント（タップ、アクション、テキスト入力、設定アプリからのリンク）と、アプリが前面にあるときに表示する通知には、ライブラリの `UNUserNotificationCenter` delegate が必要です。起動が終わる前に、メインスレッドで `application(_:didFinishLaunchingWithOptions:)` の中から設定してください（SwiftUI のアプリは `App.init` で設定できます）。

- Swift の API: `IosNotificationManager.installDelegate()`
- C ABI: アプリのネイティブコードから `ntk_notification_install()` を呼びます。起動後に自身のコードを動かし始めるランタイム（ゲームエンジンのスクリプト、Dart の isolate など）からでは遅すぎます。アプリを起動したタップが失われます

ライブラリは、それまで設定されていた delegate を保持し、そこへ転送します。ライブラリが作成していない通知は、その delegate がメソッドを実装していればそちらに渡ります。その後に別の `UNUserNotificationCenter` delegate を設定しないでください。設定すると、ライブラリがイベントを受け取れなくなります。[通知機能](notification.md) の iOS の節を参照してください。

<!-- id: c-abi src: 4c5651cf -->
### C ABI

C ABI は、C、C++、Objective-C、その他の言語からライブラリを呼ぶアプリ向けです。Swift のアプリは Swift の API を直接呼んでください。

- ヘッダーは、フレームワークから `#include <IosLibraryCApi/NativeToolkitC/Notification.h>` のように取り込むか、`dist/{{release}}/ios/include` をヘッダー検索パスに加えて `#include <NativeToolkitC/Notification.h>` と書きます。モジュールを有効にした Objective-C では `@import IosLibraryCApi;` と書けます
- どの関数も任意のスレッドから呼べます（`ntk_notification_install` だけはメインスレッド限定です）。また、どの関数もメインスレッドを待ちません。完了、イベント、受け付けた呼び出しの `release` はメインキューで非同期に届きます。これはランタイムが作成したスレッドではないことがあります。Dart では `NativeCallable.isolateLocal` ではなく `NativeCallable.listener` を使ってください。（入口で拒否された呼び出しは、エラーを返し、戻る前に呼び出し元のスレッドで `release` を呼びます）
- ダイアログ、Share、通知の設定画面、まだ応答されていない通知権限のリクエストは、前面にあるシーンを必要とします。アプリがバックグラウンドにあるときに呼ぶと `NOT_FOREGROUND` で完了します。アプリの複数のウィンドウを並べて表示している iPad では、どのウィンドウに表示されるかは決まっていません。Swift の API では、そのために presenter を指定できます
- 他のアプリがクリップボードに置いた内容を読み取ると（`ntk_clipboard_read_async`、`ntk_clipboard_read_data_async`）、iOS がユーザーにペーストの許可を求めることがあり、ユーザーが応答するまでアプリのメインスレッドが止まります。メインスレッドを止めたくない場合は `ntk_clipboard_load_item_async` を使ってください。これはメインスレッドを止めず、`ntk_clipboard_cancel_load` でキャンセルできます
- 文字列は NUL 終端の UTF-8 です。iOS では `ntk_last_system_code()` は常に 0 です

関数、スレッド、エラーは、各機能ページの iOS の節にある C ABI の項に記載しています。

<!-- id: crash-reports src: 8b8e1e20 -->
### クラッシュレポート

アプリのクラッシュレポートでは、ライブラリの行に関数名ではなくアドレスが出ます。リリースには、アドレスを関数名と行番号に直すためのデバッグシンボル（dSYM）が付いています。

1. [リリース](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}})から `native-toolkit-{{release}}-symbols-ios.zip` をダウンロードして展開します。アプリに入れた XCFramework と同じリリースのものを使ってください。`ios-arm64` が実機用、`ios-arm64_x86_64-simulator` がシミュレーター用です。
2. dSYM のフォルダーに移り（`cd native-toolkit-{{release}}-symbols-ios/ios-arm64`）、UUID を比べます。レポートの「Binary Images」にある `IosLibrary` の UUID が、`dwarfdump --uuid IosLibrary.framework.dSYM` の出力のどれかと同じであることを確かめます。
3. 同じフォルダーで、`IosLibrary` の読み込みアドレス（「Binary Images」の行の最初のアドレス）と、調べたい行のアドレスを渡します。

   ```bash
   xcrun atos -arch arm64 -o IosLibrary.framework.dSYM/Contents/Resources/DWARF/IosLibrary -l <load address> <address>...
   ```

`IosLibraryCApi` の行には `IosLibraryCApi.framework.dSYM` を使います。クラッシュレポートを集めるサービスにも、同じ dSYM を渡せます。dSYM の中のソースファイルのフォルダー名は `x` に置き換えてあります。ファイル名と行番号は本物で、ソースはリポジトリのそのリリースのタグにあります。
