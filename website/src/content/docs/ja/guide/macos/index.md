---
title: "macOS"
sidebar:
  order: 1
translation:
  intro: "aed6b7aa"
---

<!-- id: supported-platform-macos-arm64-x86-64 src: 47718112 -->
## 対応プラットフォーム: macOS arm64, x86_64

macOS ライブラリは 2 つの XCFramework で配布します。

| XCFramework | 対象 | 内容 |
|---|---|---|
| `mac-native-toolkit-{{lib.macos}}.xcframework` | Swift から呼ぶ場合 | Swift の API（`MacLibrary.framework`、モジュール `MacLibrary`） |
| `mac-native-toolkit-capi-{{lib.macos}}.xcframework` | C、C++、Objective-C、その他の言語から呼ぶ場合 | C ABI（`MacLibraryCApi.framework`、ヘッダー `NativeToolkitC/`）。Swift の API を呼ぶため、上の XCFramework に依存します。両方を埋め込んでください |

`dist/{{release}}/mac/include/NativeToolkitC/` には、C ABI の XCFramework と同じヘッダーを収めています。ヘッダーからバインディングを生成するツール向けです。

要件:

- アプリの最小デプロイメントターゲットが macOS 15.0 以降。ライブラリは macOS 15.8.3 と macOS 26.7.5 で試験しました。対応しているほかのバージョン（15.0〜15.8.2 と、26.7.5 以外の 26 のバージョン）は試験していません。macOS 27 は試験しておらず、後のリリースで対応する予定です
- アプリが Swift の API を使う場合は Xcode 26.3 以降（Xcode がライブラリの Swift インターフェースを読み込むため）。C ABI だけを使うアプリは、どの Xcode 26 でもビルドできます。`dist/{{release}}/mac/` の XCFramework は Xcode 26.6 でビルドしています
- ライブラリはアプリの中で動きます（メインランループを `NSApplication` が回している `.app` バンドル）。コマンドラインツールのようにアプリバンドルのないプロセスでは、通知の操作は通知センターに触れずに失敗します
- 2 つのフレームワークはどちらも動的で、ユニバーサル（arm64 と x86_64）の、シンボリックリンクを含むバージョン付きバンドルです（手順 1 を参照）。署名はリンカーのアドホック署名だけで、Team ID はありません。**Embed & Sign** にすると、Xcode がアプリの証明書で署名し直します
- iOS ライブラリと違い、macOS のフレームワークにはプライバシーマニフェスト（`PrivacyInfo.xcprivacy`）は含まれていません

手順:

1. `mac-native-toolkit-{{lib.macos}}.xcframework` を、作成した Xcode プロジェクト直下の `Frameworks` フォルダ（なければ作成）にコピーします。C ABI を使う場合は `mac-native-toolkit-capi-{{lib.macos}}.xcframework` も同じ場所にコピーします。コピーには、フレームワークの中のシンボリックリンクを保つ Finder、`cp -R`、`ditto` を使ってください。シンボリックリンクをファイルのコピーに置き換えるツールではフレームワークが壊れ、署名が `bundle format is ambiguous (could be app or framework)` で失敗します。コピーを確かめるには、`ls -l Frameworks/mac-native-toolkit-{{lib.macos}}.xcframework/macos-arm64_x86_64/MacLibrary.framework/Versions/Current` が `Current -> A` を表示することを確認します。
2. Xcode 26.3 以降（C ABI だけを使うアプリは任意の Xcode 26）で対象プロジェクトを開き、**Project Navigator** でアプリのターゲットを選択します。
3. **General** タブを開き、**Frameworks, Libraries, and Embedded Content** の **+** を押します。
4. **Add Other...** → **Add Files...** を選択し、`Frameworks/` から XCFramework（または 2 つの XCFramework）を追加します。
5. それぞれの XCFramework の Embed 設定を **Embed & Sign** に変更します。ここで追加した XCFramework のフレームワークとヘッダーは Xcode が自分で見つけるため、`Framework Search Paths` に追加する必要はありません。
6. **Signing & Capabilities** で Team が正しく設定されていることを確認し、下の [コード署名と Library Validation](#code-signing-and-library-validation) を読んでください。
7. **Product** → **Clean Build Folder** を実行してから、**Run** でビルド・起動します。
8. エラーなく起動できれば組み込み完了です。

Unity については、`unity-native-plugin` リポジトリを参照してください。

このライブラリは、Swift（サンプルアプリ）、C と Objective-C の試験用のアプリ、`unity-native-plugin` を通した Unity から呼んで確かめました。Flutter・Rust・Godot などのほかの環境では確かめていません。

<!-- id: code-signing-and-library-validation src: 3aef62a5 -->
### コード署名と Library Validation

Hardened Runtime が有効な場合、Library Validation により、アプリが読み込めるのは Apple またはアプリ自身の Team が署名したフレームワークだけになります。2 つのフレームワークが読み込まれるかどうかは、アプリの署名で決まります。

| アプリ | Hardened Runtime | 結果 |
|---|---|---|
| Team の証明書で署名（フレームワークも Embed & Sign で署名） | 有効 | 読み込まれます。リリースではこれを使ってください |
| アドホック署名（"Sign to Run Locally"）。Team ID はありません | 無効 | 読み込まれます |
| アドホック署名 | 有効で、エンタイトルメント `com.apple.security.cs.disable-library-validation` あり | 読み込まれます |
| アドホック署名 | 有効で、そのエンタイトルメントなし | **起動しません**。アプリとフレームワークの Team ID が異なるため dyld がフレームワークの読み込みを拒否し、アプリは起動時にクラッシュレポートを残して止まります |

Team を使わずに開発している間は、Hardened Runtime を無効にするか、`com.apple.security.cs.disable-library-validation` を追加してください。リリースでは、アプリと 2 つのフレームワークを同じ Team の証明書で署名し、Library Validation は有効のままにしてください。確かめたこと: 1 つの Team の Apple Development 証明書で署名したアプリと 2 つのフレームワークは、Hardened Runtime を有効にした状態で読み込まれ、動作します。Developer ID 証明書での署名と公証（notarization）は確かめていません。

サンドボックス化したアプリ（App Sandbox）では、C ABI を通じて次のことを確かめました。通知の delegate のインストールとリスナーの追加、名前付きペーストボードの作成・書き込み・読み取り・削除、アラートの表示とキャンセル、そしてオープンパネルで選んだパスを後で読み取り、続けて Share のピッカーを表示することです。そのほか（通知の表示、一般ペーストボード、保存パネル、名前を指定した共有サービス）は、サンドボックスでは確かめていません。オープンパネルと保存パネルには、利用者が選んだファイルのエンタイトルメントが必要です。[ダイアログ機能](dialog.md#macdialogmanager) の macOS の節を参照してください。

<!-- id: notification-delegate src: db25275d -->
### 通知の delegate

通知イベント（クリック、アクションボタン、テキスト入力の返信、アプリ自身の通知設定を表示するようにというシステムからのリクエスト）と、アプリがアクティブなときに表示する通知には、ライブラリの `UNUserNotificationCenter` delegate が必要です。起動が終わる前に、メインスレッドでインストールしてください。`main` の中、SwiftUI の `App.init` の中、またはアプリケーション delegate の `applicationWillFinishLaunching(_:)` までに行います。

- Swift の API: `MacNotificationManager.shared.installDelegate()`
- C ABI: アプリのネイティブコードから `ntk_notification_install()` を呼びます。起動後に自身のコードを動かし始めるランタイム（ゲームエンジンのスクリプト、Dart の isolate など）からでは、アプリを起動した応答には間に合いません。その応答は、起動時の応答ではなく通常のイベントとして届きます

ライブラリは、それまで設定されていた delegate を保持し、そこへ転送します。ライブラリが作成していない通知は、その delegate がメソッドを実装していればそちらに渡ります。独自の delegate は、ライブラリの delegate をインストールする前に設定してください。その後に別の `UNUserNotificationCenter` delegate を設定しないでください。設定すると、ライブラリがイベントを受け取れなくなります。[通知機能](notification.md#installing-the-delegate) の macOS の節を参照してください。

<!-- id: c-abi src: 936bb909 -->
### C ABI

C ABI は、C、C++、Objective-C、その他の言語からライブラリを呼ぶアプリ向けです。Swift のアプリは Swift の API を直接呼んでください。

- ヘッダーは、フレームワークから `#include <MacLibraryCApi/NativeToolkitC/Notification.h>` のように取り込むか、`dist/{{release}}/mac/include` をヘッダー検索パスに加えて `#include <NativeToolkitC/Notification.h>` と書きます。モジュールを有効にした Objective-C では `@import MacLibraryCApi;` と書けます
- どの関数も任意のスレッドから呼べます（`ntk_notification_install` だけはメインスレッド限定です）。また、どの関数もメインスレッドを待ちません。完了、イベント、受け付けた呼び出しの `release` はメインキューで非同期に届きます（`ntk_dialog_cancel` でキャンセルしたダイアログの完了は、メインキューではなくメインランループを通じてメインスレッドに届きます）。メインキューは、ランタイムが作成したスレッドではないことがあります。Dart では `NativeCallable.isolateLocal` ではなく `NativeCallable.listener` を使ってください。入口で拒否された呼び出しは、エラーを返し、戻る前に呼び出し元のスレッドで `release` を呼びます
- AppKit のアプリと同じく、アプリのメインスレッドはランループを回している必要があります。ライブラリのダイアログやパネルが開いている間もメインキューは動き続けるため、ほかの完了も届きます。アプリが `DispatchQueue.main.async` のブロックの中から開始したモーダルセッションはメインキューを占有し、ライブラリの完了はそのセッションが閉じるまで待ちます（失われはしません）
- ダイアログ、オープンパネルと保存パネル、Share には、アプリが前面にあることが必要です。つまり、アプリがアクティブで、キーウィンドウ（なければメインウィンドウ）があり、それが表示されていて、最小化されておらず、アクティブな Space にあることです。そうでない場合は `NOT_FOREGROUND` で完了します。ウィンドウのないアプリ（メニューバーのアプリ）は、C ABI ではこれらを表示できません。Swift の API は、ウィンドウがなくてもダイアログを表示できます。Share は常にそのウィンドウのコンテンツビューに表示されます。通知権限のリクエストと通知の設定画面には、アプリが前面にあることは必要ありません
- 他のアプリが一般ペーストボードに置いた内容を読み取ると、macOS がペーストを許可するかどうかを利用者に尋ねることがあります（macOS 15.4 以降）。macOS が尋ねている間も、メインスレッドは動き続けます。拒否された読み取りはエラーではなく、空として読まれます。[クリップボード機能](clipboard.md#privacy-what-macos-may-ask) の macOS の節を参照してください
- アプリバンドルのないプロセスでは、通知センターに届きうる通知の関数（読み取りの関数、`_free` の関数、内容のビルダーの設定関数、`ntk_notification_listener_remove` を除くすべて）が `NOT_SUPPORTED` を返します。`ntk_notification_install` は最初にスレッドを確認します。メインスレッド以外では、アプリバンドルの有無にかかわらず `WRONG_THREAD` を返します
- 文字列は NUL 終端の UTF-8 です。macOS では `ntk_last_system_code()` は常に 0 です

既知の制限:

- U+0000 を含む通知の識別子（ライブラリを使わずに追加した通知だけが持ちえます）と、U+0000 を含む Share のサービスのタイトルは、試験しておらず、対応していません。
- U+0000 を含むクリップボードの型識別子（他のアプリがペーストボードに置いたもの）は、その位置を U+FFFD に置き換えて報告されます。また、`ntk_clipboard_read_data_async` ではその型を読み取れません。

関数、スレッド、エラーは、各機能ページの macOS の節にある C ABI の項に記載しています。

<!-- id: crash-reports src: a2e7a22d -->
### クラッシュレポート

アプリのクラッシュレポートでは、ライブラリの行に関数名ではなくアドレスが出ます。リリースには、アドレスを関数名と行番号に直すためのデバッグシンボル（dSYM）が付いています。

1. [リリース](https://github.com/kimjh4941/native-toolkit/releases/tag/{{release}})から `native-toolkit-{{release}}-symbols-mac.zip` をダウンロードして展開します。アプリに入れた XCFramework と同じリリースのものを使ってください。dSYM には arm64 と x86_64 の両方が入っています。Intel の Mac のレポートでは、下のコマンドを `-arch x86_64` にします。
2. dSYM のフォルダーに移り（`cd native-toolkit-{{release}}-symbols-mac/macos-arm64_x86_64`）、UUID を比べます。レポートの「Binary Images」にある `MacLibrary` の UUID が、`dwarfdump --uuid MacLibrary.framework.dSYM` の出力のどれかと同じであることを確かめます。
3. 同じフォルダーで、`MacLibrary` の読み込みアドレス（「Binary Images」の行の最初のアドレス）と、調べたい行のアドレスを渡します。

   ```bash
   xcrun atos -arch arm64 -o MacLibrary.framework.dSYM/Contents/Resources/DWARF/MacLibrary -l <load address> <address>...
   ```

`MacLibraryCApi` の行には `MacLibraryCApi.framework.dSYM` を使います。クラッシュレポートを集めるサービスにも、同じ dSYM を渡せます。dSYM の中のソースファイルのフォルダー名は `x` に置き換えてあります。ファイル名と行番号は本物で、ソースはリポジトリのそのリリースのタグにあります。
