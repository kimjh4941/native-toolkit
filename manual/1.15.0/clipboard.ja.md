# Clipboard 機能

Language:

- 日本語（このページ）
- English: [clipboard.md](clipboard.md)
- 한국어: [clipboard.ko.md](clipboard.ko.md)

← [マニュアルトップへ戻る](index.ja.md)

---

## 目次

- [Android](#android)
  - [AndroidClipboardManager](#androidclipboardmanager)
    - [スレッドとコールバック](#スレッドとコールバック)
  - [セットアップ](#セットアップ)
    - [Gradle の依存関係](#gradle-の依存関係)
  - [コピー](#コピー)
    - [プレーンテキストをコピー](#プレーンテキストをコピー)
    - [プレーンテキストをコピー（空文字）](#プレーンテキストをコピー空文字)
    - [HTML テキストをコピー](#html-テキストをコピー)
    - [URI をコピー](#uri-をコピー)
    - [複数テキストをコピー](#複数テキストをコピー)
  - [コピー - 機微情報](#コピー---機微情報)
    - [機微情報テキストをコピー](#機微情報テキストをコピー)
  - [読み取り / 確認](#読み取り--確認)
    - [クリップボードを読み取る](#クリップボードを読み取る)
    - [データ有無を確認](#データ有無を確認)
    - [メタデータを取得](#メタデータを取得)
  - [クリア](#クリア)
    - [クリップボードをクリア](#クリップボードをクリア)
  - [変更監視](#変更監視)
    - [監視を開始](#監視を開始)
    - [監視を停止](#監視を停止)
  - [エラー処理](#エラー処理)
  - [C ABI](#c-abi)
    - [ビルド](#ビルド)
    - [初期化](#初期化)
    - [コピーとクリア](#コピーとクリア)
    - [読み取りと問い合わせ](#読み取りと問い合わせ)
    - [変更イベント](#変更イベント)
    - [エラー値](#エラー値)
- [iOS](#ios)
  - [IosClipboardManager](#iosclipboardmanager)
    - [スレッド](#スレッド)
    - [2 つの呼び出し方式](#2-つの呼び出し方式)
    - [既定値](#既定値)
  - [セットアップ](#セットアップ-1)
  - [スコープ](#スコープ)
    - [一般ペーストボードを使う](#一般ペーストボードを使う)
    - [名前付きペーストボードを作成](#名前付きペーストボードを作成)
    - [名前付きスコープを参照（作成しない）](#名前付きスコープを参照作成しない)
    - [ユニークペーストボードを作成](#ユニークペーストボードを作成)
    - [アクティブなペーストボードを削除](#アクティブなペーストボードを削除)
    - [名前付き / ユニークペーストボードは永続ストアではありません](#名前付き--ユニークペーストボードは永続ストアではありません)
  - [コピー](#コピー-1)
    - [プレーンテキストをコピー](#プレーンテキストをコピー-1)
    - [プレーンテキストをコピー（空文字）](#プレーンテキストをコピー空文字-1)
    - [HTML テキストをコピー](#html-テキストをコピー-1)
    - [URL をコピー](#url-をコピー)
    - [画像ファイルをコピー](#画像ファイルをコピー)
    - [画像データをコピー](#画像データをコピー)
    - [色をコピー](#色をコピー)
    - [カスタムデータをコピー](#カスタムデータをコピー)
    - [複数テキストをコピー](#複数テキストをコピー-1)
    - [複数表現をコピー](#複数表現をコピー)
  - [コピーオプション](#コピーオプション)
    - [localOnly を指定してコピー](#localonly-を指定してコピー)
    - [expirationDate を指定してコピー](#expirationdate-を指定してコピー)
  - [追記](#追記)
    - [プレーンテキストを追記](#プレーンテキストを追記)
    - [URL を追記](#url-を追記)
    - [追記はプライバシーオプションを引き継ぎません](#追記はプライバシーオプションを引き継ぎません)
  - [読み取り / 確認](#読み取り--確認-1)
    - [読み取り](#読み取り)
    - [データを読み取り](#データを読み取り)
    - [スナップショット](#スナップショット)
    - [スナップショット（型を指定）](#スナップショット型を指定)
    - [プライバシー: 確認ダイアログと通知](#プライバシー-確認ダイアログと通知)
  - [非同期ロード](#非同期ロード)
    - [テキストをロード](#テキストをロード)
    - [URL をロード](#url-をロード)
    - [画像をロード](#画像をロード)
    - [ファイルをロード](#ファイルをロード)
    - [すべてのロードをキャンセル](#すべてのロードをキャンセル)
  - [検出](#検出)
    - [パターンを検出](#パターンを検出)
    - [値を検出](#値を検出)
    - [number と probableWebSearch はクリップボード全体を分類します](#number-と-probablewebsearch-はクリップボード全体を分類します)
    - [検出にキャンセルトークンはありません](#検出にキャンセルトークンはありません)
  - [変更監視](#変更監視-1)
    - [監視を開始](#監視を開始-1)
    - [監視を停止](#監視を停止-1)
    - [フォアグラウンド復帰時の変更確認](#フォアグラウンド復帰時の変更確認)
  - [ペーストコントロール](#ペーストコントロール)
    - [ペーストコントロールを作成](#ペーストコントロールを作成)
  - [クリア](#クリア-1)
  - [エラー処理](#エラー処理-1)
  - [1 件のロードをキャンセル（RequestBox）](#1-件のロードをキャンセルrequestbox)
    - [テキストをロードしてすぐにキャンセル](#テキストをロードしてすぐにキャンセル)
    - [キャンセル済みのボックスでテキストをロード](#キャンセル済みのボックスでテキストをロード)
  - [C ABI](#c-abi-1)
    - [ビルド](#ビルド-1)
    - [ペーストボード](#ペーストボード)
    - [コピーする](#コピーする)
    - [コピーオプション、追記、クリア](#コピーオプション追記クリア)
    - [読み取る](#読み取る)
    - [ロードとキャンセル](#ロードとキャンセル)
    - [検出する](#検出する)
    - [変更イベント](#変更イベント-1)
    - [エラー値](#エラー値-1)
- [macOS](#macos)
  - [1.x からの変更点](#1x-からの変更点)
  - [MacClipboardManager](#macclipboardmanager)
    - [スレッド](#スレッド-1)
    - [2 つの呼び出し形式](#2-つの呼び出し形式)
    - [コンテンツは型識別子とバイト列の辞書です](#コンテンツは型識別子とバイト列の辞書です)
    - [既定値](#既定値-1)
    - [プライバシー: macOS が確認すること](#プライバシー-macos-が確認すること)
  - [セットアップ](#セットアップ-2)
  - [スコープ](#スコープ-1)
    - [名前付きペーストボードの作成](#名前付きペーストボードの作成)
    - [ユニークペーストボードの作成](#ユニークペーストボードの作成)
    - [現在のペーストボードの削除](#現在のペーストボードの削除)
    - [一般ペーストボードの削除（エラー 1508）](#一般ペーストボードの削除エラー-1508)
    - [空の名前でのペーストボード作成（エラー 1505）](#空の名前でのペーストボード作成エラー-1505)
  - [コピー](#コピー-2)
    - [テキストのコピー](#テキストのコピー)
    - [URL のコピー](#url-のコピー)
    - [画像のコピー](#画像のコピー)
    - [複数アイテムのコピー](#複数アイテムのコピー)
    - [複数表現のコピー](#複数表現のコピー)
    - [一部だけ貼り付けられる内容のコピー](#一部だけ貼り付けられる内容のコピー)
    - [空のコピー（エラー 1501）](#空のコピーエラー-1501)
    - [表現が空のアイテムのコピー（エラー 1502）](#表現が空のアイテムのコピーエラー-1502)
  - [コピーオプション](#コピーオプション-1)
    - [localOnly の既定値は true です](#localonly-の既定値は-true-です)
  - [追記](#追記-1)
    - [コピーしてから追記する](#コピーしてから追記する)
    - [append は追記先のプライバシー設定を引き継ぎます](#append-は追記先のプライバシー設定を引き継ぎます)
    - [所有権を失った状態での追記（エラー 1511）](#所有権を失った状態での追記エラー-1511)
  - [読み取り / 検査](#読み取り--検査)
    - [Read](#read)
    - [特定の型の読み取り](#特定の型の読み取り)
    - [Snapshot](#snapshot)
    - [型フィルタ付きの Snapshot](#型フィルタ付きの-snapshot)
    - [空フィルタでの Snapshot（エラー 1512）](#空フィルタでの-snapshotエラー-1512)
    - [Access Behavior](#access-behavior)
  - [検出](#検出-1)
    - [パターンの検出](#パターンの検出)
    - [値の検出](#値の検出)
    - [メタデータの検出](#メタデータの検出)
    - [パターンを指定しない検出（エラー 1503）](#パターンを指定しない検出エラー-1503)
    - [検出のキャンセル（RequestBox）](#検出のキャンセルrequestbox)
  - [監視](#監視)
    - [監視の開始](#監視の開始)
    - [不正な間隔（エラー 1523）](#不正な間隔エラー-1523)
    - [監視の停止](#監視の停止)
    - [複数の受け手（changes）](#複数の受け手changes)
    - [前面復帰時の変更確認](#前面復帰時の変更確認)
  - [ペーストコントロール](#ペーストコントロール-1)
    - [不正な型識別子（エラー 1504）](#不正な型識別子エラー-1504)
  - [クリア](#クリア-2)
  - [エラー処理](#エラー処理-2)
    - [1514 と 1515 について](#1514-と-1515-について)
    - [通常の利用では発生しないエラーコード](#通常の利用では発生しないエラーコード)
  - [C ABI](#c-abi-2)
    - [ビルド](#ビルド-2)
    - [ペーストボード](#ペーストボード-1)
    - [コピーする](#コピーする-1)
    - [コピーオプション、追記、クリア](#コピーオプション追記クリア-1)
    - [読み取る](#読み取る-1)
    - [検出する](#検出する-1)
    - [変更イベント](#変更イベント-2)
    - [エラー値](#エラー値-2)
    - [Swift の API との対応](#swift-の-api-との対応)

- [Windows](#windows)
  - [セットアップ](#セットアップ-3)
    - [オーナー STA スレッド](#オーナー-sta-スレッド)
    - [同期と非同期の操作](#同期と非同期の操作)
    - [書き込みオプション](#書き込みオプション)
  - [初期化 / ライフサイクル](#初期化--ライフサイクル)
    - [セッションの作成](#セッションの作成)
    - [履歴イベントのハンドラー](#履歴イベントのハンドラー)
    - [終了処理](#終了処理)
    - [破棄可能かの確認](#破棄可能かの確認)
  - [コピー](#コピー-3)
    - [プレーンテキストのコピー](#プレーンテキストのコピー)
    - [空文字列のコピー](#空文字列のコピー)
    - [HTML のコピー](#html-のコピー)
    - [ファイルのコピー](#ファイルのコピー)
    - [画像のコピー](#画像のコピー-1)
    - [独自形式のコピー](#独自形式のコピー)
    - [複数形式の同時コピー](#複数形式の同時コピー)
  - [書き込みオプション](#書き込みオプション-1)
  - [貼り付け](#貼り付け)
    - [プレーンテキストの貼り付け](#プレーンテキストの貼り付け)
    - [HTML の貼り付け](#html-の貼り付け)
    - [ファイルの貼り付け](#ファイルの貼り付け)
    - [画像の貼り付け](#画像の貼り付け)
    - [独自形式の貼り付け](#独自形式の貼り付け)
  - [検査 / クリア](#検査--クリア)
    - [形式の有無](#形式の有無)
    - [形式一覧の取得](#形式一覧の取得)
    - [優先形式の取得](#優先形式の取得)
    - [クリップボードのクリア](#クリップボードのクリア)
  - [遅延レンダリング](#遅延レンダリング)
    - [形式の予約](#形式の予約)
    - [部分状態からの復旧](#部分状態からの復旧)
  - [履歴](#履歴)
    - [履歴の利用可否](#履歴の利用可否)
    - [履歴一覧の取得](#履歴一覧の取得)
    - [履歴項目の復元](#履歴項目の復元)
    - [履歴項目の削除](#履歴項目の削除)
    - [未固定履歴のクリア](#未固定履歴のクリア)
    - [リクエストのキャンセル](#リクエストのキャンセル)
  - [エラー処理](#エラー処理-3)
  - [C ABI](#c-abi-3)
    - [セッション・リスナー・終了](#セッションリスナー終了)
    - [書き込み](#書き込み)
    - [読み取りと検査](#読み取りと検査)
    - [遅延レンダリング](#遅延レンダリング-1)
    - [クリップボード履歴](#クリップボード履歴)

---

## Android

Android 12 (API 31) 以降のシステムクリップボード（`ClipboardManager`）です。Android ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは Kotlin API を使用しています。

| API | 名前 | ヘッダー / パッケージ | 成果物 |
|---|---|---|---|
| Kotlin API | `AndroidClipboardManager` | `com.jonghyunkim.nativetoolkit.clipboard` | `android-native-toolkit-2.0.0.aar` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `android-native-toolkit-capi-2.0.0.aar` |

- 最小 SDK: Android 12 (API 31)
- 機微情報プレビュー抑止: Android 13 (API 33) 以上
- 対応範囲: コピー（プレーンテキスト・HTML・URI・複数テキスト）、機微情報のコピー、読み取り、メタデータの確認、クリア、クリップボード変更の監視です。

Android ライブラリの 2.0.0 では、Kotlin のパッケージが `android.library.*` から `com.jonghyunkim.nativetoolkit.*` に変わりました。1.x 向けに書いたコードはそのままではコンパイルできません。[Android ライブラリを 2.0.0 へ移行する](index.ja.md#android-ライブラリを-200-へ移行する)を参照してください。

### AndroidClipboardManager

`AndroidClipboardManager` はクリップボードの入口です。`getInstance(context)` はプロセスで 1 つのインスタンスを返します。保持するのは Application Context だけなので、どの `Context` を渡しても構いません。

```kotlin
import com.jonghyunkim.nativetoolkit.clipboard.AndroidClipboardManager
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent

// サンプルアプリと同じくコンポーザブルの中で取得します。それ以外の場所では getInstance を直接呼びます。
val context = LocalContext.current
val clipboardManager = remember(context) { AndroidClipboardManager.getInstance(context) }
```

コピー・読み取り・確認・クリアの操作は同期です。結果を返すか、`ClipboardDomainError` を送出します（[エラー処理](#エラー処理)を参照）。1.x の入口である `ClipboardUseCases(context)` と `ClipboardChangeMonitor` も引き続き公開されていますが、推奨する入口は `AndroidClipboardManager` です。C ABI が呼び出すのもこちらです。

#### スレッドとコールバック

| 操作 | スレッド |
|---|---|
| `copyPlainText`、`copyHtmlText`、`copyUri`、`copyMultipleText`、`clear`、`read`、`hasClip`、`getDescription`、`errorCodeOf` | 任意のスレッドです。呼び出したスレッドで実行し、システムの呼び出しが戻った時点で戻ります |
| `startObserving`、`stopObserving`、`isObserving` | メインスレッド専用です。それ以外のスレッドでは `IllegalStateException` になります |
| `changes.addListener`、`EventHub.Registration.remove` | メインスレッド専用です。それ以外のスレッドでは `IllegalStateException` になります |
| `changes` のリスナー | メインスレッドで呼ばれます。リスナーが送出した例外は捕捉してログに出力し、ほかのリスナーはそのまま呼ばれます |

---

### セットアップ

#### Gradle の依存関係

`dist/1.15.0/android/` には、AAR と、それを POM とともに収めたファイルベースの Maven リポジトリ `m2/` があります。`m2/` からライブラリを解決することを推奨します。Gradle が、ライブラリの依存する androidx ライブラリも合わせて解決するためです。

**settings.gradle.kts:**

```kotlin
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        // dist/1.15.0/android/m2 をプロジェクトにコピーしたもの
        maven { url = uri("third_party/native-toolkit-m2") }
    }
}
```

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation("io.github.kimjh4941:android-native-toolkit:2.0.0")
}
```

代わりに `android-native-toolkit-2.0.0.aar` をファイルとして追加すると、Gradle はその依存関係を知ることができないため、自分で宣言する必要があります。両方の方法の手順、依存関係の一覧、ライブラリがマニフェストに加える権限は[ライブラリ組み込み方法](index.ja.md#ライブラリ組み込み方法)にまとめています。

| 要件 | 値 |
|---|---|
| `minSdk` | 31 以上 |
| `compileSdk` | 36 以上 |
| Kotlin コンパイラ（Kotlin から呼び出す場合） | 2.1 以上 |

ライブラリは初期化処理を androidx.startup（`InitializationProvider`）に登録します。クリップボードはこれに依存しません。androidx.startup を無効にしたアプリでも、クリップボードの操作はすべて動作します。そのようなアプリは、ほかの機能のために `LibraryRuntime.ensureInitialized(activity)`（`com.jonghyunkim.nativetoolkit.common.runtime`）に現在の Activity を渡してライブラリを初期化します。[ライブラリ組み込み方法](index.ja.md#ライブラリ組み込み方法)を参照してください。

クリップボードに権限とマニフェストの設定は不要です。`content://` URI をコピーする場合（[URI をコピー](#uri-をコピー)を参照）は、そのファイルを提供できる `FileProvider` が必要です。サンプルアプリは、ライブラリが Share 機能のために宣言しているものを流用しています。その authority は `<applicationId>.native_toolkit.share.fileprovider` で、アプリの files・cache・外部 files ディレクトリを提供します。独自のプロバイダーを使いたいアプリは、`FileProvider` のサブクラス（たとえば `class ClipboardFileProvider : FileProvider()`）を独自の authority で宣言します。`androidx.core.content.FileProvider` そのものを改めて宣言すると、マニフェストのマージでライブラリのエントリと衝突します。

---

### コピー

コピーするたびに、クリップボード全体が 1 つのクリップに置き換わります。どの `ClipContent` も、省略可能な `label`（既定値 `""`）と `isSensitive`（既定値 `false`。[コピー - 機微情報](#コピー---機微情報)を参照）を受け取ります。

#### プレーンテキストをコピー

```kotlin
try {
    clipboardManager.copyPlainText(
        ClipContent.PlainText(text = "Hello from native-toolkit", label = "sample")
    )
} catch (e: ClipboardDomainError) {
    // エラー処理（エラー処理の節を参照）
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainText.png" alt="Example_ClipboardSampleScreen_CopyPlainText" width="400" />
</p>

#### プレーンテキストをコピー（空文字）

空文字は許容され、例外は発生しません。

```kotlin
clipboardManager.copyPlainText(ClipContent.PlainText(text = ""))
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainTextEmpty.png" alt="Example_ClipboardSampleScreen_CopyPlainTextEmpty" width="400" />
</p>

#### HTML テキストをコピー

`htmlText` は空にできません（`ClipboardDomainError.EmptyContent`）。`plainText` は、HTML に対応していないアプリが貼り付けるプレーンテキストの代替です。

```kotlin
clipboardManager.copyHtmlText(
    ClipContent.HtmlText(plainText = "Hello", htmlText = "<b>Hello</b>")
)
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyHtmlText.png" alt="Example_ClipboardSampleScreen_CopyHtmlText" width="400" />
</p>

#### URI をコピー

URI の文字列をコピーします。受け付けるのは `content` と `file` のスキームだけです。空の URI やそれ以外のスキームは `ClipboardDomainError.InvalidUri` を送出します。貼り付けたアプリがファイルを読めるように、`FileProvider` の `content://` URI を使ってください。

サンプルアプリは、バックグラウンドスレッドでファイルを書き込んでから、その URI をコピーします。

```kotlin
private fun prepareSampleUri(context: Context): String {
    val file = File(context.cacheDir, "clipboard_sample.txt")
    file.writeText("Clipboard sample file content")
    val uri = FileProvider.getUriForFile(
        context,
        "${context.packageName}.native_toolkit.share.fileprovider",
        file
    )
    return uri.toString()
}

scope.launch(Dispatchers.IO) {
    val uri = prepareSampleUri(context)
    withContext(Dispatchers.Main) {
        try {
            clipboardManager.copyUri(ClipContent.UriContent(uri = uri))
        } catch (e: ClipboardDomainError) {
            // エラー処理（エラー処理の節を参照）
        }
    }
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyUri.png" alt="Example_ClipboardSampleScreen_CopyUri" width="400" />
</p>

#### 複数テキストをコピー

複数のプレーンテキストを 1 つのクリップにまとめます（1 つの `ClipData` に、テキストごとに 1 つのアイテムを格納します）。リストは空にできません（`ClipboardDomainError.EmptyItemList`）。

```kotlin
clipboardManager.copyMultipleText(
    ClipContent.MultipleText(texts = listOf("first", "second", "third"))
)
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyMultipleText.png" alt="Example_ClipboardSampleScreen_CopyMultipleText" width="400" />
</p>

---

### コピー - 機微情報

`isSensitive = true` を指定すると、コピーした内容を機微情報（パスワード、ワンタイムコードなど）として示せます。ライブラリはクリップに `ClipDescription.EXTRA_IS_SENSITIVE` を設定します。

- Android 13 (API 33) 以上では、システム標準のコピー確認 UI が内容のプレビュー表示を抑止します。
- Android 12L (API 32) 以下ではシステム確認 UI 自体が存在しないため、コピー後に自前でフィードバック（`Toast` など）を表示してください。

#### 機微情報テキストをコピー

```kotlin
clipboardManager.copyPlainText(
    ClipContent.PlainText(text = "P@ssw0rd-sample", isSensitive = true)
)

if (Build.VERSION.SDK_INT <= Build.VERSION_CODES.S_V2) {
    Toast.makeText(context, "Copied (sensitive)", Toast.LENGTH_SHORT).show()
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopySensitiveText.png" alt="Example_ClipboardSampleScreen_CopySensitiveText" width="400" />
</p>

---

### 読み取り / 確認

#### クリップボードを読み取る

空のクリップボードは**正常系**であり、エラーではありません。`read()` は `null` を返します。

Android 10 以降、クリップボードを読めるのは入力フォーカスを持つアプリ（または既定のキーボード）だけです。フォーカスがないとき、たとえばウィンドウがまだフォーカスを得ていないときは、システムが何も返さず、`read()` はやはり `null` を返します。空のクリップボードとは区別できません。サンプルアプリと同じく、ユーザーの操作に応じて読み取ってください。`ClipboardDomainError.ReadNotAllowed` を送出するのは、システムが `SecurityException` で読み取りを拒否した場合だけです。

```kotlin
try {
    val result = clipboardManager.read()
    if (result != null) {
        // result.label, result.mimeTypes
        // result.items: 各アイテムの text / htmlText / uri / coercedText
    } else {
        // クリップボードが空（正常系）か、アプリに入力フォーカスがない
    }
} catch (e: ClipboardDomainError) {
    // エラー処理（エラー処理の節を参照）
}
```

各 `ClipItemData` には `text`、`htmlText`、`uri` があり、アイテムがそれを持たない場合はそれぞれ `null` です。`coercedText` は、できる範囲でプレーンテキストにした形（テキスト、なければ URI の文字列）です。`coercedText` は `content://` URI を解決してその内容を読むことはしません。

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_ReadClipboard.png" alt="Example_ClipboardSampleScreen_ReadClipboard" width="400" />
</p>

#### データ有無を確認

```kotlin
val hasClip: Boolean = clipboardManager.hasClip()
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_HasClip.png" alt="Example_ClipboardSampleScreen_HasClip" width="400" />
</p>

#### メタデータを取得

クリップの本体に触れず、メタデータだけを読み取ります（Android 12 以降の「クリップボードから貼り付けました」というアクセス通知を避けられます）。こちらもクリップボードが空の場合は `null`（正常系）を返します。

```kotlin
val info = clipboardManager.getDescription()
if (info != null) {
    // info.label, info.mimeTypes
    // info.isStyledText: 書式付き（リッチ）テキストかどうか
    // info.classificationStatus: ClipDescription.CLASSIFICATION_* の生値。取得できない場合は null
}
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_GetDescription.png" alt="Example_ClipboardSampleScreen_GetDescription" width="400" />
</p>

---

### クリア

#### クリップボードをクリア

```kotlin
clipboardManager.clear()
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_ClearClipboard.png" alt="Example_ClipboardSampleScreen_ClearClipboard" width="400" />
</p>

---

### 変更監視

クリップボードの監視はプロセスに 1 つで、`changes` のすべてのリスナー（と C ABI のリスナー）が共有します。監視とリスナーの登録は別のものです。

- `startObserving()` と `stopObserving()` は、1 つのシステムリスナーを開始・停止します。どちらも、すでにその状態であれば何もしません。状態は `isObserving()` で確認できます。
- `changes.addListener` はリスナーを追加し、その `EventHub.Registration` を返します。リスナーが変更を受け取るのは監視中だけです。リスナーが 1 つも登録されていない間に届いた変更は破棄されます。
- リスナーを削除しても監視は止まりません。監視を停止すると、すべてのリスナーに対して止まります。

これらはすべてメインスレッド専用で、リスナーもメインスレッドで呼ばれます。監視が確実に動作するのはアプリが前面にある間だけです。アプリに入力フォーカスがない間、システムは変更を通知しません（Android 10 以降）。

#### 監視を開始

サンプルアプリでは、監視するのはクリップボード画面だけなので、この画面が監視を所有します。表示されたときにリスナーを追加し、ボタンから監視を開始し、閉じるときにリスナーの削除と監視の停止の両方を行います。

```kotlin
// この画面が監視を所有します。表示中は、変更がメインスレッドで届きます。
DisposableEffect(clipboardManager) {
    val registration = clipboardManager.changes.addListener { _, _ ->
        changeCount++
        statusText = "Clipboard changed ($changeCount)"
    }
    onDispose {
        registration.remove()
        // この画面が監視の唯一の所有者だからこそ停止します。
        clipboardManager.stopObserving()
    }
}

clipboardManager.startObserving()
val isObserving: Boolean = clipboardManager.isObserving()
```

リスナーの第 2 引数はそのリスナー自身の `Registration` なので、リスナーは実行中に自分を削除できます。システムの `ClipboardManager` を取得できない場合、`startObserving()` は開始せず、`isObserving()` は `false` のままです。

#### 監視を停止

```kotlin
clipboardManager.stopObserving()
```

購読する側は、それぞれ破棄されるときに自分のリスナーを削除します。停止は事情が異なります。監視はプロセスに 1 つなので、`stopObserving()` は `changes` のすべての購読者（と C ABI のリスナー）に対して監視を止めます。上の例のように監視の所有者が 1 つの場合と違い、各購読者の破棄処理から呼ぶと、最初に閉じた画面がほかのすべての画面の監視を止めてしまいます。複数の場所から監視するアプリは、開始と停止を 1 か所に任せます。たとえばアプリ側で参照カウントを持ち、最初の購読者が来たときに `startObserving()` を、最後の購読者が去ったときに `stopObserving()` を呼びます。

---

### エラー処理

同期の操作は `ClipboardDomainError` のサブタイプを送出します。`errorCodeOf(error)` は、どの失敗も 7 つの `ClipboardErrorCode` の値のいずれかに分類します。C ABI が返すものと同じ分類です（`ClipboardErrorCode.of(error)` も同じです）。例外を読むだけで、送出される型は変わりません。

| `ClipboardDomainError` | `ClipboardErrorCode` | 送出する操作 | 原因 |
|---|---|---|---|
| `EmptyContent` | `EMPTY_CONTENT` | `copyHtmlText` | `htmlText` が空 |
| `EmptyItemList` | `EMPTY_ITEMS` | `copyMultipleText` | `texts` が空 |
| `InvalidUri` | `INVALID_URI` | `copyUri` | `uri` が空、またはスキームが `content` でも `file` でもありません。`uri` プロパティに拒否された値が入ります |
| `ClipboardUnavailable` | `UNAVAILABLE` | コピー・読み取り・確認・クリアのすべての操作 | システムの `ClipboardManager` を取得できない |
| `ReadNotAllowed` | `READ_NOT_ALLOWED` | `read` | システムが読み取りを拒否した（`SecurityException`） |
| （システムからの `SecurityException`） | `SECURITY` | それ以外の操作 | そのまま送出されます |
| （それ以外） | `UNKNOWN` | - | - |

空のクリップボードはこれらのエラーに**含まれません**。`read()` と `getDescription()` は正常系として `null` を返します。

サンプルアプリは、エラーの名前にそのコードを添えて表示します。

```kotlin
try {
    clipboardManager.copyUri(ClipContent.UriContent(uri = ""))
} catch (e: ClipboardDomainError) {
    statusText = clipboardErrorMessage(e, clipboardManager)
}

private fun clipboardErrorMessage(e: ClipboardDomainError, manager: AndroidClipboardManager): String {
    val text = when (e) {
        is ClipboardDomainError.EmptyContent -> "EmptyContent: HTML body is empty"
        is ClipboardDomainError.EmptyItemList -> "EmptyItemList: no items to copy"
        is ClipboardDomainError.InvalidUri -> "InvalidUri: ${e.uri}"
        is ClipboardDomainError.ClipboardUnavailable -> "ClipboardUnavailable"
        is ClipboardDomainError.ReadNotAllowed -> "ReadNotAllowed: app must be in foreground"
    }
    return "$text [errorCode=${manager.errorCodeOf(e)}]"
}
```

### C ABI

- C から、そして C の関数を呼べる言語（C#、Dart、Rust、Go など）から同じクリップボードを使うための API です。Kotlin と Java のアプリは、代わりに `AndroidClipboardManager` を直接呼びます。
- どの関数も任意のスレッドから呼べ、メインスレッドを**待ちません**。コピー・クリア・読み取り・問い合わせは呼び出したスレッドで実行し、結果を返します。`ntk_clipboard_start_observing` と `ntk_clipboard_stop_observing` はメインスレッドにポストされます。`NTK_CLIPBOARD_ERROR_NONE` は要求を受け付けたという意味で、監視が始まったという意味ではありません。
- 変更イベントと、受け付けたリスナーの `release` は **Android のメインスレッド**で呼ばれます。メインスレッドをブロックしないでください。また、コールバックから例外を外に出さないでください。ライブラリまで届いた例外はプロセスを終了させます。
- 読み取りは、呼び出し側が所有するハンドルで返ります。`ntk_clipboard_content` と `ntk_clipboard_description` があり、それぞれ対応する `_free` で解放します。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。リスナーの `user_data` は呼び出し側のもので、`release` が呼ばれた後に解放して構いません。
- コピーのオプションは `ntk_clipboard_copy_options` 構造体です。`NULL` はラベルなし・機微情報でない、という意味です。
- C ABI があるのは 64 ビットの ABI（`arm64-v8a`、`x86_64`）だけです。アプリには Kotlin または Java のコードも必要です（C ABI は JNI を通じて Kotlin のライブラリを呼び出します）。また、C ABI を自分で初期化しない限り、アプリの既定のプロセスから呼び出します。

#### ビルド

両方の AAR を追加し、Prefab を有効にして、APK と CMake のビルドの両方を 64 ビットの ABI に限定します。AGP は CMake のビルドが対象とするすべての ABI について Prefab パッケージを確認するため、32 ビットの ABI も対象にした CMake のビルドは CXX1210 で失敗します（マニュアルトップの [C ABI](index.ja.md#c-abi) を参照）。32 ビットのコードも同梱するアプリは、32 ビットの端末には `libntk.so` なしでインストールされます。クラッシュはしませんが、ライブラリの読み込みが失敗し（C# では `DllNotFoundException`、Dart では `DynamicLibrary.open` からの例外）、アプリ側でそれを処理する必要があります。

**app/build.gradle.kts:**

```kotlin
android {
    defaultConfig {
        minSdk = 31
        // APK に含める ABI です。
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        // CMake のビルドが対象とする ABI です。ここに挙げる ABI はすべて Prefab パッケージに存在する必要があります。
        externalNativeBuild {
            cmake { abiFilters("arm64-v8a", "x86_64") }
        }
    }
    externalNativeBuild {
        cmake { path = file("src/main/cpp/CMakeLists.txt") }
    }
    buildFeatures { prefab = true }
}

dependencies {
    implementation("io.github.kimjh4941:android-native-toolkit-capi:2.0.0")
    implementation("io.github.kimjh4941:android-native-toolkit:2.0.0")
}
```

**CMakeLists.txt:**

```cmake
find_package(ntk REQUIRED CONFIG)

add_library(app SHARED app.c)
target_link_libraries(app PRIVATE ntk::ntk)
```

ヘッダーは `NativeToolkitC/Common.h`、`NativeToolkitC/Android.h`、`NativeToolkitC/Clipboard.h` です。AAR は R8 の keep ルールを同梱しています。バインディング生成ツール（ClangSharp、bindgen、ffigen）向けに、同じヘッダーが `dist/1.15.0/android/include/NativeToolkitC/` にもあります。

#### 初期化

既定では呼ぶものはありません。capi の AAR が、アプリの起動時に androidx.startup を通じて C ABI を初期化します。初期化が済むまで、`ntk_clipboard_error` を返すクリップボードの関数はすべて `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` を返します（引数のエラーが先に報告されます）。読み取り用の関数と `_free` の関数は、初期化に関係なく動作します。

アプリが androidx.startup を無効にしている場合、既定以外のプロセスで動く場合、`libntk.so` を `dlopen` だけで読み込む場合、独自の `ContentProvider`（androidx.startup より先に動くことがあります）から呼び出す場合は、`ntk_android_init` を自分で呼びます。この関数は待たず、何度呼んでも構いません。初期化が済んでいれば `NTK_ANDROID_ERROR_NONE` を返します。

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>

/* JNI のコードから呼びます。env: 呼び出しスレッドの JNIEnv*。context: 任意の Context
   （jobject）。ヘッダーが jni.h を必要としないように、どちらも void* で渡します。 */
static int32_t init_native_toolkit(void* env, void* context)
{
    ntk_android_error error = ntk_android_init(env, context);
    if (error == NTK_ANDROID_ERROR_IN_PROGRESS || error == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* まだ準備ができていません。後でもう一度呼びます。 */
    } else if (error == NTK_ANDROID_ERROR_CLASS_NOT_FOUND) {
        /* Kotlin のクラスがないか、名前が変わっています（R8）。呼び直しても解決しません。 */
    }
    return ntk_android_is_initialized();   /* 初期化済みなら 0 以外 */
}
```

Kotlin のコードからは、代わりに `NativeToolkitCApi.init(context)` を呼べます。

#### コピーとクリア

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* プレーンテキストです。NULL のオプションはラベルなし・機微情報でない、です。空文字列も有効です。 */
ntk_clipboard_error error = ntk_clipboard_copy_text("Hello from native-toolkit", NULL);

/* ラベルや機微情報のフラグを指定する場合は、構造体を 0 で埋めてから struct_size を設定します。 */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.label = "sample";
error = ntk_clipboard_copy_text("Hello from native-toolkit", &options);

memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.sensitive = 1;
error = ntk_clipboard_copy_text("P@ssw0rd-sample", &options);

/* HTML とそのプレーンテキストです。空の html は EMPTY_CONTENT、NULL の plain_text は "" です。 */
error = ntk_clipboard_copy_html("<b>Hello</b>", "Hello", NULL);

/* content:// URI です。空の URI やほかのスキームは INVALID_URI です。 */
const char* uri = "content://com.example.app.native_toolkit.share.fileprovider/cache/clipboard_sample.txt";
error = ntk_clipboard_copy_uri(uri, NULL);

/* 複数のテキストを 1 つのクリップにまとめます。count が 0 なら EMPTY_ITEMS です。 */
const char* texts[3];
texts[0] = "first";
texts[1] = "second";
texts[2] = "third";
error = ntk_clipboard_copy_texts(texts, 3, NULL);

/* クリップボードを空にします。 */
error = ntk_clipboard_clear();
```

#### 読み取りと問い合わせ

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

ntk_clipboard_content* content = NULL;
ntk_clipboard_error error = ntk_clipboard_read(&content);
if (error == NTK_CLIPBOARD_ERROR_NONE && content == NULL) {
    /* 空か、アプリに入力フォーカスがありません。この 2 つは区別できません。 */
} else if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* label = ntk_clipboard_content_label(content, NULL);   /* ない場合は NULL */
    size_t mime_count = ntk_clipboard_content_mime_type_count(content);
    size_t item_count = ntk_clipboard_content_item_count(content);
    size_t i;
    for (i = 0; i < mime_count; ++i) {
        const char* mime_type = ntk_clipboard_content_mime_type_at(content, i, NULL);
        (void)mime_type;
    }
    for (i = 0; i < item_count; ++i) {
        size_t size = 0;
        /* アイテムがそれを持たない場合は、それぞれ NULL です。 */
        const char* text = ntk_clipboard_content_item_text_at(content, i, &size);
        const char* html = ntk_clipboard_content_item_html_at(content, i, NULL);
        const char* uri = ntk_clipboard_content_item_uri_at(content, i, NULL);
        const char* coerced = ntk_clipboard_content_item_coerced_text_at(content, i, NULL);
        (void)text; (void)html; (void)uri; (void)coerced;
    }
    (void)label;
    ntk_clipboard_content_free(content);
} else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
    /* システムが読み取りを拒否しました。 */
}

/* クリップがあるかどうかです。失敗はエラーとして返り、0 にはなりません。 */
int32_t has_clip = 0;
error = ntk_clipboard_has_clip(&has_clip);

/* クリップの本体を読まずに、メタデータを取得します。クリップボードが空なら NULL です。 */
ntk_clipboard_description* description = NULL;
error = ntk_clipboard_get_description(&description);
if (error == NTK_CLIPBOARD_ERROR_NONE && description != NULL) {
    const char* label = ntk_clipboard_description_label(description, NULL);
    size_t mime_count = ntk_clipboard_description_mime_type_count(description);
    const char* first = ntk_clipboard_description_mime_type_at(description, 0, NULL);   /* 範囲外なら NULL */
    int32_t styled = ntk_clipboard_description_is_styled_text(description);
    int32_t classification = ntk_clipboard_description_classification_status(description);   /* -1: 報告なし */
    (void)label; (void)mime_count; (void)first; (void)styled; (void)classification;
    ntk_clipboard_description_free(description);
}
```

`Common.h` は Windows と共通で、`ntk_string`、`ntk_bytes`、`ntk_string_list` のハンドルも宣言しています。Android 2.0.0 には `ntk_bytes` や `ntk_string_list` のハンドルを返す関数はありません。これらの補助関数は共通ヘッダーのために存在し、ほかの読み取り用の関数と同じく `NULL` を受け付けます。

```c
#include <NativeToolkitC/Common.h>

/* 読み取り用の関数は NULL のハンドルに NULL か 0 を返し、_free は NULL に対して何もしません。 */
ntk_bytes* bytes = NULL;
const uint8_t* data = ntk_bytes_data(bytes);       /* NULL */
size_t byte_count = ntk_bytes_size(bytes);         /* 0 */
ntk_bytes_free(bytes);

ntk_string_list* list = NULL;
size_t count = ntk_string_list_count(list);        /* 0 */
const char* first = ntk_string_list_at(list, 0, NULL);   /* NULL */
ntk_string_list_free(list);

ntk_string* text = NULL;
size_t length = ntk_string_size(text);             /* 0 */
ntk_string_free(text);
(void)data; (void)byte_count; (void)count; (void)first; (void)length;
```

#### 変更イベント

リスナーを追加しただけでは監視は始まらず、削除しても監視は止まりません。監視はそれぞれ専用の関数で開始・停止します。監視は Kotlin API が使うものと同じなので、`ntk_clipboard_stop_observing` は Kotlin のリスナーに対しても監視を止めます。`isObserving` にあたる C の関数はありません。

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* Android のメインスレッドで呼ばれます。短く済ませ、例外を外に出さないでください。 */
    (void)user_data;
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 必ず 1 回だけ呼ばれます。リスナーを削除した後にメインスレッドで、または失敗した場合は
       ntk_clipboard_add_change_listener が戻る前に呼ばれます。user_data はここで解放します。 */
    (void)user_data;
}

void* state = NULL;   /* 独自の状態です。user_data として渡し返されます */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(
    &on_clipboard_changed, state, &release_listener_state, &listener);   /* release は NULL でも構いません */

/* メインスレッドにポストされます。NONE は受け付けたという意味です。再度呼んでも何もしません。 */
error = ntk_clipboard_start_observing();

/* 後で。remove の後はハンドルが無効になります。メインスレッドで削除した場合、リスナーはそれ以降
   呼ばれません。別のスレッドから削除した場合は、release が実行されるまで呼び出しが届くことがあります。 */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing();
```

#### エラー値

`ntk_clipboard_error` は、上の関数のうち、読み取り用の関数、`_free` の関数、`ntk_clipboard_listener_remove` を除くすべての戻り値です。Android では `ntk_last_system_code()` は常に 0 です。引数は初期化より先に確認されるため、C ABI の初期化前でも、不正な引数にはそれぞれのエラーが返ります。

| 値 | 名前 | 条件 | `ClipboardErrorCode` |
|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 成功 | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | `NULL` の引数、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 以外の予約フィールド | - |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | C ABI の初期化前に呼ばれた | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | このバージョンが知らない構造体の部分に 0 以外の値がある | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | それ以外のすべて。JNI の失敗も含みます（詳細は logcat にあります） | `UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | メモリの確保に失敗した | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | `ntk_clipboard_copy_html` の `html` が空 | `EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | `ntk_clipboard_copy_texts` の `count` が 0 | `EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | 空の URI、または `content` と `file` 以外のスキーム | `INVALID_URI` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | システムの `ClipboardManager` を取得できない | `UNAVAILABLE` |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | システムが読み取りを拒否した | `READ_NOT_ALLOWED` |
| 11 | `NTK_CLIPBOARD_ERROR_SECURITY` | システムからのそれ以外の `SecurityException` | `SECURITY` |

| Kotlin API | C ABI |
|---|---|
| `AndroidClipboardManager.getInstance` | なし（関数はグローバルです） |
| `copyPlainText` / `copyHtmlText` / `copyUri` / `copyMultipleText` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_uri` / `_copy_texts` |
| `ClipContent` の `label` と `isSensitive` | `ntk_clipboard_copy_options`（`label`、`sensitive`） |
| `clear` | `ntk_clipboard_clear` |
| `read` と `ClipReadResult` | `ntk_clipboard_read` と `ntk_clipboard_content_label` / `_content_mime_type_count` / `_content_mime_type_at` / `_content_item_count` / `_content_item_text_at` / `_content_item_html_at` / `_content_item_uri_at` / `_content_item_coerced_text_at` / `_content_free` |
| `hasClip` | `ntk_clipboard_has_clip` |
| `getDescription` と `ClipDescriptionInfo` | `ntk_clipboard_get_description` と `ntk_clipboard_description_label` / `_description_mime_type_count` / `_description_mime_type_at` / `_description_is_styled_text` / `_description_classification_status` / `_description_free` |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing` / `_stop_observing` |
| `isObserving` | なし |
| `changes.addListener` / `EventHub.Registration.remove` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove` |
| `errorCodeOf` と `ClipboardErrorCode` | 戻り値の `ntk_clipboard_error` |

---

## iOS

iOS 18.0 以降のシステムペーストボード（`UIPasteboard`）です。iOS ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | 成果物 |
|---|---|---|---|
| Swift API | `IosClipboardManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_clipboard_*` | `<IosLibraryCApi/NativeToolkitC/Clipboard.h>` | `ios-native-toolkit-capi-2.0.0.xcframework`（`ios-native-toolkit-2.0.0.xcframework` と組み合わせて使います） |

- 最小デプロイメントターゲット: iOS 18.0
- Xcode: Swift API を使ってビルドするには 26.3 以降
- 対応範囲: コピーと追記、同期読み取り、メタデータのスナップショット、名前付き・ユニークペーストボード、リクエストごとにキャンセルできる `NSItemProvider` による非同期ロード、パターン検出、変更監視、配置するだけで使える `UIPasteControl` ペーストボタン（Swift API のみ）です。

iOS ライブラリの 2.0.0 でも、モジュール名は `IosLibrary` のままで、1.x のクリップボードの宣言も変わっていません。`RequestBox` を使って任意のスレッドからキャンセルできるロードが加わりました（[1 件のロードをキャンセル（RequestBox）](#1-件のロードをキャンセルrequestbox)を参照）。ほかの機能とアプリ全体で変わる点は、[iOS ライブラリを 2.0.0 へ移行する](index.ja.md#ios-ライブラリを-200-へ移行する)にまとめています。

### IosClipboardManager

`IosClipboardManager` はクリップボードの入口です。通常の用途では `IosClipboardManager.shared` のインスタンスを使います。

```swift
import IosLibrary

let manager = IosClipboardManager.shared
```

#### スレッド

| メンバー | スレッド |
|---|---|
| `shared` とすべての操作 | メインアクターです。SwiftUI と UIKit のコードは既にメインアクター上で動いています。ほかのコンテキストからは `await MainActor.run { ... }` を使います。ペーストボード自体はメインスレッドで使われます |
| `cancelLoad(_:)` | 任意のスレッドです。メインスレッドを待つことはありません。`shared` を読めない場所（メインアクターの外）では、静的な形式の `IosClipboardManager.cancelLoad(box)` を呼びます |
| コールバック形式の完了ハンドラー | メインアクターで 1 回だけ呼ばれます |
| `startObserving` の `onEvent` | メインスレッドで呼ばれます |
| `init(timeouts:limits:)` で作成したマネージャーの解放 | 任意のスレッドです。後片付け（オブザーバーの削除とロードのキャンセル）は、メインアクターで 1 回だけ実行されます |

`read` と `readData` は、iOS がユーザーにペーストの許可を求めている間、メインスレッドを止めることがあります。[読み取り](#読み取り)を参照してください。

#### 2 つの呼び出し方式

値を扱うすべての操作に、次の 2 つの形式があります。

- `async throws`（Swift 呼び出し元に推奨）: 型付きの値を返し、失敗時は `ClipboardError` を throw します。
- コールバック: `(isSuccess, value?, errorCode?, errorMessage?)`。戻り値のない操作は `(isSuccess, errorCode?, errorMessage?)` です。

```swift
// async throws（Swift 呼び出し元に推奨）
Task {
    do {
        try await IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample"))
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}

// コールバック（同等）
IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample")) { isSuccess, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil", errorMessage ?? "nil")
}
```

`cancelAllLoads`、`cancelLoad(_:)`、`startObserving`、`stopObserving`、`checkForegroundChange`、`makePasteControl` は同期的に完了するため、同期形式のみを提供します。

以降の例は、サンプルアプリと同じく `async throws` 形式を使用します。SwiftUI の `Button` アクションは同期のため、各呼び出しを `Task { ... }` で包んでいます。

#### 既定値

| 設定 | 既定値 |
|---|---|
| コピーの最大サイズ | 64 MiB |
| ロードの最大サイズ | 64 MiB |
| 画像の最大ピクセル数 | 100,000,000 |
| 検出のタイムアウト | 5 秒 |
| プロバイダロードのタイムアウト | 15 秒 |
| 画像エンコードのタイムアウト | 10 秒 |

`IosClipboardManager(timeouts:limits:)` は、`ClipboardTimeouts` と `ClipboardLimits` から、別の値を持つインスタンスを生成します。どちらのイニシャライザーも、すべての値が 0 より大きくない限り（タイムアウトはさらに有限でない限り）`nil` を返します。そのようなインスタンスは、ロード、監視、変更回数の基準値をそれぞれ独自に持ちます。通常の用途では `shared` を使用してください。C ABI は常に `shared` を使います。

---

### セットアップ

1. `ios-native-toolkit-2.0.0.xcframework` を Xcode プロジェクトに追加します。プロジェクトにドラッグし、ターゲットの Frameworks, Libraries, and Embedded Content で "Embed & Sign" に設定します。
2. クリップボードを使用するファイルでライブラリをインポートします。

```swift
import IosLibrary
```

クリップボードには、初期化も `Info.plist` への記載も不要です。フレームワークは独自のプライバシーマニフェスト（`PrivacyInfo.xcprivacy`）を同梱しています。

---

### スコープ

すべての操作は `scope: PasteboardScope` パラメータを受け取り、既定値は `.general` です。一般ペーストボードはすべてのアプリと共有され、起動をまたいで保持されます。名前付き・ユニークペーストボードは、起動中のアプリ同士でデータを受け渡すためのものです。

```swift
public enum PasteboardScope {
    case general
    case named(String)   // 同一 Team ID のアプリと共有
    case unique(String)  // withUniqueName() で作成。名前は出力値
}
```

#### 一般ペーストボードを使う

`.general` は既定値のため、省略もできます。

```swift
let scope: PasteboardScope = .general
```

#### 名前付きペーストボードを作成

`createPasteboard(.named(_:))` は、その名前のペーストボードが存在すれば解決し、なければ作成します。戻り値の `PasteboardScope` を以降の呼び出しに渡してください。空の名前は `CLIPBOARD_INVALID_NAME` で失敗します。

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(
        .named("com.jonghyunkim.nativetoolkit.example.sample")
    )
    // scope == .named("com.jonghyunkim.nativetoolkit.example.sample")
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CreateNamedPasteboard.png" alt="Example_IosClipboardManager_CreateNamedPasteboard" width="400" />
</p>

#### 名前付きスコープを参照（作成しない）

作成せずに名前を参照することもできますが、何かが作成するまでは、その名前に対する操作はすべて `CLIPBOARD_UNAVAILABLE` で失敗します。

```swift
let scope = PasteboardScope.named("com.jonghyunkim.nativetoolkit.example.sample")
```

#### ユニークペーストボードを作成

`.unique` は名前の生成をシステムに任せます。生成された名前は戻り値のスコープに含まれるため、そのペーストボードを再度使う場合は保持しておいてください。

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(.unique)
    // scope == .unique("<システムが生成した名前>")
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CreateUniquePasteboard.png" alt="Example_IosClipboardManager_CreateUniquePasteboard" width="400" />
</p>

#### アクティブなペーストボードを削除

```swift
Task {
    try await IosClipboardManager.shared.removePasteboard(scope)
}
```

`.general` を削除しようとすると `ClipboardError.cannotRemoveGeneralPasteboard` を throw します。存在しない名前の削除は成功します。削除後は、そのスコープに対する操作はすべて `CLIPBOARD_UNAVAILABLE` で失敗します（サンプルアプリの "Probe Last Removed Scope" ボタンは、削除したスコープを読み取ってこれを示します）。

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_RemovePasteboard.png" alt="Example_IosClipboardManager_RemovePasteboard" width="400" />
</p>

#### 名前付き / ユニークペーストボードは永続ストアではありません

`createPasteboard(.named(_:))` や `.unique` で作成したペーストボードは永続化を意図したものではありませんが、**作成したアプリの終了時に内容が破棄される保証もありません**。iOS 18.7.2 での実測では、アプリを強制終了して再起動した後も、終了前に書き込んだ名前付きペーストボードを読み取れました。システムは、そうしたペーストボードがいつ回収されるかを規定していません。

これらのスコープは起動中のアプリ同士でデータを受け渡す用途にのみ使用し、**機微データは `removePasteboard(_:)` で明示的に削除してください**。アプリの終了に破棄を期待しないでください。強制終了では `deinit` が実行されないため、ライブラリが終了時にクリーンアップを行っても、この状況には対処できません。

設計上、作成元アプリより長く存続させる必要がある共有には、App Group の共有コンテナを使用してください。これは本ライブラリの対応範囲外です。

---

### コピー

`copy` はペーストボードの内容を置き換えます。`ClipboardContent` が、対応するすべての形式を表します。

#### プレーンテキストをコピー

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("Hello from IosLibraryExample"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyPlainText.png" alt="Example_IosClipboardManager_CopyPlainText" width="400" />
</p>

#### プレーンテキストをコピー（空文字）

空文字も許容され、throw しません。

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText(""), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyPlainTextEmpty.png" alt="Example_IosClipboardManager_CopyPlainTextEmpty" width="400" />
</p>

#### HTML テキストをコピー

2 つの表現を持つ 1 つのアイテムとして書き込まれるため、HTML を扱えないアプリでもプレーンテキストのフォールバックを取得できます。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .htmlText(plain: "plain body", html: "<b>html body</b>"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyHtmlText.png" alt="Example_IosClipboardManager_CopyHtmlText" width="400" />
</p>

#### URL をコピー

URL は文字列として渡し、ライブラリ内で検証します。`http` / `https` / `file` スキームのみを受け付け、それ以外は `ClipboardError.invalidURL` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(.url("https://www.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyURL.png" alt="Example_IosClipboardManager_CopyURL" width="400" />
</p>

#### 画像ファイルをコピー

ファイルパスから画像を読み込みます。パスが存在しない場合は `ClipboardError.fileNotFound`、画像としてデコードできない場合は `ClipboardError.imageLoadFailed` を throw します。画像のデコードとエンコードは、ペーストボードに書き込む前にメインアクターの外で行います。

```swift
Task {
    guard let path = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png")?.path else { return }
    try await IosClipboardManager.shared.copy(.imageFile(path: path), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyImageFile.png" alt="Example_IosClipboardManager_CopyImageFile" width="400" />
</p>

#### 画像データをコピー

画像のバイト列を、既知の画像 UTI を明示して書き込みます。画像としてデコードできないデータは `ClipboardError.invalidImageData` を throw します。

```swift
Task {
    guard let url = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png"),
          let data = try? Data(contentsOf: url) else { return }
    try await IosClipboardManager.shared.copy(
        .imageData(data, utType: "public.png"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyImageData.png" alt="Example_IosClipboardManager_CopyImageData" width="400" />
</p>

#### 色をコピー

RGBA の各成分は有限値かつ `0.0...1.0` の範囲である必要があります。範囲外の場合は `ClipboardError.invalidColor` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .color(red: 0.2, green: 0.4, blue: 0.8, alpha: 1.0),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyColor.png" alt="Example_IosClipboardManager_CopyColor" width="400" />
</p>

#### カスタムデータをコピー

アプリ定義の UTI で任意のバイト列を書き込みます。UTI は構文が検証され、不正な場合は `ClipboardError.invalidTypeIdentifier` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .customData(Data([0xCA, 0xFE]), utType: "com.jonghyunkim.nativetoolkit.example.custom"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyCustomData.png" alt="Example_IosClipboardManager_CopyCustomData" width="400" />
</p>

アプリの `Info.plist` に宣言していないカスタム UTI は `public.data` に適合しないため、`public.data` としてのファイルロードでは見つかりません。汎用ファイルとしてロードさせたい場合は、`public.data` 自体を指定してください。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .customData(Data(repeating: 0x41, count: 64), utType: "public.data"),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyFileFixture.png" alt="Example_IosClipboardManager_CopyFileFixture" width="400" />
</p>

#### 複数テキストをコピー

同じ形式のプレーンテキストを複数書き込みます。空配列は `ClipboardError.emptyItemList` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .multipleText(["first", "second", "third"]),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyMultipleText.png" alt="Example_IosClipboardManager_CopyMultipleText" width="400" />
</p>

#### 複数表現をコピー

1 つのアイテムに複数の表現を UTI をキーとして持たせます。受け取る側のアプリが解釈できる表現を選びます。空の辞書は `ClipboardError.emptyItemList` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .multiRepresentation([
            "public.plain-text": Data("multi representation".utf8),
            "public.utf8-plain-text": Data("multi representation".utf8)
        ]),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyMultiRepresentation.png" alt="Example_IosClipboardManager_CopyMultiRepresentation" width="400" />
</p>

---

### コピーオプション

`ClipboardCopyOptions` は `copy` のプライバシー設定を表します。既定値は `localOnly: true`、有効期限なしです。

```swift
public struct ClipboardCopyOptions {
    public let localOnly: Bool       // 近くのデバイスへ転送しない（ユニバーサルクリップボード）
    public let expirationDate: Date? // この時刻を過ぎるとシステムがアイテムを破棄する
    public static let `default` = ClipboardCopyOptions(localOnly: true, expirationDate: nil)
}
```

#### localOnly を指定してコピー

`localOnly: true` は、ユニバーサルクリップボードで近くのデバイスへアイテムを渡さないようシステムに要求します。デバイス間の転送を意図する場合にのみ `false` を指定してください。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("LOCALONLY-BODY"),
        options: ClipboardCopyOptions(localOnly: true, expirationDate: nil),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyLocalOnly.png" alt="Example_IosClipboardManager_CopyLocalOnly" width="400" />
</p>

#### expirationDate を指定してコピー

指定する日時は未来である必要があります。過去の日時は `ClipboardError.invalidExpirationDate` を throw します。

```swift
Task {
    try await IosClipboardManager.shared.copy(
        .plainText("expiring body"),
        options: ClipboardCopyOptions(
            localOnly: true,
            expirationDate: Date().addingTimeInterval(30)
        ),
        scope: scope
    )
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyExpiring.png" alt="Example_IosClipboardManager_CopyExpiring" width="400" />
</p>

---

### 追記

`append` は、既にペーストボードにあるアイテムを置き換えずに、その後ろにアイテムを追加します。

#### プレーンテキストを追記

```swift
Task {
    try await IosClipboardManager.shared.append(.plainText("appended item"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_AppendPlainText.png" alt="Example_IosClipboardManager_AppendPlainText" width="400" />
</p>

#### URL を追記

```swift
Task {
    try await IosClipboardManager.shared.append(.url("https://developer.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_AppendURL.png" alt="Example_IosClipboardManager_AppendURL" width="400" />
</p>

#### 追記はプライバシーオプションを引き継ぎません

`append` は `ClipboardCopyOptions` を受け取れず、直前の `copy` で指定した `localOnly` / `expirationDate` が追記したアイテムに適用される保証もありません。**機微データには必ず `copy(_:options:)` を使用してください。**

---

### 読み取り / 確認

#### 読み取り

ペーストボードを同期的に読み取ります。読み取るのは、各アイテムの型識別子、テキスト、URL です。大きなペイロード（画像のバイト列）は結果に含まれず、UTI のみが報告されます。空のペーストボードはエラーではなく**正常な状態**で、`numberOfItems` が `0` になります。

```swift
Task {
    let result = try await IosClipboardManager.shared.read(scope: scope)
    print(result.numberOfItems)
    for item in result.items {
        // item.typeIdentifiers, item.text, item.urlString, item.imageDataUTType
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Read.png" alt="Example_IosClipboardManager_Read" width="400" />
</p>

**`read` はメインスレッドを止めることがあります。** ほかのアプリが書き込んだ内容の場合、iOS はユーザーにペーストの許可を求め、`read` はその回答をメインスレッドで待ちます。ユーザーが答えるまで、アプリは応答しません。実機（iOS 18.7.2）での測定では、ユーザーが答えるまでの 44 秒間メインスレッドが止まり、システムはアプリを終了しませんでした。iOS 26.2 のシミュレーターでは、アプリがバックグラウンドにある間にも確認ダイアログが表示されました。自分のアプリが書き込んだ内容は、確認ダイアログなしで読み取れます。

- `read` と `readData` は、メインスレッドが待ってもよい場所でだけ呼んでください。たとえば、ペーストを求めるタップへの応答です。
- メインスレッドを止めずに読み取るには、[`loadItem`](#非同期ロード) を使います。回答を待つ間は、リクエストボックスを使って任意のスレッドからキャンセルできます（[1 件のロードをキャンセル（RequestBox）](#1-件のロードをキャンセルrequestbox)を参照）。
- 拒否されたペーストはエラーではありません。`read` は型識別子もテキストも持たない 1 つのアイテムを返し、`readData` は `nil` を返します。

#### データを読み取り

指定した UTI で登録されたバイト列を返します。一致するアイテムがない場合は `nil` を返します。`read` と同じく、ユーザーがペーストを許可するのをメインスレッドで待つことがあります。

```swift
Task {
    let data = try await IosClipboardManager.shared.readData(utType: "public.png", scope: scope)
    print(data?.count ?? 0)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_ReadData.png" alt="Example_IosClipboardManager_ReadData" width="400" />
</p>

#### スナップショット

本文に触れず、メタデータのみを読み取ります。事前確認にはこちらを使用してください。iOS 16 以降の許可ダイアログと iOS 14 以降のアクセス通知のいずれも発生させないと Apple が明記している API のみで構成しています。`typeIdentifiers` は最初のアイテムの型を、`allTypeIdentifiers` はすべてのアイテムの型をペーストボード上の順に保持します。

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(scope: scope)
    // snapshot.hasStrings, snapshot.hasURLs, snapshot.hasImages, snapshot.hasColors
    // snapshot.numberOfItems, snapshot.typeIdentifiers, snapshot.allTypeIdentifiers
    if snapshot.hasStrings {
        // ペースト用の UI を表示する
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Snapshot.png" alt="Example_IosClipboardManager_Snapshot" width="400" />
</p>

`hasStrings` では、特定の型としてのペーストが成功するかどうかは判断できません。たとえば `public.vcard` は `public.plain-text` のサブタイプではなく兄弟型のため、`hasStrings` を満たしていてもプレーンテキストとしてはロードできません。受け付ける型は明示的に宣言してください（[ペーストコントロール](#ペーストコントロール)を参照）。

#### スナップショット（型を指定）

`matchingTypes` を渡すと、指定した型を持つアイテムのインデックスも取得できます。`matchingTypes` を指定しなかった場合、`matchingItemIndexes` は `nil` になります。

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(
        matchingTypes: ["public.plain-text"],
        scope: scope
    )
    print(snapshot.matchingItemIndexes ?? [])
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_SnapshotMatching.png" alt="Example_IosClipboardManager_SnapshotMatching" width="400" />
</p>

#### プライバシー: 確認ダイアログと通知

`read` / `readData` / `loadItem` / `detectValues` はペーストボードからデータを取得するため、システムの判断により iOS 16 以降の許可ダイアログや iOS 14 以降のアクセス通知が表示されることがあります。事前確認には `snapshot` と `detectPatterns` を使用してください。

| 操作 | ユーザーにペーストの許可を求めるとき |
|---|---|
| `read`、`readData` | 回答をメインスレッドで待ちます。拒否されたペーストは空のアイテム / `nil` を返します |
| `loadItem` | メインスレッドを止めません。15 秒のタイムアウトには回答までの時間も含まれます（`CLIPBOARD_TIMED_OUT`。その後の回答では何も届きません）。拒否されたペーストは `CLIPBOARD_LOAD_FAILED` です |
| `detectValues` | メインスレッドを止めません。5 秒のタイムアウトには回答までの時間も含まれます（`CLIPBOARD_TIMED_OUT`）。拒否されたペーストは `CLIPBOARD_DETECTION_FAILED` です |

`UIPasteControl`（`makePasteControl` 経由）は iOS 16 以降の許可ダイアログを回避しますが、iOS 14 以降のアクセス通知も回避すると Apple は明記していません。いずれかが表示されないことを前提にする場合は、対象 OS バージョンの実機で確認してください。

---

### 非同期ロード

`loadItem` は、最初に一致したアイテムを `NSItemProvider` 経由で解決します。表現の変換や、メインスレッド外での画像デコードが可能です。`read` だけでは足りない場合や、メインスレッドにペーストの確認ダイアログを待たせたくない場合に使用してください（[プライバシー: 確認ダイアログと通知](#プライバシー-確認ダイアログと通知)を参照）。

#### テキストをロード

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.text, scope: scope)
    if case .text(let value) = item {
        print(value.count)
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadText.png" alt="Example_IosClipboardManager_LoadText" width="400" />
</p>

#### URL をロード

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.url, scope: scope)
    if case .url(let value) = item {
        print(value)
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadURL.png" alt="Example_IosClipboardManager_LoadURL" width="400" />
</p>

#### 画像をロード

画像はバックグラウンドの executor 上で PNG に再エンコードされるため、戻り値の UTI は常に `public.png` になります。

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(.image, scope: scope)
    if case .imageData(let data, let utType) = item {
        print(data.count, utType)
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadImage.png" alt="Example_IosClipboardManager_LoadImage" width="400" />
</p>

#### ファイルをロード

アイテムを一時ファイルにコピーし、その URL を引き渡します。**戻り値の URL とその親ディレクトリの所有権は呼び出し元に移る**ため、使い終わったら削除してください。引き渡されなかったファイル（失敗・キャンセル・タイムアウト）は、ライブラリ内部でクリーンアップします。

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(
        .file(utType: "public.data"),
        scope: scope
    )
    if case .file(let url) = item {
        let size = (try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? -1
        print(size)
        // ファイル単体ではなく、ライブラリが引き渡したディレクトリを削除します。
        try? FileManager.default.removeItem(at: url.deletingLastPathComponent())
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadFile.png" alt="Example_IosClipboardManager_LoadFile" width="400" />
</p>

`ClipboardLoadedItem` をはじめ、ライブラリの列挙型は frozen ではありません。サンプルアプリと同じく、列挙型に対する `switch` には `@unknown default` の分岐が必要です。

#### すべてのロードをキャンセル

キャンセルされたロードは、`async throws` 形式では `ClipboardError.cancelled`（`CLIPBOARD_CANCELLED`）を throw し、コールバック形式では同じコードとともに `isSuccess == false` を報告します。呼び出し元は、これを無視してよい正常な結果として扱えます。キャンセルの方法は 4 つあります。

| 方法 | キャンセルするもの | スレッド |
|---|---|---|
| `cancelAllLoads()` | このマネージャーの保留中のロードすべて（`loadItem` の 3 つの形式のすべて）。後から開始したロードはキャンセルされません | メインアクター |
| コールバック形式が返す `ClipboardLoadToken` の `cancel()` | そのロード | メインアクター |
| `async` 形式を待っているタスクのキャンセル | そのロード | 任意 |
| `loadItem(_:scope:requestBox:completion:)` の `RequestBox` を渡した `cancelLoad(_:)` | そのロード。開始前でもキャンセルできます | 任意 |

```swift
IosClipboardManager.shared.cancelAllLoads()
```

コールバック形式は `ClipboardLoadToken` を返すため、個別のロードだけをキャンセルすることもできます。

```swift
let token = IosClipboardManager.shared.loadItem(.image, scope: scope) { isSuccess, item, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil")
}
token.cancel()
```

ほかのスレッドから、またはロードの開始前にキャンセルするには、リクエストボックスを使います。[1 件のロードをキャンセル（RequestBox）](#1-件のロードをキャンセルrequestbox)を参照してください。

---

### 検出

データ検出は、ペーストボードが何を*含むか*を報告します。`detectPatterns` は、本文を読み取らずに（したがって許可ダイアログを出さずに）これを行います。

```swift
public enum ClipboardDetectionPattern: String, CaseIterable {
    case probableWebURL, probableWebSearch, number, link, emailAddress, phoneNumber
    case postalAddress, calendarEvent, flightNumber, moneyAmount, shipmentTrackingNumber
}
```

サンプルアプリの Detect セクションの先頭には、値を単独でコピーする 2 つのボタン（"Copy Number Fixture (42 only)"、"Copy Search Fixture (phrase only)"）があります。[number と probableWebSearch はクリップボード全体を分類します](#number-と-probablewebsearch-はクリップボード全体を分類します)を参照してください。

#### パターンを検出

要求したパターンのうち、検出されたものを返します。空のパターン集合を渡すと `ClipboardError.emptyDetectionPatterns` を throw します。

```swift
Task {
    let patterns = try await IosClipboardManager.shared.detectPatterns(
        Set(ClipboardDetectionPattern.allCases),
        scope: scope
    )
    print(patterns.map(\.rawValue).sorted())
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_DetectPatterns.png" alt="Example_IosClipboardManager_DetectPatterns" width="400" />
</p>

#### 値を検出

検出された値そのものを返します。この操作は内容を読み取るため、iOS がユーザーにペーストの許可を求めることがあります（[プライバシー: 確認ダイアログと通知](#プライバシー-確認ダイアログと通知)を参照）。メインスレッドは止めません。

```swift
Task {
    let values = try await IosClipboardManager.shared.detectValues(
        Set(ClipboardDetectionPattern.allCases),
        scope: scope
    )
    print(values.detectedPatterns.count)
    // values.links, values.emailAddresses, values.phoneNumbers, values.postalAddresses,
    // values.calendarEvents, values.flightNumbers, values.moneyAmounts,
    // values.shipmentTrackingNumbers, values.number, values.probableWebURL, values.probableWebSearch
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_DetectValues.png" alt="Example_IosClipboardManager_DetectValues" width="400" />
</p>

#### number と probableWebSearch はクリップボード全体を分類します

`number` と `probableWebSearch` は、内容から出現箇所を抽出するのではなく、クリップボード**全体**を分類します。数値に言及しているだけの文章は、数値でも検索語句でもありません。そのため、混在した内容ではこの 2 つのパターンは検出されません。これらを確認する場合は、値だけを単独でコピーしてください。

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText("42"), scope: scope)                 // number
}
// または
Task {
    try await IosClipboardManager.shared.copy(.plainText("swift concurrency"), scope: scope)  // probableWebSearch
}
```

#### 検出にキャンセルトークンはありません

`detectPatterns` / `detectValues` は `UIPasteboard` の `async` 検出 API をラップしていますが、この API はキャンセルに対応していません。Task のキャンセルや内部の 5 秒タイムアウトは直ちに呼び出し元へ制御を返しますが、その裏でシステム呼び出しが動き続ける可能性があります。その結果は破棄されます。

---

### 変更監視

#### 監視を開始

1 つのスコープについて変更の監視を開始します。2 回目の呼び出し（同じスコープでも別のスコープでも）は、まず直前の監視を停止するため、1 つのマネージャーで同時に有効な購読は常に 1 つだけです。新しいスコープを解決できない場合、`startObserving` は `pasteboardUnavailable` を throw します。このとき、直前の監視は既に停止しています。

イベントはメインスレッド上で配信されます。

```swift
do {
    try IosClipboardManager.shared.startObserving(scope: scope) { event in
        switch event.kind {
        case .changed(let typesAdded, let typesRemoved):
            print(typesAdded, typesRemoved)
        case .removed:
            // 名前付きペーストボード自体が削除された
            break
        case .changedDetectedOnForeground:
            // 2.0.0 では配信されません。checkForegroundChange を使用します
            break
        @unknown default:
            break
        }
    }
} catch let error as ClipboardError {
    // pasteboardUnavailable: スコープを解決できず、監視は開始されていません
    print(error.errorCode)
} catch {
    // startObserving は `throws` と宣言されているため、catch を網羅する必要があります。ライブラリが throw するのは ClipboardError だけです
    print(error.localizedDescription)
}
```

`UIPasteboard.changedNotification` は、**このアプリがフォアグラウンドにある間にこのアプリが行った変更**に対してのみ通知されます。他のアプリによる変更や、バックグラウンド中の変更では通知が発生しません。その場合は `checkForegroundChange` を使用してください。

`IosClipboardManager.shared` の監視は、C ABI が開始・停止する監視と同じものです。両方を使うアプリでは、どちらの側から開始しても、もう一方の監視が置き換わります。

#### 監視を停止

監視を停止します。この呼び出しの後は、既にキューに入っているものも含めて、イベントは配信されません。監視していない場合は何もしません。

```swift
IosClipboardManager.shared.stopObserving()
```

サンプルアプリと同じく、監視を行っている画面を破棄するときに呼び出してください。

```swift
.onDisappear {
    IosClipboardManager.shared.stopObserving()
}
```

#### フォアグラウンド復帰時の変更確認

ペーストボードの `changeCount` を、このマネージャーが最後に記録した値と比較し、変化したかどうかを返します。内容は読み取りません。通知が発生しない変更を拾うため、アプリがフォアグラウンドへ復帰したときに呼び出してください。

```swift
let changed = IosClipboardManager.shared.checkForegroundChange(scope: scope)
```

あるスコープに対する最初の呼び出しは基準値を確立するため、必ず `false` を返します。基準値は `startObserving` や変更通知の受信によっても更新されます。戻り値の `Bool` では「解決できて変化がない」と「解決できない」を区別できません。その違いが必要な場合は `snapshot` を使用してください。

---

### ペーストコントロール

`UIPasteControl` はシステムのペーストボタンです。ユーザーのタップ自体が同意にあたるため、iOS 16 以降の許可ダイアログを回避できます。ペーストコントロールに C ABI はありません。

#### ペーストコントロールを作成

`makePasteControl` は、配置するだけで使える 1 つのビュー（`ClipboardPasteControlContainerView`）を返します。内部のレシーバーは自動的にレスポンダチェーンへ加わるため、返されたビューをそのままビュー階層に追加してください。その `control` プロパティが `UIPasteControl` そのものです。

`acceptedTypes` は空にできず（`ClipboardError.invalidRequest`）、各要素は有効な UTI である必要があります（`ClipboardError.invalidTypeIdentifier`）。

```swift
let pasteView = try IosClipboardManager.shared.makePasteControl(
    acceptedTypes: ["public.plain-text", "public.url", "public.image"],
    onPaste: { items in
        print(items.count)
    },
    onPartialFailure: { errors in
        // ペーストされたアイテムの一部をロードできなかった場合
        print(errors.map(\.errorCode))
    },
    onPasteFailure: { error in
        // ペースト自体が失敗した場合
        print(error.errorCode)
    }
)
```

`displayMode` の既定値は `.iconAndLabel` です。ボタンの見た目を変える場合は `.iconOnly` / `.labelOnly` / `.arrowAndLabel` を指定します。ペーストの動作はどのモードでも同じです。

SwiftUI では、サンプルアプリと同じく、独自の `UIViewRepresentable` でラップします。

```swift
struct ClipboardPasteControlView: UIViewRepresentable {
    let acceptedTypes: [String]
    let onPaste: ([ClipboardLoadedItem]) -> Void
    let onPartialFailure: ([ClipboardError]) -> Void
    let onPasteFailure: (ClipboardError) -> Void
    let onCreationFailure: (ClipboardError) -> Void

    func makeUIView(context: Context) -> UIView {
        do {
            let container = try IosClipboardManager.shared.makePasteControl(
                acceptedTypes: acceptedTypes,
                onPaste: onPaste,
                onPartialFailure: onPartialFailure,
                onPasteFailure: onPasteFailure
            )
            return container
        } catch let error as ClipboardError {
            // makeUIView 内で同期的に報告すると "Modifying state during view update" が発生する
            // ため、次のメインアクターのターンへ遅延させます。
            Task { @MainActor in onCreationFailure(error) }
            return UIView()
        } catch {
            Task { @MainActor in onCreationFailure(.unknown(ClipboardFailureDetail(systemError: error))) }
            return UIView()
        }
    }

    func updateUIView(_ uiView: UIView, context: Context) {}
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_PasteControl.png" alt="Example_IosClipboardManager_PasteControl" width="400" />
</p>

ペーストボタンは、他の箇所で使用している `scope` とは無関係に、常にシステムの一般ペーストボードを対象とします。

保留中のペーストがキャンセルされた場合（新しいペーストが発生した場合や、ビューが破棄された場合）、`onPaste` / `onPartialFailure` / `onPasteFailure` は**呼び出されません**。キャンセルは呼び出し元が起点であり、ペースト結果としては通知しません。

ボタンとレシーバーを個別に配置する必要がある高度なケースには `PasteControlFactory.makeComponents` を使用できます。その場合、レシーバーの保持と配置は**呼び出し元の責任**になります。

---

### クリア

スコープからすべてのアイテムを削除します。ペーストボード自体は残ります。

```swift
Task {
    try await IosClipboardManager.shared.clear(scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Clear.png" alt="Example_IosClipboardManager_Clear" width="400" />
</p>

---

### エラー処理

`async throws` 形式は `ClipboardError` を throw します。コールバック形式は同じ失敗を `errorCode` / `errorMessage` で報告し、成功時はいずれも `nil` になります。

`errorMessage` はケースごとに固定の英語文字列で、**入力値を埋め込みません**。そのままログに出力しても安全です。`diagnosticDetail` はドメインと数値のコードを持ち、`ClipboardFailureDetail` を保持するケースでのみ設定されます。

| `errorCode` | ケース | 原因 | エラーメッセージ |
|---|---|---|---|
| `CLIPBOARD_EMPTY_CONTENT` | `emptyContent` | テキストも HTML も含まない内容 | `"Clipboard content is empty. Please provide text or HTML."` |
| `CLIPBOARD_EMPTY_ITEMS` | `emptyItemList` | `.multipleText([])` または `.multiRepresentation([:])` | `"No items provided for clipboard copy."` |
| `CLIPBOARD_EMPTY_PATTERNS` | `emptyDetectionPatterns` | 空のパターン集合で検出を呼び出した | `"No detection patterns were specified."` |
| `CLIPBOARD_INVALID_URL` | `invalidURL` | URL が空、またはスキームが `http` / `https` / `file` 以外 | `"The URL is invalid."` |
| `CLIPBOARD_INVALID_TYPE` | `invalidTypeIdentifier` | UTI の構文が不正 | `"The uniform type identifier is invalid."` |
| `CLIPBOARD_INVALID_NAME` | `invalidPasteboardName` | ペーストボード名が空、または使用できない | `"The pasteboard name is invalid."` |
| `CLIPBOARD_INVALID_COLOR` | `invalidColor` | RGBA の成分が有限値でない、または `0.0...1.0` の範囲外 | `"Color components must be finite and within 0.0...1.0."` |
| `CLIPBOARD_INVALID_IMAGE_DATA` | `invalidImageData` | 渡されたバイト列を画像としてデコードできない | `"The provided image data could not be decoded."` |
| `CLIPBOARD_INVALID_EXPIRATION` | `invalidExpirationDate` | `expirationDate` が未来ではない | `"expirationDate must be in the future."` |
| `CLIPBOARD_INVALID_REQUEST` | `invalidRequest` | リクエストが不正（`acceptedTypes` が空、またはほかのリクエストが既に使っている `RequestBox`） | `"The request is invalid."` |
| `CLIPBOARD_CONTENT_TOO_LARGE` | `contentTooLarge` | ペイロードが上限（既定 64 MiB）を超えた | `"The clipboard content exceeds the configured size limit."` |
| `CLIPBOARD_FILE_NOT_FOUND` | `fileNotFound` | `.imageFile(path:)` のパスが存在しない | `"The requested file was not found."` |
| `CLIPBOARD_IMAGE_LOAD_FAILED` | `imageLoadFailed` | ファイルは存在するが画像としてデコードできない | `"Failed to load the image."` |
| `CLIPBOARD_IMAGE_ENCODE_FAILED` | `imageEncodingFailed` | ペーストされた画像を PNG に再エンコードできない | `"Failed to encode the pasted image."` |
| `CLIPBOARD_UNAVAILABLE` | `pasteboardUnavailable` | 名前付き / ユニークペーストボードを解決できない | `"The requested pasteboard is unavailable."` |
| `CLIPBOARD_CANNOT_REMOVE_GENERAL` | `cannotRemoveGeneralPasteboard` | `removePasteboard(.general)` を呼び出した | `"The general pasteboard cannot be removed."` |
| `CLIPBOARD_NO_MATCHING_ITEM` | `noMatchingItem` | 要求した型を持つアイテムがない | `"No clipboard item matches the requested type."` |
| `CLIPBOARD_LOAD_FAILED` | `providerLoadFailed` | `NSItemProvider` がアイテムのロードに失敗した、またはユーザーがペーストを拒否した | `"Failed to load the clipboard item."` |
| `CLIPBOARD_UNEXPECTED_TYPE` | `unexpectedType` | アイテムを要求した型へ変換できない | `"The clipboard item could not be converted to the requested type."` |
| `CLIPBOARD_FILE_COPY_FAILED` | `fileCopyFailed` | ペーストされたファイルの一時領域へのコピーに失敗した | `"Failed to copy the pasted file."` |
| `CLIPBOARD_CANCELLED` | `cancelled` | 呼び出し元がロードをキャンセルした | `"The clipboard load was cancelled."` |
| `CLIPBOARD_TIMED_OUT` | `timedOut` | 操作がタイムアウトした（ユーザーがペーストの確認ダイアログに答えるまでの時間も含みます） | `"The clipboard operation timed out."` |
| `CLIPBOARD_DETECTION_FAILED` | `detectionFailed` | データ検出システムが失敗を報告した、または `detectValues` でユーザーがペーストを拒否した | `"Pattern detection failed."` |
| `CLIPBOARD_UNKNOWN` | `unknown` | 分類できないシステムエラー | `"An unknown error occurred."` |

空のクリップボードは、これらのエラーには**該当しません**。`read` は `numberOfItems == 0` を返し、`readData` は `nil` を返します。いずれも正常な状態です。

```swift
Task {
    do {
        try await IosClipboardManager.shared.copy(.url("example.com"), scope: scope)
    } catch ClipboardError.invalidURL {
        // スキームがない
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}
```

サンプルアプリの Error Cases セクションは、`CLIPBOARD_EMPTY_ITEMS`、`CLIPBOARD_FILE_NOT_FOUND`、`CLIPBOARD_INVALID_TYPE`、`CLIPBOARD_INVALID_URL`、`CLIPBOARD_INVALID_COLOR`、`CLIPBOARD_CANNOT_REMOVE_GENERAL`、`CLIPBOARD_UNAVAILABLE`（存在しない名前付きペーストボードの監視）、`CLIPBOARD_EMPTY_PATTERNS`、`CLIPBOARD_INVALID_REQUEST`（受け付ける型のないペーストコントロール）を発生させます。

---

### 1 件のロードをキャンセル（RequestBox）

`loadItem(_:scope:requestBox:completion:)` は、コールバック形式と同じロードを、呼び出しの前に作成した `RequestBox` のリクエストとして行います。`cancelLoad(_:)` は、そのリクエストを任意のスレッドからキャンセルします。ロードの開始前でもキャンセルでき、メインスレッドを待つことはありません。完了ハンドラーはメインスレッドで必ず 1 回だけ呼ばれ、呼び出しの中で呼ばれることはありません。

| 完了ハンドラー | 条件 |
|---|---|
| `(true, item, nil, nil)` | アイテムをロードできた |
| `(false, nil, "CLIPBOARD_CANCELLED", <固定の文字列>)` | 結果より先に `cancelLoad(_:)` がボックスを閉じた。ロード中の場合と、呼び出しの前の場合（このときは何も読み取りません）があります。`cancelAllLoads()` でも同じです |
| `(false, nil, "CLIPBOARD_INVALID_REQUEST", <固定の文字列>)` | ほかのリクエストが既にそのボックスを使っている（ボックスは 1 回だけ使えます）。そのリクエストには影響せず、何も読み取りません |
| `(false, nil, <errorCode>, <固定の文字列>)` | ほかの形式と同じく、ロードが失敗した |

結果とキャンセルのうち先に来たほうがボックスを閉じ、そちらだけが報告されます。キャンセルの後に届いた結果は破棄され、そうして破棄された `.file` のアイテムは削除されます。結果の後のキャンセルは何も変えません。`box.isClosed` はリクエストが終わったかどうかを示します。これが `true` になった時点で、完了ハンドラーがまだメインスレッドへ向かっている途中のことがあります。

`cancelLoad(_:)` は、渡されたボックスを何であれ閉じます。渡すのは Clipboard のロードのボックスだけにしてください（Dialog のリクエストが使っているボックスを渡すと、そのリクエストが終了します）。

#### テキストをロードしてすぐにキャンセル

```swift
let manager = IosClipboardManager.shared
let box = RequestBox()
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    if isSuccess, case .text(let value)? = item {
        print(value.count)
    } else if errorCode == "CLIPBOARD_CANCELLED" {
        // キャンセル: 正常な結果です
    } else {
        print(errorCode ?? "nil", errorMessage ?? "nil")
    }
}
manager.cancelLoad(box)
// ここで box.isClosed は true です。完了ハンドラーは後でメインスレッドで 1 回だけ CLIPBOARD_CANCELLED を報告します。
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadTextThenCancel.png" alt="Example_IosClipboardManager_LoadTextThenCancel" width="400" />
</p>

`shared` を読めないスレッドからは、ボックスを保持しておき、静的な形式を呼びます。

```swift
IosClipboardManager.cancelLoad(box)
```

#### キャンセル済みのボックスでテキストをロード

呼び出しの前にキャンセルしたボックスは閉じたままです。ロードは何も読み取らず、`CLIPBOARD_CANCELLED` を報告します。

```swift
let box = RequestBox()
manager.cancelLoad(box)
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    // isSuccess == false、errorCode == "CLIPBOARD_CANCELLED"
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadTextWithCancelledBox.png" alt="Example_IosClipboardManager_LoadTextWithCancelledBox" width="400" />
</p>

---

### C ABI

- C から、そして C の関数を呼べる言語（C#、Dart、Rust など）から同じクリップボードを使うための API です。Swift のアプリは、代わりに `IosClipboardManager` を直接呼びます。C ABI は、既定のタイムアウトと上限を持つ `IosClipboardManager.shared` を呼び出します。
- どの関数も任意のスレッドから呼べ、メインスレッドを**待ちません**。ペーストボードはメインスレッドで使われるため、操作はすべて非同期（`_async`）です。関数は引数を確認し、リクエストをメインキューに入れて戻ります。`NTK_CLIPBOARD_ERROR_NONE` は受け付けたという意味で、その後コールバックが**メインスレッドで必ず 1 回だけ**呼ばれます。`ntk_clipboard_cancel_load`、`ntk_clipboard_add_change_listener`、`ntk_clipboard_listener_remove`、読み取り用の関数、`_free` の関数は、呼び出したスレッドで実行します。
- メインスレッドで呼んだ場合、コールバックは関数が戻った後に呼ばれます。ほかのスレッドで呼んだ場合は、関数が戻る前、つまりリクエスト ID などの出力が見える前に呼ばれることがあります。結果の対応付けには `user_data` を使ってください。
- それ以外の戻り値は拒否されたという意味です。コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出したスレッドで既に呼ばれています。`NULL` のコールバックは拒否されます。受け付けられた呼び出しでは、`release` はコールバックの後にメインスレッドで 1 回呼ばれます。`user_data` はそこで解放します。変更リスナーには 1 回きりのコールバックがありません。その `release` は `ntk_clipboard_listener_remove` の後にメインスレッドで 1 回呼ばれ、リスナーの登録中に呼ばれることはありません。そのため、`user_data` は remove が戻ったときではなく、そこで解放します。
- 入力（文字列、配列、構造体と、その中のポインター）は、呼び出しの間だけ有効であれば十分です。ライブラリは、必要なものを関数が戻る前にコピーします。
- コールバックが受け取るハンドル（`ntk_clipboard_read_result`、`ntk_clipboard_snapshot`、`ntk_clipboard_loaded_item`、`ntk_clipboard_change`、`ntk_string`、`ntk_bytes`）は受け取った側のもので、それぞれ対応する `_free` で解放します。エラーが `NTK_CLIPBOARD_ERROR_NONE` でない限り `NULL` です。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。`_free(NULL)` は何もしません。
- 文字列は NUL 終端の UTF-8 です。引数の不正な UTF-8 は `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。返ってくるテキストでは、不正なサロゲートと U+0000 は U+FFFD になります。真偽値は `int32_t` です。構造体は 0 で埋め、`struct_size` を設定してから、必要なフィールドを設定します。どのフィールドも 0 が既定値で、予約フィールドは 0 のままにしておく必要があります。
- すべてのコールバックの `system_code` と `ntk_last_system_code()` は、iOS では常に 0 です。
- コールバックはメインスレッドで実行されます。メインスレッドを長くブロックしないでください。また、コールバックから例外（C++、Objective-C、C#）を外に出さないでください。
- クリップボードはフォアグラウンドのシーンを必要とせず、関数もそれを確認しません。ほかのアプリが書き込んだ内容を読み取ると、Swift API と同じくペーストの確認ダイアログが表示されることがあります（[プライバシー: 確認ダイアログと通知](#プライバシー-確認ダイアログと通知)を参照）。
- C ABI にないもの: ペーストコントロール、`cancelAllLoads`（リクエストごとに ID でキャンセルします）、独自のタイムアウトと上限です。`.changedDetectedOnForeground` のイベントにも対応する C の値はありませんが、失うものはありません。2.0.0 の Swift API はこれを配信しないためです（Swift のコードが `checkForegroundChange` を使うのと同じく、`ntk_clipboard_check_foreground_change_async` を使います）。

#### ビルド

両方の xcframework をアプリのターゲットに追加し、両方を "Embed & Sign" に設定します。`IosLibraryCApi.framework` は `IosLibrary.framework` に依存しており、この 2 つは同じバージョンの 1 組です。アプリ自身に Swift のコードは必要ありません。C だけのアプリは Xcode 26 のどのバージョンでもビルドできます。最小デプロイメントターゲットは iOS 18.0 です。関数は、App Extension からではなく、アプリのプロセス（UIKit アプリ）から呼びます。

`<IosLibraryCApi/NativeToolkitC/Clipboard.h>` をインクルードします。このヘッダーが `Common.h` をインクルードします。ヘッダーは C99 で ASCII だけで書かれており、インクルードするのは `<stddef.h>` と `<stdint.h>` だけです。バインディング生成ツール（ClangSharp、bindgen、ffigen）向けに、同じヘッダーが `dist/1.15.0/ios/include/NativeToolkitC/` にもあります。クリップボードに初期化の関数はありません。以降の例では `#include` の行を省略しています。

```c
/* ライブラリとヘッダーは同じバージョンである必要があります。 */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0 なら 0x020000 */
if (version != NTK_VERSION) {
    /* 埋め込んだフレームワークが、このヘッダーの記述するものではありません。 */
}

/* すべてのコールバックの system_code と同じく、iOS では常に 0 です。 */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h` は、Windows の C ABI が返すリストのハンドル `ntk_string_list` も宣言しています（`Common.h` はどの OS でも同じです）。2.0.0 の iOS にこれを返す関数はありません。OS 間で共有するコードは、同じ方法でこれを読み取ります。

```c
/* 文字列のリストを読み取って解放します（2.0.0 の iOS の関数はこれを返しません）。 */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* NULL なら 0 */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* NULL に対しては何もしません */
}
```

#### ペーストボード

スコープの `NULL` は一般ペーストボードです。名前付きペーストボードとユニークペーストボードは `ntk_clipboard_scope` で指定し、その `name` は必須です。

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_string* name)
{
    /* メインスレッドで呼ばれます。error が NONE でない限り name は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope に設定する名前 */
        size_t length = ntk_string_size(name);      /* 終端文字を除いたバイト数 */
        /* 後で必要ならコピーしてください。ntk_string_free まで有効です。 */
        (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL に対しては何もしません */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 一般ペーストボードなら CANNOT_REMOVE_GENERAL です。存在しない名前はエラーなしで削除されます。 */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 1 回だけ呼ばれます。コールバックの後にメインスレッドで、または拒否された呼び出しが戻る前に
       呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

/* 名前付きペーストボードです。作成するか、存在すれば開きます。NULL や空の名前は INVALID_PARAMETER です。 */
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(
    NTK_CLIPBOARD_SCOPE_NAMED, "com.jonghyunkim.nativetoolkit.example.sample",
    &on_pasteboard_created, NULL, &release_request);

/* ユニークペーストボードです。名前はシステムが作り、コールバックが受け取ります。name は読み取りません。 */
error = ntk_clipboard_create_pasteboard_async(NTK_CLIPBOARD_SCOPE_UNIQUE, NULL,
                                              &on_pasteboard_created, NULL, &release_request);

/* 以降の呼び出しでは、スコープでペーストボードを指定します。 */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* または UNIQUE。名前はコールバックが渡したもの */
scope.name = "com.jonghyunkim.nativetoolkit.example.sample";

/* 削除にはスコープを渡します。NULL は渡せません。 */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);
```

#### コピーする

`ntk_clipboard_write_content` は 1 つの内容を保持します。`kind` によって読み取るフィールドが決まり、それ以外のフィールドは読み取りません。内容そのものの確認（URL のスキーム、色の範囲、ファイル、型識別子）はライブラリが行い、結果はコールバックで届きます。

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* メインスレッドで呼ばれます。INVALID_URI、INVALID_COLOR、FILE_NOT_FOUND、IMAGE_LOAD_FAILED、
       INVALID_IMAGE_DATA、INVALID_TYPE、EMPTY_CONTENT、CONTENT_TOO_LARGE、UNAVAILABLE はここに届きます。 */
}

static void reset_content(ntk_clipboard_write_content* content, ntk_clipboard_content_kind kind)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->kind = kind;
}

/* path: アプリのバンドルまたはコンテナ内のファイル。NULL や "" は INVALID_PARAMETER です。 */
static void copy_image_file(const char* path)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_FILE);
    content.path = path;
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* png, png_size: PNG 画像のバイト列。 */
static void copy_image_data(const uint8_t* png, size_t png_size)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_DATA);
    content.data = png;
    content.data_size = png_size;      /* 0 は EMPTY_CONTENT */
    content.ut_type = "public.png";
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* 一般ペーストボード（スコープは NULL）へのプレーンテキストです。空文字列も有効です。
   NULL のオプションは、このデバイスのみ・有効期限なし、です。release は NULL でも構いません。 */
ntk_clipboard_write_content content;
reset_content(&content, NTK_CLIPBOARD_CONTENT_PLAIN_TEXT);
content.text = "Hello from IosLibraryExample";
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* HTML とそのプレーンテキストを 1 つのアイテムにします。空の html は EMPTY_CONTENT、NULL の text は "" です。 */
reset_content(&content, NTK_CLIPBOARD_CONTENT_HTML);
content.text = "plain body";
content.html = "<b>html body</b>";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* URL です。http、https、file のいずれかで、それ以外は INVALID_URI です。 */
reset_content(&content, NTK_CLIPBOARD_CONTENT_URL);
content.url = "https://www.apple.com";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 色です。各成分は 0.0 から 1.0 です。alpha は必須で、0 で埋めた構造体は透明になります。 */
reset_content(&content, NTK_CLIPBOARD_CONTENT_COLOR);
content.red = 0.2;
content.green = 0.4;
content.blue = 0.8;
content.alpha = 1.0;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 独自の型のバイト列です。 */
const uint8_t custom[2] = {0xCA, 0xFE};
reset_content(&content, NTK_CLIPBOARD_CONTENT_CUSTOM_DATA);
content.data = custom;
content.data_size = sizeof(custom);
content.ut_type = "com.jonghyunkim.nativetoolkit.example.custom";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 複数のプレーンテキストのアイテムです。count が 0 なら EMPTY_ITEMS で、すぐに返ります。 */
const char* const texts[3] = {"first", "second", "third"};
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTIPLE_TEXT);
content.texts = texts;
content.text_count = 3;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 複数の表現を持つ 1 つのアイテムです。どの要素も struct_size は同じです。同じ ut_type が 2 回あると
   INVALID_PARAMETER です。 */
const char* body = "multi representation";
ntk_clipboard_representation representations[2];
memset(representations, 0, sizeof(representations));
representations[0].struct_size = (uint32_t)sizeof(representations[0]);
representations[0].ut_type = "public.plain-text";
representations[0].data = (const uint8_t*)body;
representations[0].data_size = strlen(body);
representations[1] = representations[0];
representations[1].ut_type = "public.utf8-plain-text";
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTI_REPRESENTATION);
content.representations = representations;
content.representation_count = 2;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
```

#### コピーオプション、追記、クリア

`ntk_clipboard_copy_options` は `ClipboardCopyOptions` の C 版です。`NULL` または 0 で埋めた構造体が既定値で、このデバイスのみ・有効期限なし、です。フィールドは `not_local_only` なので、0 のままなら既定値が保たれます。

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* INVALID_EXPIRATION: 有効期限が未来ではありません。 */
}

/* now_unix_seconds: 現在時刻。たとえば time(NULL) から取得します。 */
static void copy_expiring(const ntk_clipboard_scope* scope, double now_unix_seconds)
{
    ntk_clipboard_write_content content;
    memset(&content, 0, sizeof(content));
    content.struct_size = (uint32_t)sizeof(content);
    content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
    content.text = "expiring body";

    ntk_clipboard_copy_options options;
    memset(&options, 0, sizeof(options));
    options.struct_size = (uint32_t)sizeof(options);
    options.has_expiration = 1;                                 /* expiration_unix_seconds を読み取ります */
    options.expiration_unix_seconds = now_unix_seconds + 30.0;  /* 有限でなければ INVALID_PARAMETER */
    (void)ntk_clipboard_copy_async(&content, &options, scope, &on_written, NULL, NULL);
}

ntk_clipboard_write_content content;
memset(&content, 0, sizeof(content));
content.struct_size = (uint32_t)sizeof(content);
content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
content.text = "LOCALONLY-BODY";

/* Handoff がアイテムをユーザーのほかのデバイスに運ぶことを許可します。 */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* 追記: 既存のアイテムの後ろに新しいアイテムを加えます。オプションは受け取らないため、機微データには copy を使います。 */
content.text = "appended item";
error = ntk_clipboard_append_async(&content, NULL, &on_written, NULL, NULL);

/* すべてのアイテムを削除します。ペーストボード自体は残ります。 */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

#### 読み取る

**`ntk_clipboard_read_async` と `ntk_clipboard_read_data_async` は、どのスレッドから呼んでも、ほかのアプリが書き込んだ内容のペーストの許可を iOS がユーザーに求めている間、メインスレッドを止めます**（[読み取り](#読み取り)を参照）。拒否されたペーストは失敗ではありません。読み取りは型もテキストも持たない 1 つのアイテムを返し、データの読み取りは `NULL` を返します。この待ちを避けるには [`ntk_clipboard_load_item_async`](#ロードとキャンセル) を使います。`ntk_clipboard_get_snapshot_async` はメタデータだけを読み取ります。

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result は NULL です */
    }
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 空。エラーではありません */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            (void)type;
        }
        size_t text_size = 0;
        /* アイテムがそれを持たない場合は、それぞれ NULL です。画像のバイト列は読み取らず、型だけを返します。 */
        const char* text = ntk_clipboard_read_result_item_text_at(result, item, &text_size);
        const char* url = ntk_clipboard_read_result_item_url_at(result, item, NULL);
        const char* image_type = ntk_clipboard_read_result_item_image_type_at(result, item, NULL);
        (void)text; (void)url; (void)image_type;
    }
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* その型を持つアイテムがない場合と、ユーザーがペーストを拒否した場合、data は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* ハンドルなら NULL にはなりません。0 バイトでも同じです */
        size_t size = ntk_bytes_size(data);
        (void)bytes; (void)size;
    }
    ntk_bytes_free(data);
}

static void NTK_CALL on_snapshot(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_snapshot* snapshot)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;
    }
    int32_t has_strings = ntk_clipboard_snapshot_has_strings(snapshot);
    int32_t has_urls = ntk_clipboard_snapshot_has_urls(snapshot);
    int32_t has_images = ntk_clipboard_snapshot_has_images(snapshot);
    int32_t has_colors = ntk_clipboard_snapshot_has_colors(snapshot);
    size_t number_of_items = ntk_clipboard_snapshot_number_of_items(snapshot);
    /* 最初のアイテムの型です。 */
    size_t type_count = ntk_clipboard_snapshot_type_count(snapshot);
    const char* first_type = ntk_clipboard_snapshot_type_at(snapshot, 0, NULL);   /* 範囲外なら NULL */
    /* 各アイテムの型です。 */
    size_t item_type_count = ntk_clipboard_snapshot_item_type_count(snapshot, 0);
    const char* item_type = ntk_clipboard_snapshot_item_type_at(snapshot, 0, 0, NULL);
    if (ntk_clipboard_snapshot_has_matching(snapshot)) {
        size_t count = ntk_clipboard_snapshot_matching_count(snapshot);
        size_t i;
        for (i = 0; i < count; ++i) {
            int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 範囲外なら -1 */
            (void)matching_item;
        }
    }
    (void)has_strings; (void)has_urls; (void)has_images; (void)has_colors; (void)number_of_items;
    (void)type_count; (void)first_type; (void)item_type_count; (void)item_type;
    ntk_clipboard_snapshot_free(snapshot);
}

/* メインスレッドが待ってもよい場所で呼びます。たとえば、ユーザーがペーストを求めた後です。 */
ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.png", NULL, &on_read_data, NULL, NULL);

/* メタデータだけです。型を指定しない場合、matching_types は NULL でもよく、has_matching は 0 です。 */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);
```

#### ロードとキャンセル

`ntk_clipboard_load_item_async` はメインスレッドを止めません。15 秒のタイムアウトには、ユーザーがペーストの確認ダイアログに答えるまでの時間も含まれます（`NTK_CLIPBOARD_ERROR_TIMED_OUT`。その後の回答では何も届きません）。拒否されたペーストは `NTK_CLIPBOARD_ERROR_LOAD_FAILED` です。この関数が書き込むリクエスト ID を `ntk_clipboard_cancel_load` に渡すと、任意のスレッドからロードをキャンセルできます。ロードは `NTK_CLIPBOARD_ERROR_CANCELED` で終わります。ロードの開始前にキャンセルした場合は何も読み取りません。開始と同時にキャンセルした場合は、ペーストの確認ダイアログが表示されることがあります。

```c
static void NTK_CALL on_loaded(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_clipboard_loaded_item* item)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* キャンセル: 正常な結果です */
    }
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                     /* TIMED_OUT、LOAD_FAILED、NO_MATCHING_ITEM など。item は NULL です */
    }
    size_t size = 0;
    switch (ntk_clipboard_loaded_item_kind(item)) {
    case NTK_CLIPBOARD_ITEM_TEXT: {
        const char* text = ntk_clipboard_loaded_item_text(item, &size);
        (void)text;
        break;
    }
    case NTK_CLIPBOARD_ITEM_URL: {
        const char* url = ntk_clipboard_loaded_item_url(item, &size);
        (void)url;
        break;
    }
    case NTK_CLIPBOARD_ITEM_IMAGE: {
        const uint8_t* png = ntk_clipboard_loaded_item_image_data(item, &size);
        const char* type = ntk_clipboard_loaded_item_image_type(item, NULL);   /* 常に "public.png" */
        (void)png; (void)type;
        break;
    }
    case NTK_CLIPBOARD_ITEM_FILE: {
        /* ファイルとその親ディレクトリは呼び出し側のものです。使い終わったら両方を削除します。_free は削除しません。 */
        const char* path = ntk_clipboard_loaded_item_file_path(item, NULL);
        (void)path;
        break;
    }
    default:
        break;                      /* 後のバージョンの種類 */
    }
    ntk_clipboard_loaded_item_free(item);
}

uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_TEXT, NULL, NULL,
                                                          &on_loaded, NULL, NULL, &request_id);
/* どのスレッドからでも、いつでも呼べます。不明な request_id や終了した request_id には何もせず、NONE を返します。 */
error = ntk_clipboard_cancel_load(request_id);

/* 1 つの型のファイルです。ut_type は FILE では必須で、ほかの種類では読み取りません。
   out_request_id は NULL でも構いません。その場合、ロードはキャンセルできません。 */
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_FILE, "public.data", NULL,
                                      &on_loaded, NULL, NULL, NULL);
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_IMAGE, NULL, NULL, &on_loaded, NULL, NULL, NULL);
```

#### 検出する

パターンは `NTK_CLIPBOARD_PATTERN_*` のビットの集合です。0 は `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`、不明なビットは `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、どちらもすぐに返ります。`ntk_clipboard_detect_values_async` は内容を読み取ります。5 秒のタイムアウトにはペーストの確認ダイアログに答えるまでの時間も含まれ、拒否されたペーストは `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` です。値は UTF-8 の JSON オブジェクトで届きます。この形式は ABI の一部です。要求したパターンや見つかったパターンにかかわらず、以下のキーは常にすべて存在します。後のバージョンでキーが増えることはあっても、これらが変わることはありません。見つからなかった値は、最後の列のとおり `null` または `[]` です。

| キー | 型 | 見つからない場合 |
|---|---|---|
| `detectedPatterns` | 文字列の配列。`ClipboardDetectionPattern` の `rawValue`（`"probableWebURL"`、`"emailAddress"` など）で、順序は保証されません | `[]` |
| `probableWebURL`、`probableWebSearch` | 文字列 | `null` |
| `number` | 数値。有限でない値は `null` | `null` |
| `links` | 文字列の配列 | `[]` |
| `emailAddresses`、`phoneNumbers` | オブジェクト `{"value": string, "label": string or null}` の配列 | `[]` |
| `postalAddresses` | オブジェクト `{"street", "city", "state", "postalCode", "country"}` の配列。それぞれ文字列または `null` | `[]` |
| `calendarEvents` | オブジェクトの配列。`"startDate"` と `"endDate"`（小数秒付き UTC の ISO 8601、たとえば `"2027-03-03T10:00:00.000Z"`、または `null`）、`"startTimeZone"` と `"endTimeZone"`（タイムゾーンの識別子または `null`）、`"isAllDay"`（`true` または `false`） | `[]` |
| `flightNumbers` | オブジェクト `{"airline": string, "flightNumber": string}` の配列 | `[]` |
| `moneyAmounts` | オブジェクト `{"amount": number, "currency": string}` の配列。`amount` は有限でない場合 `null` | `[]` |
| `shipmentTrackingNumbers` | オブジェクト `{"carrier": string, "trackingNumber": string}` の配列 | `[]` |

ほかの返されるテキストと同じく、文字列中の U+0000 は U+FFFD になります。

```c
static void NTK_CALL on_patterns(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL) != 0) {
        /* ペーストボードは Web の URL を持っている可能性が高いです。 */
    }
}

static void NTK_CALL on_values(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                               ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON ライブラリで解析します */
        (void)json;
    }
    ntk_string_free(values_json);
}

ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;
/* 内容を読み取りません。ペーストの確認ダイアログは表示されません。 */
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(all, NULL, &on_patterns, NULL, NULL);
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL);
```

#### 変更イベント

リスナーの登録と監視は別のものです。リスナーを追加しただけでは監視は始まらず、削除しても監視は止まりません。監視はそれぞれ専用の関数で開始・停止します。一度に監視するペーストボードは 1 つだけで、開始すると直前の監視が置き換わります。`NTK_CLIPBOARD_ERROR_UNAVAILABLE` で失敗した場合も、直前の監視は既に停止しています。`ntk_clipboard_stop_observing_async` は、ほかのコンポーネント（または `IosClipboardManager.shared` を使う Swift のコード）が開始した監視であっても、プロセス内のすべての利用者に対して監視を止めます。後から登録したリスナーのために、イベントが保持されることはありません。

Swift API と同じく、iOS が通知するのは、このアプリがフォアグラウンドにある間に行った変更だけです。`ntk_clipboard_check_foreground_change_async` は、変更回数を前回の確認と比較します（フォアグラウンドかどうかは自身では確認しません）。ペーストボードに対する最初の確認は 0 を返し、解決できないペーストボードも 0 を返します。

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* メインスレッドで呼ばれます。change は受け取った側のものです。 */
    if (ntk_clipboard_change_kind(change) == NTK_CLIPBOARD_CHANGE_CHANGED) {
        size_t added = ntk_clipboard_change_types_added_count(change);
        size_t removed = ntk_clipboard_change_types_removed_count(change);
        size_t i;
        for (i = 0; i < added; ++i) {
            const char* type = ntk_clipboard_change_types_added_at(change, i, NULL);
            (void)type;
        }
        for (i = 0; i < removed; ++i) {
            const char* type = ntk_clipboard_change_types_removed_at(change, i, NULL);
            (void)type;
        }
    } else if (ntk_clipboard_change_kind(change) == NTK_CLIPBOARD_CHANGE_REMOVED) {
        /* 監視していた名前付きペーストボードが削除されました。 */
    }
    ntk_clipboard_scope_kind scope_kind = ntk_clipboard_change_scope_kind(change);
    const char* scope_name = ntk_clipboard_change_scope_name(change, NULL);   /* 一般ペーストボードなら NULL */
    (void)scope_kind; (void)scope_name;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 1 回だけ呼ばれます。リスナーを削除した後にメインスレッドで、または追加に失敗したときに
       呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

static void NTK_CALL on_observing(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 開始: スコープを解決できない場合は UNAVAILABLE です。停止: 常に NONE です。 */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 前回の確認以降にペーストボードが変わった場合、changed は 0 以外です。 */
}

void* state = NULL;   /* 独自の状態です。user_data として渡し返されます */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(&on_clipboard_changed, state,
                                                              &release_listener_state, &listener);
error = ntk_clipboard_start_observing_async(NULL, &on_observing, NULL, NULL);

/* アプリがフォアグラウンドに戻ったときに呼びます。 */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);

/* 後で。remove の後はハンドルが無効になります。NULL には何もしません。メインスレッドで削除した場合、
   リスナーにそれ以降のイベントは届きません。別のスレッドから削除した場合は、release が実行されるまでイベントが届くことがあります。 */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing_async(&on_observing, NULL, NULL);
```

#### エラー値

`ntk_clipboard_error` は、上の関数のうち、読み取り用の関数、`_free` の関数、`ntk_clipboard_listener_remove` を除くすべての戻り値であり、すべてのコールバックの `error` です。値はどちらからも来ることがあります。戻り値は呼び出しが受け付けられたかどうかを示し、コールバックは受け付けられた操作がどう終わったかを示します。値は増えることがあるため、`default` の分岐を書いてください。

| 値 | 名前 | 返る場所 | 条件 | Swift の `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 両方 | 受け付けた / 成功した | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 戻り値 | `NULL` のコールバックや必須の引数、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 以外の予約フィールド、範囲外の種類やパターンのビット、`NULL` または空のペーストボード名や画像のパス、表現の中で 2 回現れる同じ `ut_type`、有限でない有効期限、作成に渡した `GENERAL`、削除に渡した `NULL` のスコープ、`NULL` の `out_listener` | `CLIPBOARD_INVALID_REQUEST` は C からは発生しません |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | - | iOS では返りません | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 戻り値 | このバージョンが知らない構造体の部分に 0 以外の値がある | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | コールバック | 分類できない失敗 | `CLIPBOARD_UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | - | iOS では返りません | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | コールバック | 空の `html`、または 0 バイトの画像データ、カスタムデータ、表現 | `CLIPBOARD_EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 戻り値 | `text_count` または `representation_count` が 0 | `CLIPBOARD_EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | コールバック | 空の URL、または `http`、`https`、`file` 以外のスキーム | `CLIPBOARD_INVALID_URL` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | コールバック | 名前付き / ユニークペーストボードを解決できない | `CLIPBOARD_UNAVAILABLE` |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 戻り値 | `patterns` が 0 | `CLIPBOARD_EMPTY_PATTERNS` |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | コールバック | 有効でない UTI | `CLIPBOARD_INVALID_TYPE` |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | コールバック | ペーストボード名が空、またはそのほかの理由で使用できない | `CLIPBOARD_INVALID_NAME` |
| 15 | `NTK_CLIPBOARD_ERROR_INVALID_COLOR` | コールバック | 色の成分が 0.0 から 1.0 の範囲外、または有限でない | `CLIPBOARD_INVALID_COLOR` |
| 16 | `NTK_CLIPBOARD_ERROR_INVALID_IMAGE_DATA` | コールバック | デコードできない画像データ | `CLIPBOARD_INVALID_IMAGE_DATA` |
| 17 | `NTK_CLIPBOARD_ERROR_INVALID_EXPIRATION` | コールバック | 未来ではない有効期限 | `CLIPBOARD_INVALID_EXPIRATION` |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | コールバック | 64 MiB を超えた | `CLIPBOARD_CONTENT_TOO_LARGE` |
| 19 | `NTK_CLIPBOARD_ERROR_FILE_NOT_FOUND` | コールバック | 画像ファイルが存在しない | `CLIPBOARD_FILE_NOT_FOUND` |
| 20 | `NTK_CLIPBOARD_ERROR_IMAGE_LOAD_FAILED` | コールバック | 画像ファイルを画像として読み取れない | `CLIPBOARD_IMAGE_LOAD_FAILED` |
| 21 | `NTK_CLIPBOARD_ERROR_IMAGE_ENCODE_FAILED` | コールバック | ロードした画像を PNG に再エンコードできなかった | `CLIPBOARD_IMAGE_ENCODE_FAILED` |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | コールバック | 一般ペーストボードの削除を指定した | `CLIPBOARD_CANNOT_REMOVE_GENERAL` |
| 23 | `NTK_CLIPBOARD_ERROR_NO_MATCHING_ITEM` | コールバック | 要求した種類や型を持つアイテムがない（`FILE` で `ut_type` が空の場合も含みます） | `CLIPBOARD_NO_MATCHING_ITEM` |
| 24 | `NTK_CLIPBOARD_ERROR_LOAD_FAILED` | コールバック | ロードが失敗した。ユーザーがペーストを拒否した場合も含みます | `CLIPBOARD_LOAD_FAILED` |
| 25 | `NTK_CLIPBOARD_ERROR_UNEXPECTED_TYPE` | コールバック | アイテムを要求した種類へ変換できなかった | `CLIPBOARD_UNEXPECTED_TYPE` |
| 26 | `NTK_CLIPBOARD_ERROR_FILE_COPY_FAILED` | コールバック | ロードしたファイルを一時領域にコピーできなかった | `CLIPBOARD_FILE_COPY_FAILED` |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | コールバック | `ntk_clipboard_cancel_load` | `CLIPBOARD_CANCELLED`（C の名前は L が 1 つです） |
| 28 | `NTK_CLIPBOARD_ERROR_TIMED_OUT` | コールバック | 検出（5 秒）またはロード（15 秒）に時間がかかりすぎた。ペーストの確認ダイアログに答えるまでの時間も含みます | `CLIPBOARD_TIMED_OUT` |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | コールバック | 検出が失敗した。`ntk_clipboard_detect_values_async` でユーザーがペーストを拒否した場合も含みます | `CLIPBOARD_DETECTION_FAILED` |

10 と 11 は iOS では使われません（Android の `READ_NOT_ALLOWED` と `SECURITY` です）。同じ名前の値は、Android でも同じ番号です。

| Swift API | C ABI |
|---|---|
| `IosClipboardManager.shared` | なし（関数はグローバルで、`shared` を使います） |
| `PasteboardScope` | `ntk_clipboard_scope`（`NULL` は `.general`） |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async`（名前は `ntk_string` で届きます） / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async` |
| `ClipboardContent` | `ntk_clipboard_write_content`（`kind` とそのフィールド）と `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_copy_options`（`not_local_only`、`has_expiration`、`expiration_unix_seconds`） |
| `read` と `ClipboardReadResult` | `ntk_clipboard_read_async` と `ntk_clipboard_read_result_item_count` / `_item_type_count` / `_item_type_at` / `_item_text_at` / `_item_url_at` / `_item_image_type_at` / `_free` |
| `readData` | `ntk_clipboard_read_data_async` と `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot` と `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async` と `ntk_clipboard_snapshot_*`（`typeIdentifiers`: `_type_count` / `_type_at`、`allTypeIdentifiers`: `_item_type_count` / `_item_type_at`、`matchingItemIndexes`: `_has_matching` / `_matching_count` / `_matching_at`） |
| `loadItem(_:scope:requestBox:completion:)` / `cancelLoad(_:)` | `ntk_clipboard_load_item_async`（リクエスト ID） / `ntk_clipboard_cancel_load` |
| `ClipboardLoadedItem` | `ntk_clipboard_loaded_item_kind` / `_text` / `_url` / `_image_data` / `_image_type` / `_file_path` / `_free` |
| `cancelAllLoads` | なし（リクエストごとにキャンセルします） |
| `detectPatterns` | `ntk_clipboard_detect_patterns_async` と `NTK_CLIPBOARD_PATTERN_*` のビット |
| `detectValues` と `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async` と JSON オブジェクト |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing_async` / `_stop_observing_async` |
| `onEvent` と `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove` と `ntk_clipboard_change_kind` / `_scope_kind` / `_scope_name` / `_types_added_count` / `_types_added_at` / `_types_removed_count` / `_types_removed_at` / `_free` |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteControl`、`PasteControlFactory` | なし |
| `init(timeouts:limits:)` | なし（`shared` の既定値です） |
| `ClipboardError.errorCode` | `ntk_clipboard_error`（上の表） |

---

## macOS

macOS 15.0 以降のシステムペーストボード（`NSPasteboard`）です。macOS ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift API | `MacClipboardManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_clipboard_*` | `<MacLibraryCApi/NativeToolkitC/Clipboard.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`（`mac-native-toolkit-2.0.0.xcframework` と組み合わせて使います） |

- 最小デプロイメントターゲット: macOS 15.0
- Xcode: Swift API を使ってビルドするには 26.3 以降
- 対応範囲: コピーと追記、読み取りとスナップショット、名前付き・ユニークペーストボード、任意のスレッドから `RequestBox` でキャンセルできるパターン検出（macOS 15.4 以降）、複数の受け手を持てる変更監視、配置するだけで使えるペーストボタン（Swift API のみ）です。
- ほかの機能とアプリ全体で変わる点: [macOS ライブラリを 2.0.0 へ移行する](index.ja.md#macos-ライブラリを-200-へ移行する)

### 1.x からの変更点

モジュール名は `MacLibrary` のままで、1.x のクリップボードの操作は名前も引数も変わっていません。変わる点は次のとおりです。

| 1.x | 2.0.0 |
|---|---|
| バージョン 1.3.0 のライブラリの XCFramework | `mac-native-toolkit-2.0.0.xcframework`。Swift 6 の言語モードでビルドしています |
| `ClipboardCallbackResult`、`ClipboardVoidCallback`、`startObserving` の `onEvent`、`makePasteButton` の `onPaste` | 同じものが `@Sendable` になりました。Swift 6 の言語モードでは、`Sendable` でない値をキャプチャするクロージャはコンパイルできなくなります |
| `ClipboardLog` と `Log` | 削除しました。ライブラリは `os.Logger` でログを出します |
| 別の XCFramework だった Unity ブリッジ | 配布しません。C、C++、Objective-C、その他の言語は [C ABI](#c-abi-2) を使います |
| `startObserving(scope:interval:onEvent:)` が変更の唯一の受け手でした | 新しい `changes` ハブの 1 つの登録を管理します。`changes.add` でさらに登録できます（[複数の受け手（changes）](#複数の受け手changes) を参照） |
| 検出はキャンセルできませんでした | `detectPatterns`、`detectValues`、`detectMetadata` は `RequestBox` を受け取り、`cancelLoad(_:)` で任意のスレッドから 1 件をキャンセルできます（[検出のキャンセル（RequestBox）](#検出のキャンセルrequestbox) を参照） |

### MacClipboardManager

`MacClipboardManager` はクリップボードの入口です。通常の用途では `MacClipboardManager.shared` のインスタンスを使います。以下の例は、サンプルアプリと同じく `os.Logger` でログを出します。

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ClipboardSampleView")

let manager = MacClipboardManager.shared
```

<p align="center">
    <img src="images/mac/clipboard/Example_MacClipboardManager_Overview.png" alt="Example_MacClipboardManager_Overview" width="400" />
</p>

本節のスクリーンショットは `MacLibraryExample` のものです。同アプリの Clipboard 画面は、以下の節と同じ順序で操作をまとめています。

#### スレッド

| メンバー | スレッド |
|---|---|
| `shared` とすべての操作 | メインアクターです。SwiftUI と AppKit のコードは既にメインアクター上で動いています。ほかのコンテキストからは `await MainActor.run { ... }` を使います |
| `cancelLoad(_:)` | 任意のスレッドから呼べ、メインスレッドを待つことはありません。メインアクター上で一度 `shared` を読み、その参照を保持しておけば、ほかの場所から呼べます |
| コールバック形式の完了 | メインアクターで、ちょうど 1 回 |
| `startObserving` の `onEvent`、`changes` のハンドラー、ペーストボタンの `onPaste` | メインアクター |
| ペーストボタンのビューの解放 | メインスレッド。解放した後は `onPaste` は呼ばれません |

アプリがペーストしてよいかを macOS がユーザーに確認している間も、メインスレッドは動き続けます。ほかの完了は届き、確認を求めた操作はユーザーが答えた時点で完了します。

#### 2 つの呼び出し形式

ペーストボードに到達する操作には、すべて 2 つの形式があります。

- `async throws`（Swift の呼び出し側に推奨）: 型付きの値を返し、失敗すると `ClipboardError` を throw します。
- コールバック: `(isSuccess, value?, errorCode, errorMessage?)`、`removePasteboard` では `(isSuccess, errorCode, errorMessage?)` を受け取ります。コールバックは、早い段階の失敗でも、メインアクター上でちょうど 1 回だけ実行されます。`nil` を渡すと、結果を報告せずに操作を実行します。

```swift
// async throws（Swift の呼び出し側に推奨）
Task {
    do {
        let ownership = try await MacClipboardManager.shared.copy(content, scope: scope)
        logger.info("changeCount=\(ownership.changeCount)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}

// コールバック（同等）
MacClipboardManager.shared.copy(content, scope: scope) { isSuccess, ownership, errorCode, errorMessage in
    logger.info("isSuccess=\(isSuccess), errorCode=\(errorCode)")
}
```

`accessBehavior`、`startObserving`、`stopObserving`、`checkForegroundChange`、`makePasteButton`、`cancelLoad`、`changes` ハブはすぐに完了するため、同期の形式 1 つだけを持ちます。

以下の例は、サンプルアプリと同じく `async throws` 形式を使います。SwiftUI の `Button` のアクションは同期のため、各呼び出しを `Task { ... }` で包んでいます。`scope` は、サンプル画面で選択しているペーストボードです（[スコープ](#スコープ-1) を参照）。

#### コンテンツは型識別子とバイト列の辞書です

`ClipboardContent` はアイテムの順序付きリストを持ち、各アイテムは uniform type identifier からバイト列への辞書を持ちます。`.plainText` のような便宜的なケースはありません。書いたものがそのままペーストボードに載ります。

```swift
let content = ClipboardContent(items: [
    ClipboardItemData(representations: [
        "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
    ])
])
```

型識別子は、システムが宣言しているかどうかではなく、形式で確認します。`com.mycompany.myformat` も書き込み、読み取れます。ペーストボタンは例外です（[ペーストコントロール](#ペーストコントロール-1) を参照）。

#### 既定値

| 設定 | 既定値 |
|---|---|
| `scope` | `.general`。システムのペーストボードです |
| `copy` の `options` | `ClipboardCopyOptions.default`。`localOnly: true` です |
| 監視の `interval` | `MacClipboardManager.defaultObservationInterval`（0.5 秒）。0 より大きく 60 以下である必要があります |
| ペーストボタンの `timeout` | 15 秒 |
| サイズの上限（`ClipboardLimits.default`） | 10 MiB を超える表現はログに記録します。100 MiB を超える表現、または合計 200 MiB を超える内容は 1506 で失敗します。ほかの上限は `MacClipboardManager(limits:)` に渡します |

サイズの上限は暫定の値です。実機では計測していません。

#### プライバシー: macOS が確認すること

macOS 15.4 以降では、ほかのアプリが一般ペーストボードに置いた内容を読み取ると、macOS がペーストを許可するかどうかをユーザーに確認することがあります。各操作の動作は次のとおりです。

| 操作 | 内容を読み取るか | ユーザーに確認することがあるか | ユーザーが拒否した場合 | キャンセル |
|---|---|---|---|---|
| `detectPatterns` | いいえ | いいえ | - | できます（`RequestBox`） |
| `detectMetadata` | いいえ | いいえ | -（確認なしで 1514 で失敗することがあります。[メタデータの検出](#メタデータの検出) を参照） | できます（`RequestBox`） |
| `detectValues` | はい | はい | `detectionDenied`（1514）を throw します | できます（`RequestBox`） |
| `read`、`readData` | はい | はい | エラーにはなりません。ペーストボードは空として読み取られます | できません |
| `snapshot` | いいえ。提示されている型を列挙するだけで、データは取得しません | 未計測（それでも macOS がアクセスをユーザーに知らせることがあります） | 未計測 | できません |
| `accessBehavior` | いいえ | いいえ | - | - |
| `copy`、`append`、`clear` | - | いいえ | - | - |

- 内容を読み取らないことは、ユーザーに知らされないことの約束ではありません。macOS はどの読み取りもユーザーに知らせることがあります。
- 拒否された `read` や `readData` は、空のペーストボードと区別できません。
- 名前付きペーストボードとユニークペーストボードで確認が表示されるかどうかは計測していません。

### セットアップ

1. `mac-native-toolkit-2.0.0.xcframework` をアプリのターゲットに **Embed & Sign** で追加します（手順は [対応プラットフォーム: macOS](index.ja.md#対応プラットフォーム-macos-arm64-x86_64) にあります）。
2. クリップボードを使用するファイルでライブラリをインポートします。

```swift
import MacLibrary
```

初期化もエンタイトルメントも必要ありません。

### スコープ

スコープは `.general`、`.named(String)`、`.unique(String)` のいずれかです。一般ペーストボードは常に存在します。名前付き・ユニークペーストボードは作成が必要で、**アプリを終了しても解放されません**。ペーストボードサーバーの中に残ります。`removePasteboard(_:)` で解放してください。また、機密データを名前付きペーストボードに置かないでください。

#### 名前付きペーストボードの作成

`createPasteboard` はペーストボードを作成しますが、**同じ名前が既にある場合はそれを取得します**。そのため同じ名前で 2 回呼んでも、内容を保ったまま同じペーストボードが返ります。

```swift
Task {
    let scope = try await MacClipboardManager.shared.createPasteboard(.named("nt-sample"))
}
```

#### ユニークペーストボードの作成

ユニークペーストボードには毎回新しいシステム名が割り当てられます。`createPasteboard` が返すスコープは、削除するまでそのペーストボードを指します。別のものを作成しても、最初のものは変わりません。サンプルアプリは一度に 1 つのスコープだけを保持するため、別のものを作成する前に前のペーストボードを削除します。不要になったペーストボードは削除してください。

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(previous)
    let scope = try await MacClipboardManager.shared.createPasteboard(.unique)
}
```

#### 現在のペーストボードの削除

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(scope)
}
```

#### 一般ペーストボードの削除（エラー 1508）

一般ペーストボードとそのほかの標準ペーストボードは解放できません。

```swift
Task {
    do {
        try await MacClipboardManager.shared.removePasteboard(.general)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1508
    }
}
```

#### 空の名前でのペーストボード作成（エラー 1505）

空の名前は拒否されます。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.createPasteboard(.named(""))
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1505
    }
}
```

### コピー

`copy` はペーストボードの所有権を取得して内容を置き換え、後で `append` が必要とする `PasteboardOwnership`（スコープと、書き込み後の変更回数）を返します。

#### テキストのコピー

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        scope: scope
    )
    logger.info("changeCount=\(ownership.changeCount)")
}
```

#### URL のコピー

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.url": Data("https://www.apple.com".utf8)
            ])
        ]),
        scope: scope
    )
}
```

#### 画像のコピー

`pngData` は PNG 画像のバイト列を持ちます。サンプルアプリは 8 x 8 の色見本を描画します。

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.png": pngData])
        ]),
        scope: scope
    )
}
```

#### 複数アイテムのコピー

すべてのアイテムがペーストボードに載ります。**そのうちどれを使うかは、受け取る側のアプリが決めます。** 例えば TextEdit はすべてを貼り付けます。

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)]),
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)]),
        ]),
        scope: scope
    )
}
```

#### 複数表現のコピー

1 つのアイテムが同じ内容を 2 つの形式で持ちます。片方の形式を読めないアプリでも、もう片方を見つけられます。

```swift
Task {
    let text = "Copied from MacLibraryExample."
    let rtf = "{\\rtf1\\ansi \(text)}"
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data(text.utf8),
                "public.rtf": Data(rtf.utf8),
            ])
        ]),
        scope: scope
    )
}
```

#### 一部だけ貼り付けられる内容のコピー

2 つのアイテムのうち 1 つは、サンプルのペーストボタンが受け入れない型です。[ペーストコントロール](#ペーストコントロール-1) のためにペーストボードを準備します。ボタンが受け取るのは 1 つのアイテムで、部分的な失敗にはなりません。

```swift
Task {
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)]),
            ClipboardItemData(representations: ["com.example.unaccepted": Data("opaque".utf8)]),
        ]),
        scope: scope
    )
}
```

#### 空のコピー（エラー 1501）

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(ClipboardContent(items: []), scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1501
    }
}
```

#### 表現が空のアイテムのコピー（エラー 1502）

表現を持たないアイテムは拒否されます。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(
            ClipboardContent(items: [ClipboardItemData(representations: [:])]),
            scope: scope
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1502
    }
}
```

### コピーオプション

`ClipboardCopyOptions(localOnly:)` は、内容を Universal Clipboard でほかのデバイスへ提供するかどうかを決めます。

#### localOnly の既定値は true です

**明示的に指定しない限り、コピーした内容はほかのデバイスへ提供されません。** `ClipboardCopyOptions.default` は `localOnly: true` で、オプションを渡さない `copy` はこれを使います。内容をほかのデバイスへ渡したい場合は、`localOnly: false` を渡してください。サンプルアプリでは、トグルでこの値を設定します。

```swift
Task {
    let options = ClipboardCopyOptions(localOnly: false)   // 他のデバイスへ提供する
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: [
                "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
            ])
        ]),
        options: options,
        scope: scope
    )
    logger.info("localOnly=\(options.localOnly), changeCount=\(ownership.changeCount)")
}
```

2026-09-03 に macOS 26.3 と iOS 18.7.2 の間で Handoff 経由で計測しました。`localOnly: false` では約 1 秒で相手のデバイスに到達し、`localOnly: true` では到達せず、相手のデバイスは自身のクリップボードを保持し続けました。これは 1 組のデバイスでの計測であるため、すべてのデバイスと OS での保証ではなく、その組み合わせでの根拠として扱ってください。

### 追記

`append` は **ownership が指すペーストボード**にアイテムを追加します。`append` 自体はスコープを受け取りません。ownership がスコープを運びます。

#### コピーしてから追記する

```swift
Task {
    let ownership = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)])
        ]),
        scope: scope
    )
    let appended = try await MacClipboardManager.shared.append(
        ClipboardContent(items: [
            ClipboardItemData(representations: ["public.utf8-plain-text": Data("appended".utf8)])
        ]),
        ownership: ownership
    )
    logger.info("changeCount=\(appended.changeCount)")
}
```

`append` も ownership を返します。サンプルアプリの AppendWithLastOwnership ボタンと同じく、それを次の `append` に渡してください。

#### append は追記先のプライバシー設定を引き継ぎます

`append` はオプションを受け取りません。`localOnly: true` でコピーした内容に追記しても、ペーストボードが再公開されることはありません。元の内容も追記したアイテムも、ほかのデバイスには届きません。上記と同じデバイスの組み合わせで 2026-09-03 に計測しました。

#### 所有権を失った状態での追記（エラー 1511）

自分のアプリやほかのアプリケーションを含め、何かがペーストボードに書き込んだ時点で所有権は失われます。`append` は先に変更回数を照合し、書き込まずに throw します。サンプルアプリは 2 回コピーし、最初の ownership で追記します。

```swift
Task {
    let stale = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("first".utf8)])]),
        scope: scope
    )
    _ = try await MacClipboardManager.shared.copy(
        ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("second".utf8)])]),
        scope: scope
    )
    do {
        _ = try await MacClipboardManager.shared.append(
            ClipboardContent(items: [ClipboardItemData(representations: ["public.utf8-plain-text": Data("late".utf8)])]),
            ownership: stale
        )
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1511
    }
}
```

自分のアプリが所有権を奪った場合も、ほかのアプリケーションが奪った場合も、エラーは同じです。ライブラリは「所有権がもう成立しない」ことを報告するのであって、誰が奪ったかは報告しません。iOS と異なり、ほかのアプリが書き込んだ後に `append` が黙って成功することはありません。

### 読み取り / 検査

#### Read

`read` は、すべてのアイテムをその全表現とともに返し、変更回数も返します。

```swift
Task {
    let result = try await MacClipboardManager.shared.read(scope: scope)
    for (index, item) in result.items.enumerated() {
        logger.info("item \(index): \(item.totalBytes) bytes, \(item.representations.count) types")
    }
}
```

返ってくる内容について、コードを書く前に知っておくべきことが 2 つあります。

**アイテムは、書いた側が指定した数より多くの表現を持ちます。** AppKit が変換できる型を追加するためです。TextEdit からリッチテキストをコピーすると、`public.rtf`、`public.utf8-plain-text`、`public.utf16-external-plain-text` が同時に載ります。必要な型を照合してください。型の集合を完全一致で比較しないでください。

**`totalBytes` はそのアイテムの全表現の合計であり、コピーした対象の大きさではありません。** Finder でテキストファイルを 1 つコピーすると約 850 KB になりました。ペーストボードがファイルのアイコンを `com.apple.icns` として一緒に運ぶためです。

#### 特定の型の読み取り

`readData` は、その型を持つ最初のアイテムから 1 つの型のバイト列を返し、ペーストボードにその型が無い場合は `nil` を返します。**型が無いことは通常の結果であり、エラーではありません。**

```swift
Task {
    let data = try await MacClipboardManager.shared.readData(
        utType: "public.utf8-plain-text",
        scope: scope
    )
    logger.info("bytes=\(data?.count ?? -1)")   // -1: プレーンテキストがない
}
```

Finder でコピーしたファイルは `public.utf8-plain-text` を持っており、そのバイト列は一般にファイルの完全パスです。読み取った内容は、ユーザーが渡すつもりでなかった情報を含みうるものとして扱ってください。サンプルアプリはサイズだけを表示します。

#### Snapshot

`snapshot` は、各アイテムの型と変更回数を報告します。

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(scope: scope)
    logger.info("items=\(snapshot.itemTypes.count), changeCount=\(snapshot.changeCount)")
}
```

#### 型フィルタ付きの Snapshot

`matchingItemIndexes` は、指定した型のいずれかを持つアイテムを列挙します。

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(
        matchingTypes: ["public.utf8-plain-text"],
        scope: scope
    )
    logger.info("matching=\(snapshot.matchingItemIndexes.count) of \(snapshot.itemTypes.count)")
}
```

#### 空フィルタでの Snapshot（エラー 1512）

空のフィルタは何にも一致しません。それは呼び出し側から見ると「ペーストボードが空」と区別がつかないため、代わりに拒否されます。絞り込まない場合は `nil`（既定値）を渡してください。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.snapshot(matchingTypes: [], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1512
    }
}
```

#### Access Behavior

同期メソッドです。このアプリによる一般ペーストボードの読み取りに対するユーザーの設定を報告します。値は `.default`、`.ask`、`.alwaysAllow`、`.alwaysDeny` のいずれかで、macOS 15.4 未満では `.unavailable` です。

```swift
let behavior = try MacClipboardManager.shared.accessBehavior(scope: scope)
logger.info("behavior=\(behavior.rawValue, privacy: .public)")
```

テストした macOS 15 と macOS 26 のマシンでは値が異なっていたため、読み取りで確認が表示されるかどうかを、この値だけで判断しないでください。

### 検出

検出には **macOS 15.4 以降**が必要です。それ未満では、何も読み取らずに `detectionUnavailable`（1513）を throw します。パターンは `ClipboardDetectionPattern` の値で、`.probableWebURL`、`.probableWebSearch`、`.number`、`.links`、`.phoneNumbers`、`.emailAddresses`、`.postalAddresses`、`.calendarEvents`、`.shipmentTrackingNumbers`、`.flightNumbers`、`.moneyAmounts` があります。

サンプルアプリは、各検出の対象を固定するため、最初に `See https://www.apple.com or write to support@example.com.` を選択中のペーストボードにコピーします。

#### パターンの検出

内容を読まずに、内容がどのパターンを持つかを報告します。サンプルアプリは `RequestBox` を渡しているため、画面を離れると、まだ待っている検出はキャンセルされます。それ以外の場合、結果は同じです。

```swift
let box = RequestBox()
Task {
    let found = try await MacClipboardManager.shared.detectPatterns(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope,
        requestBox: box
    )
    logger.info("found=\(found.map(\.rawValue).sorted().joined(separator: ", "), privacy: .public)")
}
```

#### 値の検出

一致した値（`ClipboardDetectedValues`）を返します。**この操作は内容を読み取り、macOS が先にユーザーに確認することがあります。** そのため、ユーザーの操作を起点に呼び出してください。拒否された場合は `detectionDenied`（1514）を throw します。

```swift
Task {
    let values = try await MacClipboardManager.shared.detectValues(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope
    )
    // 件数だけを記録します。値はユーザーの内容です。
    logger.info("links=\(values.links.count), emails=\(values.emailAddresses.count)")
}
```

#### メタデータの検出

内容を読まずに macOS が提供するメタデータ（`ClipboardDetectedMetadata`: `metadataTypes` と `contentTypeIdentifier`）を報告します。**記述できない内容（プレーンテキストを含みます）に対しては、ユーザーに確認することなく失敗します。** サンプルアプリは先にプレーンテキストをコピーし、この失敗を想定しています。

```swift
Task {
    do {
        let metadata = try await MacClipboardManager.shared.detectMetadata(scope: scope)
        logger.info("types=\(metadata.metadataTypes.count)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // プレーンテキスト: 1514 または 1515
    }
}
```

macOS 15 と 26 でのライブラリの計測では、プレーンテキストに対して `detectionDenied`（1514）になりました。一方、サンプルアプリは `detectionFailed`（1515）を想定しています。どちらも「メタデータなし」として扱ってください。「報告するものがない」と「報告できなかった」は区別できません。

#### パターンを指定しない検出（エラー 1503）

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.detectPatterns([], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1503
    }
}
```

#### 検出のキャンセル（RequestBox）

各検出には、どちらの呼び出し形式にも `requestBox:` を受け取る形式があります。`cancelLoad(_:)` はボックスの検出を終わらせます。その完了は、検出がまだ始まっていない場合も含めて、すぐに `cancelled`（1524）で届き、システムの回答は届いた時点で破棄されます。検出が既に完了している場合は何も起きません。サンプルアプリは、画面が閉じられるときにキャンセルします。

```swift
// メインアクター上で: MacClipboardManager.shared は @MainActor なので、マネージャーはそこで取得します。
let manager = MacClipboardManager.shared

// 画面が閉じられるとき。cancelLoad(_:) は nonisolated なので、どのスレッドからでも呼べます。
// pendingDetection: まだ待っている可能性がある検出のボックス。
if let box = pendingDetection {
    manager.cancelLoad(box)
}
```

- ボックスは 1 つのリクエストに属します。既に使ったボックスを渡すと `invalidConfiguration`（1523）で失敗します。
- `detectValues` のペーストの確認に対するユーザーの回答を待つのをやめるには、キャンセルします。`read`、`readData`、`snapshot` はキャンセルできません。
- `RequestBox` は `Sendable` です。任意のスレッドで読み取れる `isClosed` は、リクエストが終了した時点、またはキャンセルされた時点で `true` になります。その時点で、完了がまだメインスレッドへ向かっている途中のことがあります。

### 監視

#### 監視の開始

同期メソッドです。`onEvent` は、ペーストボードが変化するたびに、スコープと新しい変更回数とともにメインアクター上で実行されます。もう一度呼ぶと、失敗せずに前の監視を置き換えます。

```swift
try MacClipboardManager.shared.startObserving(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}
```

アプリが非アクティブの間、監視は停止し、復帰時に追いつきます。**バックグラウンドの間に 3 回変化があっても、届くイベントは 1 回です。** ペーストボードは過去に保持していた内容の履歴を持たないためです。解決できないスコープを渡すと throw し、動作中の監視はそのまま残ります。

#### 不正な間隔（エラー 1523）

間隔は 0 より大きく、60 秒以下である必要があります。

```swift
do {
    try MacClipboardManager.shared.startObserving(scope: scope, interval: 0) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1523
}
```

#### 監視の停止

冪等で、throw しません。画面が閉じられるときに呼び出してください。マネージャーは共有されているため、呼ばないとポーリングが続きます。

```swift
MacClipboardManager.shared.stopObserving()
```

#### 複数の受け手（changes）

`startObserving` は `MacClipboardManager.shared.changes` の 1 つの登録を管理します。`changes` は必要なだけ登録を受け付けるハブで、登録ごとに独自のスコープと間隔を持ちます。スコープは、そのスコープの登録の中で最も短い間隔でポーリングされます。`stopObserving` が削除するのは `startObserving` の登録だけです。ほかの登録は引き続き受け取り、両方を使うコンポーネントには 1 つの変化が 2 回届きます。

```swift
let observation = try MacClipboardManager.shared.changes.add(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}

// 後で
MacClipboardManager.shared.changes.remove(observation)
```

`add` は `startObserving` と同じく throw します（間隔は 1523）。既に削除した監視を削除しても何も起きません。

#### 前面復帰時の変更確認

同期メソッドです。このアプリが最後に見た時点からペーストボードが変化したかを報告し、そのスコープでの初回呼び出しでは `true` を返します。

```swift
let changed = try MacClipboardManager.shared.checkForegroundChange(scope: scope)
logger.info("changed=\(changed)")
```

**監視と併用せず、監視の代わりに使用してください。** 両者は同じ目印を動かすため、監視が動作している間は、この呼び出しはほぼ常に `false` を返します。ポーリングが既に変化を検出し、報告済みだからです。比較するのは変更回数だけで、アプリがフォアグラウンドにあるかどうかは見ません。

### ペーストコントロール

`makePasteButton` は、システムのペーストボタンを `NSView` として返します。同期メソッドです。ビューの生成は即座に完了するファクトリ操作であり、押下時に始まるロードは、押下ごとに 1 回、アイテムと失敗をまとめて `onPaste` で報告します。前の押下のロード中に新しく押すと、新しい押下が前のものに取って代わります。前の押下の結果は破棄され、新しい押下だけが報告します。

```swift
let button = try MacClipboardManager.shared.makePasteButton(
    acceptedTypes: ["public.utf8-plain-text", "public.png"],
    timeout: 5
) { result in
    logger.info("items=\(result.items.count), failures=\(result.failures.count), partial=\(result.isPartial)")
}
```

SwiftUI では `NSViewRepresentable` でホストし、**生成は 1 回だけ**にしてください。呼び出すたびにローダーが登録されます。

```swift
struct PasteButtonHost: NSViewRepresentable {
    let view: NSView

    func makeNSView(context: Context) -> NSView { view }
    func updateNSView(_ nsView: NSView, context: Context) {}
}
```

<p align="center">
    <img src="images/mac/clipboard/Example_MacClipboardManager_PasteControl.png" alt="Example_MacClipboardManager_PasteControl" width="400" />
</p>

システムのコントロールの挙動から、次のことが導かれます。

- **`acceptedTypes` は優先順です。** アイテムが提供できる最初の型がロードされるため、同じペーストボードからは常に同じ表現が得られます。
- **このボタンは一般スコープ専用です。** ほかの呼び出しがどのスコープを使っていても、システムのペーストボードから貼り付けます。
- **システムは `acceptedTypes` に一致するものだけをローダーに渡します。** 受け入れていない型のアイテムは届きません。[一部だけ貼り付けられる内容のコピー](#一部だけ貼り付けられる内容のコピー) の内容を貼り付けても、結果はアイテム 1 件であり、部分的な失敗にはなりません。
- **ボタンは常に押せる状態です。** iOS のペーストコントロールと異なり、受け入れる型がペーストボードにあってもなくても無効化されません。
- **`timeout` はロード全体にかかります。** 期限を過ぎてもロード中のアイテムは `pasteLoadTimedOut`（1522）の失敗になり、ロードできないアイテムは `pasteLoadFailed`（1521）になります。
- **ビューはメインスレッドで解放してください。** 解放した後は `onPaste` は呼ばれず、進行中のロードはキャンセルされます。メインスレッドで結果を配信している最中に、最後の参照が別のスレッドで解放された場合は、その 1 件の結果が届くことがあります。

#### 不正な型識別子（エラー 1504）

形式が正しくない型識別子や、システムが宣言していない型識別子は、押下時ではなくボタンの生成時に拒否されます。`copy` と異なり、ボタンには宣言済みの型が必要です。`com.mycompany.myformat` はここでは拒否されます。

```swift
do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["not a uti"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}

do {
    _ = try MacClipboardManager.shared.makePasteButton(acceptedTypes: ["com.mycompany.myformat"], timeout: 5) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1504
}
```

### クリア

`clear` はペーストボードを空にし、**ペーストボードの新しい変更回数**を返します。これは `clearContents()` が返す値であり、削除したアイテムの数ではありません。

```swift
Task {
    let changeCount = try await MacClipboardManager.shared.clear(scope: scope)
    logger.info("changeCount=\(changeCount)")
}
```

### エラー処理

すべての操作は `ClipboardError` を throw します。このエラーは `errorCode` と `errorMessage` を持ち、`LocalizedError` です。メッセージではなく、ケースかコードで分岐してください。

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(content, scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

| コード | ケース | 発生条件 |
|---|---|---|
| 1501 | `emptyContent` | アイテムが 0 件の `copy` / `append` |
| 1502 | `emptyRepresentations(itemIndex:)` | 表現を持たないアイテム |
| 1503 | `emptyDetectionPatterns` | パターン集合が空の検出 |
| 1504 | `invalidTypeIdentifier` | 形式が正しくない型識別子。ペーストボタンでは、システムが宣言していない型識別子も含みます |
| 1505 | `invalidPasteboardName` | 空、または使用できないペーストボード名 |
| 1506 | `contentTooLarge(bytes:limit:)` | 内容がサイズの上限を超えた |
| 1507 | `pasteboardUnavailable(name:)` | 名前付き / ユニークペーストボードを解決できない |
| 1508 | `cannotReleaseStandardPasteboard(name:)` | 一般ペーストボードやそのほかの標準ペーストボードへの `removePasteboard` |
| 1509 | `writeRejected` | ペーストボードが書き込みを拒否した |
| 1510 | `appendRejected` | 所有権は成立しているが、ペーストボードが追記を拒否した |
| 1511 | `ownershipLost(expected:actual:)` | コピー以降にほかの何かがペーストボードに書き込んだ |
| 1512 | `emptyTypeFilter` | フィルタが空の `snapshot` |
| 1513 | `detectionUnavailable(minimumOS:)` | macOS 15.4 未満での検出 |
| 1514 | `detectionDenied` | 検出中にシステムがアプリの読み取りを許可しなかった（後述） |
| 1515 | `detectionFailed` | それ以外の理由で検出が失敗した |
| 1521 | `pasteLoadFailed` | ペーストボタンの押下後にアイテムをロードできなかった |
| 1522 | `pasteLoadTimedOut(seconds:)` | 貼り付けのロードが `timeout` を超えた |
| 1523 | `invalidConfiguration` | 0〜60 秒の範囲外の監視間隔、不正な `ClipboardLimits`、または 2 回使われた `RequestBox` |
| 1524 | `cancelled` | `cancelLoad(_:)` でキャンセルされた検出 |
| 1599 | `unknown` | それ以外 |

#### 1514 と 1515 について

1514 は、`detectValues` の確認をユーザーが拒否したときに届きます。また、`detectMetadata` が内容を記述できないとき（プレーンテキストなど）にも、確認なしで届きます。**1514 だけで分岐しないでください。** 1514 と 1515 を同じように、「内容を検出できなかった」として扱ってください。

#### 通常の利用では発生しないエラーコード

1506、1507、1509、1510 は、API が報告しうるものの、アプリケーションから意図的に発生させることが難しい条件を表します。受け取ったコードを調べられるように一覧に載せているだけであり、それぞれに分岐を書く必要はありません。

### C ABI

- C から、そして C の関数を呼べる言語（C#、Dart、Rust など）から同じクリップボードを使うための API です。Swift のアプリは、代わりに `MacClipboardManager` を直接呼びます。C ABI は、既定の上限を持つ `MacClipboardManager.shared` を呼び出します。
- どの関数も任意のスレッドから呼べ、メインスレッドを**待ちません**。ペーストボードはメインスレッドで使われるため、操作はすべて非同期（`_async`）です。関数は引数を確認し、リクエストをメインキューに入れて戻ります。`NTK_CLIPBOARD_ERROR_NONE` は受け付けたという意味で、その後コールバックが**メインスレッドで必ず 1 回だけ**呼ばれます。変更リスナー（`ntk_clipboard_add_change_listener_async`）は異なります。その `done` は 1 回だけ呼ばれて登録が始まったかどうかを伝え、その後、リスナーを削除するまで `callback` が 0 回以上の変更イベントを受け取ります。その `release` は `ntk_clipboard_listener_remove` の後にだけ呼ばれるため、それまで `user_data` を保持してください。`ntk_clipboard_cancel_detection`、`ntk_clipboard_listener_remove`、読み取り用の関数、`_free` の関数は、呼び出したスレッドで実行します。
- メインスレッドで呼んだ場合、コールバックは関数が戻った後に呼ばれます。ほかのスレッドで呼んだ場合は、関数が戻る前、つまりリクエスト ID などの出力が見える前に呼ばれることがあります。結果の対応付けには `user_data` を使ってください。
- それ以外の戻り値は拒否されたという意味です。コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出したスレッドで既に呼ばれています。`NULL` のコールバックは拒否されます。受け付けられた呼び出しでは、`release` はコールバックの後にメインスレッドで 1 回呼ばれます。`user_data` はそこで解放します。
- 入力（文字列、配列、構造体と、その中のポインター）は、呼び出しの間だけ有効であれば十分です。ライブラリは、必要なものを関数が戻る前にコピーします。
- コールバックが受け取るハンドル（`ntk_clipboard_read_result`、`ntk_clipboard_snapshot`、`ntk_clipboard_change`、`ntk_string`、`ntk_bytes`）は受け取った側のもので、それぞれ対応する `_free` で解放します。エラーが `NTK_CLIPBOARD_ERROR_NONE` でない限り `NULL` です。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。`_free(NULL)` は何もしません。`NULL` を渡した読み取り用の関数は `NULL`、0、または -1 を返します。
- 文字列は NUL 終端の UTF-8 で、厳密な UTF-8 でないテキストは `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。返ってくるテキストでは、U+0000 は U+FFFD になります。真偽値は整数です（0 以外が真）。構造体は 0 で埋め、`struct_size` を設定してから、必要なフィールドを設定します。どのフィールドも 0 が既定値で、予約フィールドは 0 のままにしておく必要があります。2.0.0 のサイズ未満または 4096 を超える `struct_size` は `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、このバージョンが知っている部分より後ろに 0 以外のバイトがあると `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` です。
- すべてのコールバックの `system_code` と `ntk_last_system_code()` は、macOS では常に 0 です。
- コールバックはメインスレッドで実行されます。メインスレッドを長くブロックしないでください。また、コールバックから例外（C++、Objective-C、C#）を外に出さないでください。列挙型の値は増えることがあるため、`default` の分岐を書いてください。
- Swift API と同じく、一般ペーストボードを読み取ると、macOS がユーザーに確認することがあります（macOS 15.4 以降。[プライバシー: macOS が確認すること](#プライバシー-macos-が確認すること) を参照）。macOS が確認している間も、メインスレッドは動き続けます。拒否された読み取りはエラーにならず、空として読み取られます。拒否された `ntk_clipboard_detect_values_async` は `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` です。
- C ABI にないもの: ペーストボタン、独自の上限、`startObserving` / `stopObserving`（`changes.add` と同じく、変更リスナーはそれぞれが独立した登録です）。エラーは、Swift のケースの関連値を持たない値です。

#### ビルド

両方の xcframework をアプリのターゲットに追加し、両方を "Embed & Sign" に設定します。`MacLibraryCApi.framework` は `MacLibrary.framework` に依存しており、この 2 つは同じバージョンの 1 組です。アプリ自身に Swift のコードは必要ありません。最小デプロイメントターゲットは macOS 15.0 です。手順は [対応プラットフォーム: macOS](index.ja.md#対応プラットフォーム-macos-arm64-x86_64) を、すべての機能に共通する規則は [C ABI](index.ja.md#c-abi-2) を参照してください。完了はメインキューを通じて届くため、AppKit アプリと同じく、アプリのメインスレッドはランループを回している必要があります。

`<MacLibraryCApi/NativeToolkitC/Clipboard.h>` をインクルードします。このヘッダーが `Common.h` をインクルードします。代わりに `<NativeToolkitC/Clipboard.h>` をインクルードするには、`dist/1.15.0/mac/include` をヘッダー検索パスに加えます。バインディング生成ツール（ClangSharp、bindgen、ffigen）向けに、同じヘッダーがそこにあります。モジュールを有効にした Objective-C では `@import MacLibraryCApi;` と書けます。ヘッダーは C99 で ASCII だけで書かれており、インクルードするのは `<stddef.h>` と `<stdint.h>` だけです。クリップボードに初期化の関数はありません。以降の例では `#include` の行を省略しています。

```c
/* ライブラリとヘッダーは同じバージョンである必要があります。 */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0 なら 0x020000 */
if (version != NTK_VERSION) {
    /* 埋め込んだフレームワークが、このヘッダーの記述するものではありません。 */
}

/* すべてのコールバックの system_code と同じく、macOS では常に 0 です。 */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h` は、Windows の C ABI が返すリストのハンドル `ntk_string_list` も宣言しています（`Common.h` はどの OS でも同じです）。2.0.0 の macOS にこれを返す関数はありません。OS 間で共有するコードは、同じ方法でこれを読み取ります。

```c
/* 文字列のリストを読み取って解放します（2.0.0 の macOS の関数はこれを返しません）。 */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* NULL なら 0 */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* NULL に対しては何もしません */
}
```

#### ペーストボード

スコープの `NULL` は一般ペーストボードで、0 で埋めた `ntk_clipboard_scope` も同じです。名前付きペーストボードとユニークペーストボードは、種類と名前を持つ `ntk_clipboard_scope` で指定します。`GENERAL` は名前を受け取りません。名前を設定すると `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。

`ntk_clipboard_create_pasteboard_async` は `ntk_clipboard_create_request` を受け取ります。名前を付けた `NAMED`、または名前のない `UNIQUE`（名前はシステムが作ります）です。コールバックは、以降の呼び出しのスコープに設定する種類と名前を受け取ります。`NULL` や空の名前は、すぐに `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` が返ります（Swift API は空の名前を 1505 として報告します）。Swift と同じく、名前付き・ユニークペーストボードはアプリより長く残るため、使い終わったら削除してください。

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_clipboard_scope_kind kind, ntk_string* name)
{
    /* メインスレッドで呼ばれます。error が NONE でない限り name は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope に設定する名前 */
        size_t length = ntk_string_size(name);      /* 終端文字を除いたバイト数 */
        /* 後で必要ならコピーしてください。ntk_string_free まで有効です。 */
        (void)kind; (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL に対しては何もしません */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 一般ペーストボードなら CANNOT_REMOVE_GENERAL です。 */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 1 回だけ呼ばれます。コールバックの後にメインスレッドで、または拒否された呼び出しが戻る前に
       呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

/* 名前付きペーストボードです。作成するか、存在すれば開きます。 */
ntk_clipboard_create_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.kind = NTK_CLIPBOARD_SCOPE_NAMED;
request.name = "nt-sample";
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL,
                                                                  &release_request);

/* ユニークペーストボードです。name は NULL のままにし、システムが作った名前をコールバックが受け取ります。 */
request.kind = NTK_CLIPBOARD_SCOPE_UNIQUE;
request.name = NULL;
error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL, &release_request);

/* 以降の呼び出しでは、スコープでペーストボードを指定します。 */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* または UNIQUE。名前はコールバックが渡したもの */
scope.name = "nt-sample";

/* 削除にはスコープを渡します。NULL は渡せません。 */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);

/* 一般ペーストボードは削除できません。コールバックは CANNOT_REMOVE_GENERAL を受け取ります。 */
ntk_clipboard_scope general;
memset(&general, 0, sizeof(general));
general.struct_size = (uint32_t)sizeof(general);
general.kind = NTK_CLIPBOARD_SCOPE_GENERAL;
error = ntk_clipboard_remove_pasteboard_async(&general, &on_pasteboard_removed, NULL, NULL);
```

#### コピーする

`ntk_clipboard_write_content` は `ClipboardContent` の C 版です。アイテム（`ntk_clipboard_item`）を持ち、各アイテムは表現（`ntk_clipboard_representation`: 型とそのバイト列）を持ちます。1 つの配列の要素は、どれも同じ `struct_size` です。アイテムが 0 個なら `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT`、表現が 0 個のアイテムは `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS`、1 つのアイテムに同じ型が 2 回あると `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、いずれもすぐに返ります。型の形式が正しいかどうかと、内容が上限に収まるかどうかは、コールバックで届きます。

コピーのコールバックは、書き込み後のペーストボードの変更回数を受け取ります（失敗した場合は -1）。後で追記するために保持しておきます。

```c
static void NTK_CALL on_copied(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* メインスレッドで呼ばれます。INVALID_TYPE、CONTENT_TOO_LARGE、UNAVAILABLE、WRITE_REJECTED はここに届きます。 */
}

static void set_representation(ntk_clipboard_representation* representation, const char* type,
                               const uint8_t* data, size_t size)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = type;
    representation->data = data;      /* size が 0 なら NULL でも構いません */
    representation->size = size;
}

static void set_item(ntk_clipboard_item* item, const ntk_clipboard_representation* representations, size_t count)
{
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representations;
    item->representation_count = count;
}

static void set_content(ntk_clipboard_write_content* content, const ntk_clipboard_item* items, size_t count)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = items;
    content->item_count = count;
}

/* png, png_size: PNG 画像のバイト列。 */
static void copy_png(const uint8_t* png, size_t png_size, const ntk_clipboard_scope* scope)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_representation(&representation, "public.png", png, png_size);
    set_item(&item, &representation, 1);
    set_content(&content, &item, 1);
    (void)ntk_clipboard_copy_async(&content, NULL, scope, &on_copied, NULL, NULL);
}

/* 一般ペーストボード（スコープは NULL）へのテキストです。NULL のオプションでは、内容はこの Mac の中だけに置かれます。release は NULL でも構いません。 */
const char* text = "Copied from MacLibraryExample.";
ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_representation(&representation, "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_item(&item, &representation, 1);
set_content(&content, &item, 1);
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* URL は public.url のバイト列です。 */
const char* url = "https://www.apple.com";
set_representation(&representation, "public.url", (const uint8_t*)url, strlen(url));
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 2 つのアイテムです。 */
ntk_clipboard_representation first;
ntk_clipboard_representation second;
set_representation(&first, "public.utf8-plain-text", (const uint8_t*)"first", 5);
set_representation(&second, "public.utf8-plain-text", (const uint8_t*)"second", 6);
ntk_clipboard_item items[2];
set_item(&items[0], &first, 1);
set_item(&items[1], &second, 1);
set_content(&content, items, 2);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 同じテキストの 2 つの表現を持つ 1 つのアイテムです。 */
const char* rtf = "{\\rtf1\\ansi Copied from MacLibraryExample.}";
ntk_clipboard_representation both[2];
set_representation(&both[0], "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_representation(&both[1], "public.rtf", (const uint8_t*)rtf, strlen(rtf));
set_item(&item, both, 2);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* コールバックなしで、すぐに拒否されます。アイテムが 0 個なら EMPTY_CONTENT、表現が 0 個のアイテムは EMPTY_ITEMS です。 */
set_content(&content, &item, 0);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
set_item(&item, both, 0);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
```

#### コピーオプション、追記、クリア

`ntk_clipboard_write_options` は `ClipboardCopyOptions` の C 版です。`NULL` または 0 で埋めた構造体が既定値で、内容はこの Mac の中だけに置かれます。フィールドは `not_local_only` なので、0 のままなら既定値が保たれます。

`ntk_clipboard_append_async` は `ntk_clipboard_ownership` を受け取ります。コピーに渡したスコープ（一般ペーストボードなら `NULL`）と、そのコールバックが受け取った変更回数です。そのコピーの後にほかの何かがペーストボードに書き込んだ場合、コールバックは `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` を受け取り、何も書き込まれません。追記はオプションを受け取りません。

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* change_count: コピーや追記の後は、次の追記に使う値です。クリアの後は、ペーストボードの新しい
       変更回数です（削除したアイテムの数ではありません）。失敗した場合は -1 です。 */
}

static void set_text(ntk_clipboard_representation* representation, ntk_clipboard_item* item,
                     ntk_clipboard_write_content* content, const char* text)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = "public.utf8-plain-text";
    representation->data = (const uint8_t*)text;
    representation->size = strlen(text);
    memset(item, 0, sizeof(*item));
    item->struct_size = (uint32_t)sizeof(*item);
    item->representations = representation;
    item->representation_count = 1;
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->items = item;
    content->item_count = 1;
}

/* scope へのコピーのコールバックが受け取った変更回数を渡して呼びます。 */
static void append_text(const ntk_clipboard_scope* scope, int64_t change_count)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_text(&representation, &item, &content, "appended");

    ntk_clipboard_ownership ownership;
    memset(&ownership, 0, sizeof(ownership));
    ownership.struct_size = (uint32_t)sizeof(ownership);
    ownership.scope = scope;                  /* NULL: 一般ペーストボード */
    ownership.change_count = change_count;
    /* コピーの後にほかの何かが書き込んだ場合、コールバックは OWNERSHIP_LOST を受け取ります。 */
    (void)ntk_clipboard_append_async(&content, &ownership, &on_written, NULL, NULL);
}

ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_text(&representation, &item, &content, "Copied from MacLibraryExample.");

/* Universal Clipboard を通じて、ユーザーのほかのデバイスに内容を提供します。 */
ntk_clipboard_write_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* すべてのアイテムを削除します。ペーストボード自体は残ります。 */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

#### 読み取る

`ntk_clipboard_read_async` は、すべてのアイテムを、そのすべての型とバイト列とともに読み取ります。`ntk_clipboard_read_data_async` は、その型を持つ最初のアイテムから 1 つの型のバイト列を読み取り、その型を持つアイテムがない場合は `NTK_CLIPBOARD_ERROR_NONE` とともに `NULL` を返します。`ntk_clipboard_get_snapshot_async` は、データを取得せずに、各アイテムの型と、渡した型のいずれかに適合する型を持つアイテム（`public.text` は `public.utf8-plain-text` に一致します）を返します。どれもキャンセルできません。ユーザーがペーストを拒否した場合、2 つの読み取りはエラーなしで空のペーストボードを読み取ります（[プライバシー: macOS が確認すること](#プライバシー-macos-が確認すること) を参照）。

型の名前は、読み取り用の関数が返すとおりに届きます。ペーストボードが持つ名前の中の U+0000 は U+FFFD になり、2 つの名前が同じになった場合は両方が列挙されます。列挙された名前を `ntk_clipboard_read_result_data` に渡すと、その名前を本来の名前として持つ型のデータを見つけます。そうでなければ、ペーストボードが持つ名前を並べ替えた順で、該当するもののうち最初の型のデータを見つけます。本来の名前に U+0000 を含む型は、C の文字列では表せないため、`ntk_clipboard_read_data_async` で名前を指定して読み取ることはできません。`ntk_clipboard_read_async` で読み取ってください。

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result は NULL です */
    }
    int64_t change_count = ntk_clipboard_read_result_change_count(result);
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 空。エラーではありません */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            size_t size = 0;
            const uint8_t* data = ntk_clipboard_read_result_data(result, item, type, &size);
            (void)data;
        }
    }
    (void)change_count;
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* その型を持つアイテムがない場合、data は NULL です。 */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* ハンドルなら NULL にはなりません。0 バイトでも同じです */
        size_t size = ntk_bytes_size(data);
        (void)bytes; (void)size;
    }
    ntk_bytes_free(data);
}

static void NTK_CALL on_snapshot(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_snapshot* snapshot)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;
    }
    int64_t change_count = ntk_clipboard_snapshot_change_count(snapshot);
    size_t item_count = ntk_clipboard_snapshot_item_count(snapshot);
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_snapshot_item_type_count(snapshot, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_snapshot_item_type_at(snapshot, item, index, NULL);
            (void)type;
        }
    }
    /* 型のフィルタがなければ、すべてのアイテムが一致します。件数はアイテムの数です。 */
    size_t matching_count = ntk_clipboard_snapshot_matching_count(snapshot);
    size_t i;
    for (i = 0; i < matching_count; ++i) {
        int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 範囲外なら -1 */
        (void)matching_item;
    }
    (void)change_count;
    ntk_clipboard_snapshot_free(snapshot);
}

static void NTK_CALL on_access_behavior(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                        ntk_clipboard_access_behavior behavior)
{
    switch (behavior) {
    case NTK_CLIPBOARD_ACCESS_DEFAULT:
    case NTK_CLIPBOARD_ACCESS_ASK:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_ALLOW:
    case NTK_CLIPBOARD_ACCESS_ALWAYS_DENY:
        break;
    case NTK_CLIPBOARD_ACCESS_UNAVAILABLE:   /* macOS 15.4 未満 */
        break;
    default:
        break;                               /* 後のバージョンの値 */
    }
}

ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.utf8-plain-text", NULL, &on_read_data, NULL, NULL);

/* 型を指定しない場合は NULL と 0 です。NULL でない配列と 0 の件数は INVALID_PARAMETER です。 */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.utf8-plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);

/* 一般ペーストボードの読み取りに対するユーザーの設定です。これだけで判断しないでください。 */
error = ntk_clipboard_get_access_behavior_async(NULL, &on_access_behavior, NULL, NULL);
```

#### 検出する

パターンは `NTK_CLIPBOARD_PATTERN_*` のビットの集合で、名前とビットは iOS と同じです。0 は `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`、不明なビットは `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` で、どちらもすぐに返ります。macOS 15.4 未満では、コールバックは `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` を受け取ります。

検出の各関数は、戻る前にリクエスト ID を `out_request_id`（`NULL` でも構いません）に書き込みます。その ID を渡して任意のスレッドから `ntk_clipboard_cancel_detection` を呼ぶと、コールバックはすぐに `NTK_CLIPBOARD_ERROR_CANCELED` で届き、システムの回答は届いた時点で破棄されます。不明な ID や、コールバックが既に届いた ID では、`NTK_CLIPBOARD_ERROR_NONE` を返して何もしません。

`ntk_clipboard_detect_values_async` は内容を読み取り、macOS が先にユーザーに確認することがあります。拒否された場合は `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` です。`ntk_clipboard_detect_metadata_async` は内容を読み取らず、確認もしませんが、プレーンテキストのように記述できない内容に対しては失敗します（`READ_NOT_ALLOWED` または `DETECTION_FAILED`。どちらも「メタデータなし」として扱ってください）。

値は、1.x の Unity ブリッジが返していたものと同じ、UTF-8 の JSON オブジェクトで届きます。この形式は ABI の一部です。要求したパターンや見つかったパターンにかかわらず、以下のキーは常にすべて存在し、キーは並べ替えられています。後のバージョンでキーが増えることはあっても、これらが変わることはありません。配列の中のオブジェクトは、どれも一致したテキストである `matchedString` も持ちます。ほかの返されるテキストと同じく、文字列中の U+0000 は U+FFFD になります。

| キー | 型 | 見つからない場合 |
|---|---|---|
| `patterns` | 文字列の配列。`ClipboardDetectionPattern` の `rawValue`（`"links"`、`"emailAddresses"` など）で、並べ替えられています | `[]` |
| `probableWebURL`、`probableWebSearch` | 文字列 | `null` |
| `number` | 数値。有限でない値は `null` | `null` |
| `links` | オブジェクト `{"matchedString", "url"}` の配列 | `[]` |
| `phoneNumbers` | オブジェクト `{"label", "matchedString", "phoneNumber"}` の配列。`label` は文字列または `null` | `[]` |
| `emailAddresses` | オブジェクト `{"emailAddress", "label", "matchedString"}` の配列。`label` は文字列または `null` | `[]` |
| `postalAddresses` | オブジェクト `{"city", "country", "matchedString", "postalCode", "state", "street"}` の配列。`matchedString` 以外はそれぞれ文字列または `null` | `[]` |
| `calendarEvents` | オブジェクトの配列。`"startDate"` と `"endDate"`（UTC の ISO 8601、たとえば `"2027-03-03T10:00:00Z"`、または `null`）、`"startTimeZoneIdentifier"` と `"endTimeZoneIdentifier"`（タイムゾーンの識別子または `null`）、`"isAllDay"`（`true` または `false`）、`"matchedString"` | `[]` |
| `flightNumbers` | オブジェクト `{"airline", "flightNumber", "matchedString"}` の配列 | `[]` |
| `moneyAmounts` | オブジェクト `{"amount", "currencyCode", "matchedString"}` の配列。`amount` は数値で、有限でない場合は `null` | `[]` |
| `shipmentTrackingNumbers` | オブジェクト `{"carrier", "matchedString", "trackingNumber"}` の配列 | `[]` |

```c
static void NTK_CALL on_patterns(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* ntk_clipboard_cancel_detection: 正常な結果です */
    }
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_LINK) != 0) {
        /* ペーストボードはリンクを持っています。 */
    }
}

static void NTK_CALL on_values(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON ライブラリで解析します */
        (void)json;
    } else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
        /* ユーザーがペーストを拒否しました。 */
    }
    ntk_string_free(values_json);
}

static void NTK_CALL on_metadata(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_metadata_types types, ntk_string* content_type)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (types & NTK_CLIPBOARD_METADATA_CONTENT_TYPE) != 0) {
        const char* type = ntk_string_data(content_type);   /* uniform type identifier */
        (void)type;
    }
    /* プレーンテキストでは READ_NOT_ALLOWED または DETECTION_FAILED です。メタデータはありません。 */
    ntk_string_free(content_type);                          /* CONTENT_TYPE がなければ NULL */
}

ntk_clipboard_patterns patterns = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_LINK |
                                  NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS;
ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;

/* 内容を読み取りません。確認ダイアログは表示されません。 */
uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(patterns, NULL, &on_patterns, NULL, NULL,
                                                                &request_id);

/* 内容を読み取ります。macOS がユーザーに確認することがあります。回答を待つのをやめるにはキャンセルします。 */
uint64_t values_request = 0;
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL, &values_request);
/* どのスレッドからでも、いつでも呼べます。 */
error = ntk_clipboard_cancel_detection(values_request);

/* out_request_id が NULL の場合、検出はキャンセルできません。 */
error = ntk_clipboard_detect_metadata_async(NULL, &on_metadata, NULL, NULL, NULL);
```

#### 変更イベント

`ntk_clipboard_add_change_listener_async` は 1 つのペーストボードの監視を始めます。これは `changes.add` の C 版です。リスナーはそれぞれが独自のスコープと間隔を持つ独立した登録で、スコープは、そのスコープのリスナーの中で最も短い間隔でポーリングされます。間隔の 0 は既定値（0.5 秒）で、負の値、NaN、60 を超える値は `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` です。Swift API と同じく、アプリが非アクティブの間はポーリングが止まり、その間の変化は、アプリが戻ったときに 1 つのイベントとして届きます。

受け付けられた呼び出しは、リスナーを `out_listener` に書き込み、後で最初のイベントの前にメインスレッドで `done` を 1 回呼びます。

| `done` が受け取る値 | その後 |
|---|---|
| `NTK_CLIPBOARD_ERROR_NONE` | リスナーを削除するまでイベントが届きます。`release` は削除の後に呼ばれます |
| エラー（`NTK_CLIPBOARD_ERROR_UNAVAILABLE`（スコープを解決できない）など） | イベントは届きません。`release` は `done` の後に呼ばれます |
| `NTK_CLIPBOARD_ERROR_CANCELED`（監視が始まる前に削除された） | イベントは届きません。`release` は `done` の後に呼ばれます |

`NULL` でない `out_listener` ごとに、`done` が失敗を報告した後でも、`ntk_clipboard_listener_remove` を 1 回呼んでください。メインスレッドで削除した場合、リスナーにそれ以降のイベントは届きません。別のスレッドから削除した場合は、`release` が実行されるまでイベントが届くことがあるため、`user_data` は `release` で解放してください。

`ntk_clipboard_check_foreground_change_async` は、変更回数を、同じスコープに対する前回の確認（自身のものか、変更リスナーのもの）と比較します（フォアグラウンドかどうかは確認しません）。**macOS では、スコープに対する最初の確認は 1 を返します**（iOS は 0 を返します）。リスナーと併用せず、リスナーの代わりに使ってください。

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* メインスレッドで呼ばれます。change は受け取った側のものです。 */
    ntk_clipboard_scope_kind kind = ntk_clipboard_change_scope_kind(change);   /* NULL なら -1 */
    const char* name = ntk_clipboard_change_scope_name(change, NULL);           /* 一般ペーストボードなら NULL */
    int64_t change_count = ntk_clipboard_change_count(change);
    (void)kind; (void)name; (void)change_count;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL on_listening(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 最初のイベントの前に 1 回だけ呼ばれます。監視が始まった場合は NONE です。 */
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 1 回だけ、メインスレッドで、または呼び出しが拒否された場合は呼び出したスレッドで呼ばれます。user_data はここで解放します。 */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 変更回数が前回の確認と異なる場合（と最初の確認）、changed は 1 です。 */
}

void* state = NULL;   /* 独自の状態です。user_data として渡し返されます */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener_async(NULL, 0.0, &on_clipboard_changed,
                                                                    &on_listening, state,
                                                                    &release_listener_state, &listener);

/* 後で、呼び出しが書き込んだリスナーに対して 1 回だけ呼びます。NULL には何もしません。この後はハンドルが無効になります。 */
ntk_clipboard_listener_remove(listener);
listener = NULL;

/* リスナーを使わない場合: アプリがフォアグラウンドに戻ったときに呼びます。 */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);
```

#### エラー値

`ntk_clipboard_error` は、上の関数のうち、読み取り用の関数、`_free` の関数、`ntk_clipboard_listener_remove` を除くすべての戻り値であり、すべてのコールバックの `error` です。戻り値は呼び出しが受け付けられたかどうかを示し、コールバックは受け付けられた操作がどう終わったかを示します。値は増えることがあるため、`default` の分岐を書いてください。

| 値 | 名前 | 返る場所 | 条件 | Swift の `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 両方 | 受け付けた / 成功した | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 戻り値 | `NULL` のコールバックや必須の引数、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 以外の予約フィールド、範囲外のスコープの種類やパターンのビット、`GENERAL` に設定した名前、`NAMED` や `UNIQUE` での `NULL` または空の名前（作成時は `UNIQUE` に設定した名前）、アイテムの中で 2 回現れる同じ型、件数が 0 の `NULL` でない型の配列、0 未満・60 超・NaN の間隔 | 1512、1523（ここで先に確認されます） |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 両方 | 戻り値: このバージョンが知らない構造体の部分に 0 以外のバイトがある。コールバック: macOS 15.4 未満での検出 | 1513 |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | コールバック | 分類できない失敗 | 1599 |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | 戻り値 | `item_count` が 0 | 1501 |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 戻り値 | アイテムの `representation_count` が 0 | 1502 |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | コールバック | 名前付き / ユニークペーストボードを解決できない | 1507 |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | コールバック | `ntk_clipboard_detect_values_async` でユーザーがペーストを拒否した。`ntk_clipboard_detect_metadata_async` が記述できない内容 | 1514 |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 戻り値 | `patterns` が 0 | 1503 |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | コールバック | 形式が正しくない型識別子 | 1504 |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | コールバック | ライブラリが使用できないペーストボード名 | 1505 |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | コールバック | 100 MiB を超える表現、または 200 MiB を超える内容 | 1506 |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | コールバック | 一般ペーストボードやそのほかの標準ペーストボードの削除を指定した | 1508 |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | コールバック | `ntk_clipboard_cancel_detection`。`done` では、監視が始まる前に削除されたリスナー | 1524（`cancelled`。C の名前は L が 1 つです） |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | コールバック | ほかの理由で検出が失敗した | 1515 |
| 30 | `NTK_CLIPBOARD_ERROR_WRITE_REJECTED` | コールバック | ペーストボードが書き込みまたは追記を拒否した | 1509、1510 |
| 31 | `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` | コールバック | ownership の変更回数のもとになった書き込みの後に、ほかの何かがペーストボードに書き込んだ | 1511 |

macOS では返りません: 2（`NOT_INITIALIZED`）、5（`OUT_OF_MEMORY`）、8、11、15、16、17、19、20、21、23、25、26。これらはほかの OS が使います。24（`LOAD_FAILED`）と 28（`TIMED_OUT`）は 1521 と 1522 の C の名前ですが、これらを報告するのはペーストボタンだけなので、C ABI からも届きません。同じ名前の値は、どの OS でも同じ番号です。

#### Swift の API との対応

| Swift API | C ABI |
|---|---|
| `MacClipboardManager.shared` | なし（関数はグローバルで、`shared` を使います） |
| `PasteboardScope` | `ntk_clipboard_scope`（`NULL` は `.general`） |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async` と `ntk_clipboard_create_request`（種類と名前が返り、名前は `ntk_string` で届きます） / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async`（コールバックは変更回数を受け取ります） |
| `ClipboardContent`、`ClipboardItemData` | `ntk_clipboard_write_content`、`ntk_clipboard_item`、`ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_write_options`（`not_local_only`） |
| `PasteboardOwnership` | `ntk_clipboard_ownership`（スコープと変更回数） |
| `read` と `ClipboardReadResult` | `ntk_clipboard_read_async` と `ntk_clipboard_read_result_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_data` / `_free` |
| `readData` | `ntk_clipboard_read_data_async` と `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot` と `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async` と `ntk_clipboard_snapshot_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_matching_count` / `_matching_at` / `_free` |
| `accessBehavior` | `ntk_clipboard_get_access_behavior_async` |
| `detectPatterns(_:scope:requestBox:)` | `ntk_clipboard_detect_patterns_async` と `NTK_CLIPBOARD_PATTERN_*` のビット |
| `detectValues(_:scope:requestBox:)` と `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async` と JSON オブジェクト |
| `detectMetadata(scope:requestBox:)` と `ClipboardDetectedMetadata` | `ntk_clipboard_detect_metadata_async`（`NTK_CLIPBOARD_METADATA_*` のビットとコンテンツの型） |
| `RequestBox` / `cancelLoad(_:)` | `out_request_id` に書き込まれるリクエスト ID / `ntk_clipboard_cancel_detection` |
| `changes.add` / `changes.remove` と `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener_async` / `ntk_clipboard_listener_remove` と `ntk_clipboard_change_scope_kind` / `_scope_name` / `ntk_clipboard_change_count` / `ntk_clipboard_change_free` |
| `startObserving` / `stopObserving` | なし（変更リスナーを使います） |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteButton` | なし |
| `MacClipboardManager(limits:)` | なし（`shared` の既定値です） |
| `ClipboardError.errorCode` | `ntk_clipboard_error`（上の表） |

---

## Windows

Win32 のクリップボードと WinRT のクリップボード履歴です。Windows 11 以降が必要です。Windows ライブラリは、1 つの実装を 2 つの公開 API から提供します。サンプルアプリは C++ API を使用しています。

| API | 名前 | ヘッダー | NuGet パッケージ |
|---|---|---|---|
| C++ API | `NativeToolkit::Clipboard` | `<NativeToolkit/Clipboard.h>` | `NativeToolkit` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `NativeToolkit.CApi` |

- 対応範囲: テキスト・HTML・ファイル・画像・独自形式のコピーと貼り付け、複数形式の同時書き込み、内容の検査、変更の監視、遅延レンダリング、クリップボード履歴です。

この節のスクリーンショットは `WindowsLibraryExample` のものです。サンプルのクリップボード画面は、以下の節と同じ順序で操作を並べています。

<p align="center">
    <img src="images/windows/clipboard/Example_WindowsClipboardManager.png" alt="Example_WindowsClipboardManager" width="800" />
</p>

---

### セットアップ

```cpp
#include <NativeToolkit/Clipboard.h>

namespace Clipboard = NativeToolkit::Clipboard;
```

#### オーナー STA スレッド

`Clipboard::Session::Create` を呼んだスレッドがセッションの所有者になり、次の 2 つの責任を負います。

1. セッションが生きている間、メッセージループを回し続けること。実行時には確認できないため、エラーではなく呼び出し側との約束です。
2. すでに STA（シングルスレッドアパートメント）であること（`CoInitializeEx` に `COINIT_APARTMENTTHREADED`、または `winrt::init_apartment(winrt::apartment_type::single_threaded)`）。こちらは**確認します**。MTA や未初期化のスレッドでは `ErrorCode::WrongApartment` になり、セッションは作られません。

アパートメントの初期化・解除はツールキットでは行いません。ホスト側のものです。

クリップボードはプロセスに 1 つなので、2 回目の `Create` は失敗します。所有スレッドからなら `ErrorCode::NotSupported`、ほかのスレッドからなら `ErrorCode::WrongThread` です。

プロセス全体の状態を触る操作は所有スレッド専用で、ほかのスレッドからは `ErrorCode::WrongThread` になります: `SetHistoryHandlers`、`Close`、`ReserveDeferred`、`RecoverDeferredState` です。ハンドラーはすべて所有スレッドで呼ばれます。

ハンドラーの中でセッションを破棄しないでください。`Close` と `SetHistoryHandlers` も呼べません。渡すハンドラーでセッションを捕捉するのも循環になるため避けてください。

#### 同期と非同期の操作

| 形式 | 結果 | 対象 |
|---|---|---|
| 同期 | 戻る前に `Clipboard::Result<T>` | コピー・貼り付け・検査のすべて |
| 非同期リクエスト | `Clipboard::Result<RequestId>`。ハンドラーはちょうど 1 回 | 履歴の 5 つの操作 |

受け付けられたリクエストは `RequestId` を返し、そのハンドラーは所有スレッドでちょうど 1 回呼ばれます。受け付けられなかった場合は失敗が返り、ハンドラーは呼ばれません。

値には型が付きます。読み取りは `std::wstring` や `std::vector<std::byte>` をそのまま返すので、サイズを問い合わせる呼び出しもバッファの管理もありません。

#### 書き込みオプション

コピー系の操作はすべて `Clipboard::WriteOptions` を受け取ります。Windows が内容をどこまで広げてよいかを指定します。どちらの項目も既定は許可です。

| 項目 | 効果 |
|---|---|
| 何も設定しない | 制限しません |
| `excludeFromHistory` | クリップボード履歴（Win+V）に残しません |
| `excludeFromRoaming` | 他の端末へ同期しません |
| 両方 | C ABI が SENSITIVE と呼ぶ状態です |

これらは履歴と同期にのみ効きます。いずれを指定して書き込んだ内容も、Ctrl+V では通常どおり貼り付けられます。マーカーの設定はベストエフォートではありません。失敗した場合は書き込み全体が巻き戻ります。

---

### 初期化 / ライフサイクル

#### セッションの作成

```cpp
#include <optional>

// ムーブ専用で、作成した画面より長く生きます。
std::optional<Clipboard::Session> g_session;

void OnClipboardChanged()
{
    // このセッション以外がクリップボードに書き込みました。
    // 所有スレッドで呼ばれ、原因となった呼び出しの中では呼ばれません。
}

Clipboard::SessionOptions options;
// 空のままにすると、リスナーの登録自体を行いません。
options.onClipboardChanged = &OnClipboardChanged;

auto created = Clipboard::Session::Create(options);
if (created.has_value())
{
    g_session.emplace(std::move(created).value());
}
else
{
    // WrongApartment: 呼び出したスレッドが初期化済みの STA ではありません。
    const Clipboard::ErrorCode code = created.error().code;
}
```

#### 履歴イベントのハンドラー

所有スレッド専用です。既定構築した `HistoryHandlers` を渡すと、すべての登録が解除されます。`onHistoryChanged` は項目が追加されたときに呼ばれます。削除やクリアでは呼ばれません。

```cpp
Clipboard::HistoryHandlers handlers;
handlers.onHistoryChanged = &OnHistoryChanged;                  // void()
handlers.onHistoryEnabledChanged = &OnHistoryEnabledChanged;    // void(bool)
handlers.onRoamingEnabledChanged = &OnRoamingEnabledChanged;    // void(bool)

const auto result = g_session->SetHistoryHandlers(std::move(handlers));
// 失敗した場合は、以前のハンドラーがそのまま残ります。
```

#### 終了処理

所有スレッド専用です。閉じるのは呼び出し側の責任です。`Close` は終えられなかった理由を返すので、受け取った側でやり直してください。`WrongThread` 以外の失敗では、セッションは開いたままで、後の試行で解消することがあります。所有スレッドのメッセージループから（たとえば毎フレーム）、成功するまで `Close` を呼んでください。

処理中のリクエストは取り消され、その完了は `Close` の中で届きます。取り消された履歴のリクエストが始めていた処理は、取り消しでは止まりません。その WinRT の処理が終わるまで `Close` は `Busy` を返し、処理は所有スレッドがメッセージを処理している間にしか終わりません。メッセージを処理せずにやり直し続けると、`Busy` のままです。

```cpp
const auto closed = g_session->Close();
if (closed.has_value())
{
    g_session.reset();
}
else
{
    // まだ閉じていません: Busy（履歴のリクエストの WinRT の処理か、別スレッドの
    // 読み書きが残っている）、Canceled、PartialState、MonitorRegisterFailed。
    // メッセージの処理を続け、もう一度 Close を呼びます。
}
```

閉じることに成功しないまま破棄すると、セッションは**放棄**されます。ウィンドウ・リスナー・処理中のリクエストはプロセス終了まで残り、以後 `Create` は失敗し続け、元に戻す方法はありません。

#### 破棄可能かの確認

2 回の `Close` の間で、始まった終了処理に待つものが残っていないかを答えます。まだ閉じ始めていない開いたセッションは false、閉じたセッションは true を返します。そのため、最初に `Close` を呼ぶかどうかの判断には使えません。

```cpp
const bool canClose = !g_session.has_value() || g_session->CanClose();
```

---

### コピー

#### プレーンテキストのコピー

```cpp
const auto result = g_session->CopyText(L"Hello from native-toolkit", Clipboard::WriteOptions{});
```

#### 空文字列のコピー

空文字列は正しい値であり、エラーではありません。

```cpp
const auto result = g_session->CopyText(L"", Clipboard::WriteOptions{});
```

#### HTML のコピー

CF_HTML のヘッダーはライブラリの中で組み立てます。2 番目の引数は、同時に書き込むプレーンテキストの代替です。

```cpp
const auto result = g_session->CopyHtml(
    L"<b>Hello</b> from native-toolkit",   // HTML の断片
    L"Hello from native-toolkit",          // プレーンテキストの代替
    Clipboard::WriteOptions{});
```

#### ファイルのコピー

各パスはフルパスで、一覧を空にはできません。

```cpp
const std::vector<std::wstring> paths{ firstFilePath, secondFilePath };
const auto result = g_session->CopyFiles(paths, Clipboard::WriteOptions{});
```

#### 画像のコピー

バイト列はパックされた DIB（`BITMAPINFOHEADER`、あればカラーテーブル、画素）です。ヘッダーはライブラリが検査します。

```cpp
const std::vector<std::byte> dib = BuildSampleDib();  // 8x8、32bpp、BI_RGB
const auto result = g_session->CopyDib(dib, Clipboard::WriteOptions{});
```

#### 独自形式のコピー

標準の形式名でない場合は、Windows に登録されます。

```cpp
const std::vector<std::byte> blob = ToBytes("native-toolkit-sample-payload");
const auto result = g_session->CopyCustom(L"NativeToolkitSample", blob, Clipboard::WriteOptions{});
```

#### 複数形式の同時コピー

1 回の書き込みで複数の形式を配置します。1 項目はテキスト・HTML・バイト列のいずれかで、混ざることはありません。配置の順序は受け取るアプリから見える情報なので、いちばん豊かな形式を先頭に置きます。

```cpp
const std::vector<Clipboard::FormatPayload> items{
    Clipboard::HtmlPayload{ L"HTML Format", L"<b>Hello</b> from native-toolkit" },
    Clipboard::TextPayload{ L"CF_UNICODETEXT", L"Hello from native-toolkit" },
    Clipboard::BytesPayload{ L"CF_DIB", BuildSampleDib() },
};
const auto result = g_session->CopyMultiple(items, Clipboard::WriteOptions{});
```

形式名が重複している場合や、形式に合わない値を入れた項目がある場合は `ErrorCode::InvalidParameter` になり、何も書き込まれません。

---

### 書き込みオプション

```cpp
// 両方の除外を同時に指定します。C ABI が SENSITIVE と呼ぶ状態です。
const Clipboard::WriteOptions sensitive{ true, true };
const auto result = g_session->CopyText(L"Sensitive sample value", sensitive);

// 片方ずつ指定することもできます。
const Clipboard::WriteOptions excludeHistory{ true, false };
const Clipboard::WriteOptions excludeRoaming{ false, true };
```

---

### 貼り付け

#### プレーンテキストの貼り付け

```cpp
const auto text = g_session->PasteText();
if (text.has_value())
{
    const std::wstring& value = text.value();
}
else if (text.error().code == Clipboard::ErrorCode::FormatUnavailable)
{
    // クリップボードにテキストがありません。
}
```

#### HTML の貼り付け

CF_HTML のヘッダーを取り除いた断片を返します。

```cpp
const auto html = g_session->PasteHtml();
```

#### ファイルの貼り付け

```cpp
const auto files = g_session->PasteFiles();
if (files.has_value())
{
    for (const std::wstring& path : files.value())
    {
        // 受け取ったファイル 1 件です。
    }
}
```

#### 画像の貼り付け

クリップボードにあるパックされた DIB をそのまま返します。

```cpp
const auto pasted = g_session->PasteDib();
if (pasted.has_value())
{
    const std::vector<std::byte>& dib = pasted.value();
}
```

#### 独自形式の貼り付け

```cpp
const auto pasted = g_session->PasteCustom(L"NativeToolkitSample");
```

---

### 検査 / クリア

#### 形式の有無

```cpp
const auto present = g_session->HasFormat(L"CF_UNICODETEXT");
const bool yes = present.has_value() && present.value();
```

#### 形式一覧の取得

いまクリップボードにある形式を名前で返します。

```cpp
const auto formats = g_session->GetFormats();
```

#### 優先形式の取得

Windows が最初に渡す形式です。空文字列は候補が無いことを意味します。

```cpp
const auto name = g_session->GetPreferredFormat();
```

#### クリップボードのクリア

```cpp
const auto result = g_session->Clear();
```

---

### 遅延レンダリング

バイト列を用意せずに形式だけを提示し、他のアプリが貼り付けたときに初めてプロバイダーへ要求します。

#### 形式の予約

所有スレッド専用です。プロバイダーは所有スレッドで、データを集めるメッセージの中から呼ばれます。そのため 3 つの厳しい制限があります。クリップボードの操作を一切呼べないこと、ブロックしないこと、セッションを捕捉しないことです。

```cpp
Clipboard::Result<std::vector<std::byte>> RenderDeferredFormat(std::wstring_view formatName)
{
    const auto it = g_deferredPayloads.find(std::wstring(formatName));
    if (it == g_deferredPayloads.end())
    {
        return NativeToolkit::Unexpected{ Clipboard::Error{ Clipboard::ErrorCode::FormatUnavailable } };
    }
    return it->second;   // 形式を提示した時点で確定させたバイト列です。
}

const std::vector<std::wstring> formats{ L"HTML Format", L"CF_UNICODETEXT" };
const auto result = g_session->ReserveDeferred(formats, &RenderDeferredFormat);
```

失敗を返したり例外を投げたりすると、その形式は空として渡ります。その時点で相手のアプリは貼り付けの途中で、報告できる相手がいないためです。どちらもログには残ります。

#### 部分状態からの復旧

所有スレッド専用です。`ErrorCode::PartialState` の後に、中途半端に残った予約を片付けます。

```cpp
const auto result = g_session->RecoverDeferredState();
```

---

### 履歴

履歴の 5 つの操作は非同期です。`RequestId` を返し、ハンドラーを所有スレッドでちょうど 1 回呼びます。`ErrorCode::HistoryDisabled` は、Windows の設定で履歴が無効になっていることを意味します。

#### 履歴の利用可否

```cpp
const auto accepted = g_session->GetHistoryAvailability(
    [](Clipboard::RequestId id, Clipboard::Result<Clipboard::HistoryAvailability> result)
    {
        if (result.has_value())
        {
            const bool historyEnabled = result.value().historyEnabled;
            const bool roamingEnabled = result.value().roamingEnabled;
        }
    });
```

#### 履歴一覧の取得

```cpp
const auto accepted = g_session->GetHistory(
    [](Clipboard::RequestId id, Clipboard::Result<std::vector<Clipboard::HistoryItem>> result)
    {
        if (!result.has_value()) return;
        for (const Clipboard::HistoryItem& item : result.value())
        {
            const std::wstring& id = item.id;                    // 復元・削除に使います
            const std::optional<std::wstring>& text = item.text;  // テキストを持たない項目では空です
            const std::vector<std::wstring>& types = item.contentTypes;
            const int64_t ticks = item.timestampTicks;
        }
    });
```

#### 履歴項目の復元

項目をクリップボードに戻します。id は `GetHistory` で得たものです。

完了が成功であることは、シェルが要求を受け付けたという意味で、クリップボードがその項目になったことまでは保証しません。置き換える対象の内容が `excludeFromHistory`（`sensitive` はこれを含みます）で書かれていた場合、Windows は成功を返したままクリップボードを変えず、断ったことを示す状態も返しません。確実にする必要がある場合は、クリップボードを読み戻すか、呼び出しの前後で `GetClipboardSequenceNumber` を比べてください。

```cpp
const auto accepted = g_session->RestoreHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### 履歴項目の削除

`ErrorCode::ItemDeleted` は、その項目がすでに無いことを意味します。

```cpp
const auto accepted = g_session->DeleteHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### 未固定履歴のクリア

利用者が固定していない項目をすべて削除します。

```cpp
const auto accepted = g_session->ClearUnpinnedHistory(
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### リクエストのキャンセル

完了していないリクエストを取り消します。ハンドラーは `ErrorCode::Canceled` で 1 回呼ばれます。

```cpp
if (accepted.has_value())
{
    const auto result = g_session->CancelRequest(accepted.value());
}
```

---

### エラー処理

同期の操作は戻り値の `Result` で、非同期のリクエストはハンドラーが受け取る `Result` で報告します。`Clipboard::Error` は区分と OS の生の値 `systemCode` を持ちます。

```cpp
const auto result = g_session->CopyText(text, Clipboard::WriteOptions{});
if (!result.has_value())
{
    const Clipboard::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

`Clipboard::ErrorCode`（`NativeToolkit::ClipboardError`）です。同じ数値が C ABI の `NTK_CLIPBOARD_ERROR_*` になります。

| コード | 名前 | 発生する場面 |
|---|---|---|
| 0 | `None` | 成功 |
| 1 | `InvalidParameter` | 引数が不正、ファイル一覧が空、複数形式の項目が重複または不一致、`CF_BITMAP` |
| 2 | `NotInitialized` | `Create` の前、または `Close` の後に使用しました |
| 3 | `Busy` | クリップボードを開けなかったか、`Close` の処理がまだ残っています（履歴のリクエストの WinRT の処理か、別スレッドの読み書き） |
| 4 | `Empty` | 形式はありますがデータが空です |
| 5 | `FormatUnavailable` | 要求した形式がクリップボードにありません |
| 6 | `InvalidData` | 構造の検査に失敗しました（壊れた DIB など） |
| 7 | `BufferTooSmall` | 予約済みで返りません。1.x の C ABI で呼び出し側のバッファが小さかった場合の値です |
| 8 | `OutOfMemory` | 確保に失敗しました |
| 9 | `AccessDenied` | システムが操作を拒否しました |
| 10 | `HistoryDisabled` | Windows の設定でクリップボード履歴が無効です |
| 11 | `ItemDeleted` | その履歴項目はすでにありません |
| 12 | `MonitorRegisterFailed` | リスナーやイベントトークンを登録・解除できませんでした |
| 13 | `PartialState` | 配置に失敗し、巻き戻しにも失敗しました。`RecoverDeferredState` を呼んでください |
| 14 | `WrongThread` | 所有スレッド専用の操作を別スレッドから呼びました |
| 15 | `Canceled` | 取り消された、または `Close` により打ち切られました |
| 16 | `NotSupported` | Windows に対応する機能が無い、または 2 つ目のセッションです |
| 17 | `NotForeground` | このプロセスが前面にありません。コールバックで報告されます |
| 18 | `WrongApartment` | 呼び出したスレッドが STA ではありません |
| 19 | `Unknown` | それ以外 |

### C ABI

- C から、そして C の DLL を呼べる言語から同じクリップボードを使うための API です。
- セッションはハンドルです。メッセージループを回す STA スレッドで `ntk_clipboard_session_create` を呼び、同じスレッドで `ntk_clipboard_session_close` を呼んでから `ntk_clipboard_session_free` します。
- `ntk_clipboard_reserve_deferred` は `user_data` と `release` を受け取ります。`release` は呼び出しの結果にかかわらず必ず 1 回呼ばれます。バインディングが確保したものは、ここで解放します。セッションのオプションと履歴のハンドラーは `user_data` だけを持ち、セッションと同じだけ生きます。
- 読み取りはハンドルで返ります。`ntk_string`、`ntk_bytes`、`ntk_string_list` があり、それぞれ対応する `_free` で解放します。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。
- 書き込みのフラグは `NTK_CLIPBOARD_WRITE_DEFAULT`、`_EXCLUDE_HISTORY`、`_EXCLUDE_ROAMING`、`_SENSITIVE`（両方の除外）です。

#### セッション・リスナー・終了

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* 所有スレッドで呼ばれ、原因となった呼び出しの中では呼ばれません。
       このセッション自身の書き込みは通知されません。 */
    (void)user_data;
}

static void NTK_CALL on_history_changed(void* user_data)         { (void)user_data; }
static void NTK_CALL on_history_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }
static void NTK_CALL on_roaming_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }

/* 呼び出すスレッドは STA で、メッセージループを回している必要があります。 */
ntk_clipboard_session_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_clipboard_changed = &on_clipboard_changed;   /* NULL ならリスナー無し */
options.user_data = NULL;

ntk_clipboard_session* session = NULL;
ntk_clipboard_error error = ntk_clipboard_session_create(&options, &session);
if (error != NTK_CLIPBOARD_ERROR_NONE) {
    return;   /* STA でないスレッドなら WRONG_APARTMENT です */
}

/* 履歴のイベントです。所有スレッド専用で、0 で埋めた構造体を渡すと
   3 つとも登録を解除します。 */
ntk_clipboard_history_handlers handlers;
memset(&handlers, 0, sizeof(handlers));
handlers.struct_size = (uint32_t)sizeof(handlers);
handlers.on_history_changed = &on_history_changed;
handlers.on_history_enabled_changed = &on_history_enabled;
handlers.on_roaming_enabled_changed = &on_roaming_enabled;
handlers.user_data = NULL;
error = ntk_clipboard_set_history_handlers(session, &handlers);

/* 閉じるのは呼び出し側の責任で、失敗することがあります。所有スレッドの
   メッセージループから（たとえば毎フレーム）、成功するまで close を呼びます。
   WRONG_THREAD 以外の失敗では開いたままで、後で解消することがあります。 */
error = ntk_clipboard_session_close(session);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_session_free(session);
    session = NULL;
} else if (error != NTK_CLIPBOARD_ERROR_WRONG_THREAD) {
    /* まだ閉じていません（履歴のリクエストの WinRT の処理か、別スレッドの
       読み書きが残っていれば BUSY）。メッセージを処理してから close を呼び直します。
       can_close は、待つものが残っているかを答えます。 */
    int32_t nothing_left = ntk_clipboard_session_can_close(session);
    (void)nothing_left;
}
```

#### 書き込み

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* テキストです。空文字列も正しい値です。 */
ntk_clipboard_error error =
    ntk_clipboard_copy_text(session, "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* SENSITIVE: 履歴に残さず、他の端末にも同期しません。 */
error = ntk_clipboard_copy_text(session, "Sensitive sample value", NTK_CLIPBOARD_WRITE_SENSITIVE);

/* HTML です。CF_HTML のヘッダーはライブラリの中で組み立てます。2 番目の
   文字列は、同時に書き込むプレーンテキストの代替です。 */
error = ntk_clipboard_copy_html(session, "<b>Hello</b> from native-toolkit",
                                "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* ファイルです。各パスはフルパスで、一覧を空にはできません。 */
const char* paths[2];
paths[0] = "C:\\temp\\native-toolkit-1.txt";
paths[1] = "C:\\temp\\native-toolkit-2.txt";
error = ntk_clipboard_copy_files(session, paths, 2, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 画像です。パックされた DIB で、ヘッダーは検査されます。 */
error = ntk_clipboard_copy_dib(session, dib_bytes, dib_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 独自形式です。標準の名前でなければ Windows に登録されます。 */
error = ntk_clipboard_copy_custom(session, "NativeToolkitSample",
                                  payload_bytes, payload_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 1 回の書き込みで複数の形式を置きます。一覧を組んでからコピーします。
   配置の順序は受け取るアプリから見えるので、豊かな形式を先頭にします。 */
ntk_clipboard_items* items = NULL;
if (ntk_clipboard_items_create(&items) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_items_add_html(items, "HTML Format", "<b>Hello</b> from native-toolkit");
    ntk_clipboard_items_add_text(items, "CF_UNICODETEXT", "Hello from native-toolkit");
    ntk_clipboard_items_add_bytes(items, "CF_DIB", dib_bytes, dib_size);
    error = ntk_clipboard_copy_multiple(session, items, NTK_CLIPBOARD_WRITE_DEFAULT);
    ntk_clipboard_items_free(items);
}

/* クリップボードを空にします。 */
error = ntk_clipboard_clear(session);
```

#### 読み取りと検査

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* テキストと HTML は ntk_string で返ります。 */
ntk_string* text = NULL;
ntk_clipboard_error error = ntk_clipboard_paste_text(session, &text);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* utf8 = ntk_string_data(text);   /* ntk_string_free までは有効 */
    size_t size = ntk_string_size(text);
    (void)utf8; (void)size;
    ntk_string_free(text);
} else if (error == NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE) {
    /* クリップボードにテキストがありません。 */
}

ntk_string* html = NULL;
if (ntk_clipboard_paste_html(session, &html) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_free(html);   /* CF_HTML のヘッダーを取り除いた断片です */
}

/* ファイルは一覧で返ります。 */
ntk_string_list* files = NULL;
if (ntk_clipboard_paste_files(session, &files) == NTK_CLIPBOARD_ERROR_NONE) {
    size_t count = ntk_string_list_count(files);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* path = ntk_string_list_at(files, i, NULL);
        (void)path;
    }
    ntk_string_list_free(files);
}

/* 画像と独自形式はバイト列で返ります。 */
ntk_bytes* dib = NULL;
if (ntk_clipboard_paste_dib(session, &dib) == NTK_CLIPBOARD_ERROR_NONE) {
    const uint8_t* data = ntk_bytes_data(dib);
    size_t size = ntk_bytes_size(dib);
    (void)data; (void)size;
    ntk_bytes_free(dib);
}

ntk_bytes* custom = NULL;
if (ntk_clipboard_paste_custom(session, "NativeToolkitSample", &custom) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_bytes_free(custom);
}

/* クリップボードの中身の検査です。特定の形式の有無、形式の一覧、優先形式。 */
int32_t present = 0;
error = ntk_clipboard_has_format(session, "CF_UNICODETEXT", &present);

ntk_string_list* formats = NULL;
if (ntk_clipboard_get_formats(session, &formats) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_list_free(formats);
}

ntk_string* preferred = NULL;
if (ntk_clipboard_get_preferred_format(session, &preferred) == NTK_CLIPBOARD_ERROR_NONE) {
    /* 空文字列は候補が無いことを意味します。 */
    ntk_string_free(preferred);
}
```

#### 遅延レンダリング

所有スレッド専用です。プロバイダーは所有スレッドで、データを集めるメッセージの中から呼ばれます。クリップボードの関数を一切呼べず、ブロックもできません。バイト列は `ntk_clipboard_render_target_set` で 1 回だけ渡します。

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static ntk_clipboard_error NTK_CALL render(void* user_data, const char* format_name,
                                           ntk_clipboard_render_target* target)
{
    const uint8_t* bytes = NULL;
    size_t size = 0;
    if (!lookup_payload(user_data, format_name, &bytes, &size)) {
        return NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE;   /* 空として渡ります */
    }
    return ntk_clipboard_render_target_set(target, bytes, size);
}

static void NTK_CALL release_payloads(void* user_data)
{
    /* ちょうど 1 回呼ばれます。予約が終わったとき（次の予約、書き込み、
       クリア、他のプログラムがクリップボードを空にしたとき、復旧、close の
       成功、free）と、呼び出しが失敗したときは戻る前に呼ばれます。 */
    (void)user_data;
}

const char* formats[2];
formats[0] = "HTML Format";
formats[1] = "CF_UNICODETEXT";

ntk_clipboard_error error =
    ntk_clipboard_reserve_deferred(session, formats, 2, &render, payloads, &release_payloads);

/* PARTIAL_STATE の後は、失敗した予約が残したものを片付けます。 */
if (error == NTK_CLIPBOARD_ERROR_PARTIAL_STATE) {
    error = ntk_clipboard_recover_deferred_state(session);
}
```

#### クリップボード履歴

5 つとも非同期です。呼び出しはリクエストが受け付けられたかどうかを返し、完了はあとから所有スレッドでちょうど 1 回届きます。開始した呼び出しの中では呼ばれません。`NTK_CLIPBOARD_ERROR_HISTORY_DISABLED` は、利用者が履歴を無効にしていることを意味します。

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_availability(void* user_data, uint32_t request_id,
                                     ntk_clipboard_error error, uint32_t system_code,
                                     int32_t history_enabled, int32_t roaming_enabled)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        (void)history_enabled; (void)roaming_enabled;
    }
}

static void NTK_CALL on_history(void* user_data, uint32_t request_id,
                                ntk_clipboard_error error, uint32_t system_code,
                                const ntk_clipboard_history* history)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;   /* 失敗のときは history が NULL です */
    }
    /* この呼び出しの間だけ有効です。 */
    size_t count = ntk_clipboard_history_count(history);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* id = ntk_clipboard_history_item_id(history, i, NULL);
        const char* text = ntk_clipboard_history_item_text(history, i, NULL);  /* 持たない項目では NULL */
        int64_t when = ntk_clipboard_history_item_timestamp_unix_ms(history, i);
        size_t types = ntk_clipboard_history_item_content_type_count(history, i);
        size_t t;
        for (t = 0; t < types; ++t) {
            const char* type = ntk_clipboard_history_item_content_type_at(history, i, t, NULL);
            (void)type;
        }
        (void)id; (void)text; (void)when;
    }
}

static void NTK_CALL on_done(void* user_data, uint32_t request_id,
                             ntk_clipboard_error error, uint32_t system_code)
{
    /* 取り消されたか close で打ち切られたときは CANCELED です。 */
    (void)user_data; (void)request_id; (void)error; (void)system_code;
}

uint32_t request = 0;
ntk_clipboard_error error =
    ntk_clipboard_get_history_availability(session, &on_availability, NULL, &request);

error = ntk_clipboard_get_history(session, &on_history, NULL, &request);

/* item_id は ntk_clipboard_history_item_id の値を、コールバックの中で複写して
   持っておいたものです。 */
error = ntk_clipboard_restore_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_delete_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_clear_unpinned_history(session, &on_done, NULL, &request);

/* 完了していないリクエストを取り消します。完了は CANCELED で 1 回呼ばれます。 */
error = ntk_clipboard_cancel_request(session, request);
```

| C++ API | C ABI |
|---|---|
| `Session::Create` | `ntk_clipboard_session_create` |
| `Session::Close` / デストラクター | `ntk_clipboard_session_close` / `ntk_clipboard_session_free` |
| `Session::CanClose` | `ntk_clipboard_session_can_close` |
| `Session::SetHistoryHandlers` | `ntk_clipboard_set_history_handlers` |
| `CopyText` / `CopyHtml` / `CopyFiles` / `CopyDib` / `CopyCustom` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_files` / `_copy_dib` / `_copy_custom` |
| `CopyMultiple` と `FormatPayload` | `ntk_clipboard_items_create` と `_add_text` / `_add_html` / `_add_bytes`、そして `ntk_clipboard_copy_multiple` |
| `PasteText` / `PasteHtml` / `PasteFiles` / `PasteDib` / `PasteCustom` | `ntk_clipboard_paste_text` / `_paste_html` / `_paste_files` / `_paste_dib` / `_paste_custom` |
| `HasFormat` / `GetFormats` / `GetPreferredFormat` / `Clear` | `ntk_clipboard_has_format` / `_get_formats` / `_get_preferred_format` / `_clear` |
| `ReserveDeferred` / `RecoverDeferredState` | `ntk_clipboard_reserve_deferred`（`ntk_clipboard_render_target_set` と組で） / `_recover_deferred_state` |
| `GetHistory` / `RestoreHistoryItem` / `DeleteHistoryItem` / `ClearUnpinnedHistory` / `GetHistoryAvailability` | `ntk_clipboard_get_history` / `_restore_history_item` / `_delete_history_item` / `_clear_unpinned_history` / `_get_history_availability` |
| `HistoryItem` | `ntk_clipboard_history_count` / `_item_id` / `_item_text` / `_item_content_type_at` / `_item_timestamp_unix_ms` |
| `CancelRequest` | `ntk_clipboard_cancel_request` |
| `WriteOptions` | `flags` 引数: `NTK_CLIPBOARD_WRITE_DEFAULT` / `_EXCLUDE_HISTORY` / `_EXCLUDE_ROAMING` / `_SENSITIVE` |
