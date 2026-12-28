# Android コーディングルール

## モジュール配置（必須）

共通ルール `./common.md` の「層とモジュールの対応」「サンプルアプリの依存方向」を Android に適用した具体マッピング。

| モジュール | 置くもの | 置いてはいけないもの |
|---|---|---|
| `android/android_library` | Domain / Application / Data / Presentation / **Manager**。system Delegate・Listener の所有クラス | C ABI の型の変換・寿命の管理、特定の利用者（Unity など）向けの JSON 変換 |
| `android/android_library_capi` | **C ABI の受け口のみ**（`capi.jni` の `*Bridge`、C の関数、帳簿、前面の判定、例外の捕捉。C ABI の設計書 第 1 部 2 章「C ABI は Kotlin の API の薄い包み」） | 機能のロジック、system Delegate・Listener の所有。Kotlin の利用者にも必要な機能 |
| `android/AndroidLibraryExample` | ネイティブサンプル。`implementation(project(":android_library"))` のみ | `android_library_capi` への依存（C ABI は `android_library_capi_test` と smoke で確かめる） |

Unity 向けの Android の Bridge（`unity_android_plugin`）は 2.0.0 で無くなった。Unity は Windows と同じく C ABI（`android_library_capi`）を P/Invoke で呼ぶ。

**C ABI の受け口は Manager 層ではない。** Manager 層（`Android*Manager`）は `android_library` の機能のパッケージの直下に置く（`common.md` の「Manager の置き場所」）。C ABI の受け口は Manager を呼ぶだけで、Manager 層のものや、system Listener など Manager から使う部品を `android_library_capi` に置いてはならない。それらは `android_library` の `presentation/` などに配置する。

**具体例:** Clipboard の変更監視 `ClipboardChangeMonitor`（`ClipboardManager.OnPrimaryClipChangedListener` を所有）は `android/android_library/src/main/java/com/jonghyunkim/nativetoolkit/clipboard/presentation/` に置き、C ABI の受け口（`ClipboardBridge`）は `AndroidClipboardManager` を呼ぶだけにする。

**実装前チェック:** 追加するクラスを `android_library_capi` に置こうとしたら、「Kotlin の利用者（`AndroidLibraryExample`）からこの機能を使う必要があるか」を必ず自問する。必要なら `android_library` へ置く。

### Manager（`android_library`）

ほかの OS（`Ios*Manager`、`Mac*Manager`、`Windows*Manager`）とそろえ、機能ごとの入口 `AndroidClipboardManager`、`AndroidDialogManager`、`AndroidNotificationManager`、`AndroidShareManager` を `android_library` に置く（`artifact/topics/android-c-abi/designs/2026-10-04-android-c-abi-kotlin-api-design.md` 6.3）。

- 置き場所は機能のパッケージの直下（`<機能>/Android*Manager.kt`、パッケージ `com.jonghyunkim.nativetoolkit.<機能>`）。`presentation/` などの層のパッケージには入れない（`common.md` の「Manager の置き場所」）
- 入口だけの薄い層にする。UseCase と、イベント・監視の持ち主に委ね、ロジックを持たない
- `class Android*Manager internal constructor(依存)` と `companion object { @JvmStatic fun getInstance(context: Context) }`。持つのは Application の Context だけ（Activity を持ち続けない）
- テストは internal の constructor で UseCase と port を差し替える
- C ABI の受け口は、機能ごとにこの Manager を呼ぶ。C 特有の処理（文字列の変換、ハンドル、`release`）は受け口に残す
- 1.x の入口（`ClipboardUseCases(context)`、`ShareUseCases(context)`、`NotificationUseCases(context)`、`AndroidDialogFragment`、`ProgressForegroundNotifications`、`ClipboardChangeMonitor`）は 3.0.0 で非推奨にした。新しく使わない。Manager と presentation は、内部の組（`ClipboardOperations`・`ShareOperations`・`NotificationOperations`）と、data の組み立ての根（`NotificationUseCasesFactory`）を使う

### 公開の範囲

`android_library` と `android_library_capi` は `explicitApi()` で組む。`public` と書いたものだけが公開の API になり、書き忘れは組めない。

| 付けるもの | 対象 |
|---|---|
| `public` | Manager と、その引数・戻り値・エラー・イベントの型。アプリが直接使うものだけ |
| `internal` | port、`*RepositoryImpl`、UseCase の constructor、内部の組、サービスと受け手。迷ったらこちら（後から公開にはできるが、公開をやめるには major の版が要る） |
| `public` と `@InternalNativeToolkitApi` | `android_library_capi` も使う内部の部品。外のコードが使うと組めない（`scripts/android/run_android_capi_smoke.sh` の `kotlin refused` が確かめる） |

- マニフェストに書くサービスと受け手は、`internal` にしてもクラスの名前を変えない。予約済みの通知と、入っているアプリのマニフェストが名前を持っている
- application 層に新しく Android の型を持ち込まない。残っている例外は通知の 3 つだけ: `AndroidNotificationCommand` の `Intent`・`Bitmap`（公開の引数なので変えない）、前面のサービスの port と UseCase の `Service`・`Notification`、非推奨の `NotificationUseCases.isScheduled` の `Context`

**UseCase を置かない口の条件:** `common.md` の「Manager は必ず UseCase 経由で Data 層にアクセスする」は、Data 層に届く操作の規則である。次の口は Data 層に届かないので UseCase を置かない。

1. presentation の Delegate の持ち主への受け手の登録・解除と、監視の開始・停止
2. presentation の PendingIntent の要求の factory
3. Context の資源の即時の問い合わせ（リソース名の解決など）
4. 状態を持たない純粋な関数（エラーの分類など）
5. ライブラリの初期化

---

## ログ（NtkLog.d）

全メソッドの先頭1行目に、全パラメータを含む `NtkLog.d` を必ず入れる（秘密の値は下の「秘密の値を伏せる」の例外）。

- 普段は出ない。`adb shell setprop log.tag.NativeToolkit DEBUG` の後だけ出る（C++ の `NTK_LOGD` も同じ）。出ないときは文字列も作らないので、`{ }` の中に書く
- `Log.d` を直に書かない。書くと自己テスト `scripts/android/tests/test_debug_log.py` が落ちる

**フォーマット:**

```kotlin
NtkLog.d(TAG) { "[methodName] param1: $param1, param2: $param2" }
```

エラーは `Log.e`、警告は `Log.w` を使ってログ出力する。どちらもいつも出る。

```kotlin
Log.e(TAG, "[methodName] param1: $param1, param2: $param2")
```

**対象:**

- `override fun`
- `operator fun invoke`
- public / internal 関数
- `BroadcastReceiver.onReceive`
- ローカル `fun`（通知機能コード内）

**除外:**

- data class / enum / interface 宣言
- private utility extension 関数（`JSONObject` 拡張等の軽量ヘルパー）
- 純粋 UI ユーティリティ（`AlwaysVisibleLazyColumnScrollbar` 等）
- 既にログがある箇所（重複追加しない）

**秘密の値を伏せる（例外）:**

伏せる値と考え方は `common.md` の「ログに出さない値」に従う。Android での書き方:

| 項目 | 規則 |
|---|---|
| 書き方 | `LogRedaction.redact(value)` で `<redacted, length=N>`（`null` は `null`）にするか、長さ・件数・種類だけを出す。まとまった型は `logSafeDescription()`（`AndroidNotificationCommand`、`ShareContent`、`SharePreviewOptions`、`ClipContent`）を使う。既存の公開の型の `toString()` は変えず、ログの箇所で伏せる。新しい型は `toString()` で伏せてよい |
| Android だけの値 | `Intent` の extra の値も伏せる（キーは出してよい） |
| JSON の例外 | `JSONException` の文は読めなかった中身をそのまま含むので、例外を `Log.e` に渡さず、クラスの名前だけを出す |
| 利用者のコードを通る例外 | `NtkLog.describe(e)` で、文を除いたクラスの名前と場所だけを出す。例外を `Log.e` にそのまま渡してよいのは、ライブラリか OS だけが投げる箇所（自己テストの `OWN_ERRORS` のファイル）だけ |
| C / C++ | `Common/Log.h` の `NTK_LOGD`・`NTK_LOGW`・`NTK_LOGE`、タグ `ntk`。`__android_log_print` を直に書かない。同じ値を伏せる |
| 確かめ | `LogSentinelTest`（Kotlin）と `LogSwitchTest`（C ABI）が番兵の値で読み返す |

```kotlin
fun copyPlainText(content: ClipContent.PlainText) {
    NtkLog.d(TAG) { "[copyPlainText] textLength: ${content.text.length}, label: ${content.label}" }
}
```

**TAG の定義:**

```kotlin
companion object {
    private const val TAG = "FullClassName"  // クラスのフルネームを使う（省略不可）
}
```

**import:**

```kotlin
import android.util.Log // Log.w と Log.e
import com.jonghyunkim.nativetoolkit.common.logging.NtkLog
```

**例:**

```kotlin
override fun onReceive(context: Context, intent: Intent?) {
    NtkLog.d(TAG) { "[onReceive] context: $context, intent: $intent" }
    // 既存処理...
}

operator fun invoke(command: AndroidNotificationCommand): Result<Unit> {
    NtkLog.d(TAG) { "[invoke] command: ${command.logSafeDescription()}" }
    return runCatching { repository.send(command) }
}
```

---

## Dokka コメント（KDoc）

`public` な関数・クラス・インターフェース・プロパティには KDoc コメントを付ける。  
コードと同時に書く（後からまとめて書くと設計意図を忘れるため）。

**対象（必須）:**

- `public fun`
- `public class` / `interface` / `data class` / `sealed class`
- `public` プロパティ（非自明なもの）

**除外:**

- `private fun` / `internal fun`（コードと関数名で表現する）
- `override fun`（親の KDoc を継承するため不要）
- 自明な getter / setter

**フォーマット:**

```kotlin
/**
 * 概要を1行で書く。
 *
 * 必要であれば補足説明を追加する。
 *
 * @param channelId 削除対象のチャンネルID
 * @return 処理結果。失敗時は [Result.failure] に例外が入る
 */
fun deleteChannel(channelId: String): Result<Unit>
```

**ルール:**

- コメント言語とユーザー向け文言の言語は共通方針（`./common.md`）に従う
- 1行目は体言止めまたは動詞で始める簡潔な概要
- `@param` は全パラメータを省略せず記載する
- `@return` は戻り値が非自明な場合のみ記載
- `@throws` は checked exception 相当の場合に記載

---

## C（C ABI の公開ヘッダ）

公開ヘッダ（`android/android_library_capi/src/main/cpp/include/NativeToolkitC/`）は ASCII だけで書く（`scripts/android/check_c_abi_contract_android.py` が照らす）。ファイルの頭は `/** @file ... @brief ... */`。宣言の説明は Doxygen が拾う形で書く: 関数・typedef・構造体・列挙は 1 つずつの `/** */`、構造体の項目と列挙の値は `/**< */`。`/* */` は Doxygen に拾われないので、いくつかの宣言にまとめて掛かる決まりは `@file` の説明に置き、中の宣言にもそれぞれ `/** */` を付ける。`#` で始まる語（`#RRGGBB` など）は Doxygen がリンクと読むので、コードスパンで書く。コメントの中に `/*` を書かない（`image/*` などは言い換える）。Doxygen（`android/android_library_capi/Doxyfile`）は説明の抜けを 0 件に保つ（`website/scripts/build_api.py` が、知られた抜けの一覧の無い Android の C で抜けを見つけると止まる）。

`Common.h` は Windows の `Common.h` と宣言が同じ（照合が見る）。説明も Windows に合わせ、OS で違う所（`ntk_last_system_code` は Android では常に 0 など）だけ書き分ける。

**エラーの書き方:** エラーの列挙は、値ごとに意味を 1 行書く（0〜5 は全機能で同じ意味）。どの関数がどのエラーを返すかはヘッダーに並べず、ガイドのエラーの表に任せる（2 か所に持つと、照らす検査が無いまま食い違う）。iOS・macOS のヘッダーと同じ形。

**書くのは確かめた事実だけ:** 元はガイドの C ABI の節と実装。両者が違う所は書かずに、利用者に知らせる。

**対象（必須）:**

- 公開関数の宣言（読み取りの関数は、NULL の handle や範囲外の番号で何を返すかまで）
- callback typedef、構造体とその項目（`struct_size`・`reserved*` を含む）
- エラーなどの列挙の型と値、公開のマクロ

---

## ビルドの依存

- 版は `android/gradle/libs.versions.toml` に固定で書く（`1.+`・`latest.release`・SNAPSHOT は使わない）。ロックファイルは置かない（違う版に変われば、下の一覧に無いので止まる）
- `android/gradle/verification-metadata.xml` は、`android/` のビルドがダウンロードするすべてのファイルの SHA-256。合わないファイルや、一覧に無いファイルがあると、ビルドが止まる。手で書かない
- 依存・プラグイン・Gradle の版を変えたら `./scripts/android/update_dependency_checksums.py` を流し、出た「added」「removed」が変えたものとその依存だけかを見てからコミットする（空のキャッシュから組むので 15 分ほど）
  - 普段のキャッシュで `--write-verification-metadata` を流さない。前に読んだ POM などが漏れて、空のキャッシュの機械で組めなくなる
  - 「同じ版なのにハッシュが違う」で止まったら、差し替えの疑いがある。理由が分かるまで先に進まない
- 検証を切って組まない（`--dependency-verification off`・`lenient`）
- `android_library_capi_smoke` と `android_library_kotlin_consumer` は別のビルドで、対象に入れない（テストにだけ使い、配布物に入らない）

## Coroutine（suspend fun の要否）

方針は `common.md`「Manager の公開 API 方式」を参照。iOS の `async throws` / macOS の `async throws` に対応する Kotlin 側の判断基準を以下に定める。

**`suspend fun` にすべきもの:**

- Manager 層のネイティブ版公開 API（`common.md` の「callback 版 + ネイティブ版の併設」でいうネイティブ版）。UseCase をそのまま公開する薄いラッパーとして `suspend fun` + 例外送出にする
- 呼び出し元で中断・再開が必要な、実質的に非同期な処理（ネットワーク I/O、長時間かかるディスク I/O など）

**`suspend fun` にしなくてよいもの:**

- `ClipboardManager` / `NotificationManagerCompat` 等、システムサービスへの同期 API 呼び出しのみで完結する UseCase・Repository（例: clipboard の `ClipboardUseCases` は全メソッド非 suspend。設計判断の理由は `artifact/android/clipboard/designs/*-design.md` を参照）
- 単発の軽量なファイル書き込み・読み込みなど、呼び出し元で `launch(Dispatchers.IO) { ... }` に包めば足りる処理（下記サンプルアプリの扱いを参照）

**サンプルアプリ（`AndroidLibraryExample`）での非同期処理:**

- `@Composable` の `Button` の `onClick` は同期ラムダのため、非同期処理が必要な場合は `rememberCoroutineScope()` で得た `scope` を使い `scope.launch(Dispatchers.IO) { ... }` で橋渡しする（iOS の `Task { await ... }` に相当）
- 呼び出し先の関数自体を `suspend fun` にする必要はない。既存の `ShareSampleScreen.kt` の慣例に倣い、`launch(Dispatchers.IO) { ... }` のブロック内で通常の同期関数を呼び、UI 状態の更新は `withContext(Dispatchers.Main) { ... }` に包む
- ディスク I/O（ファイル書き込み等）を `onClick` 内で同期実行しない（メインスレッドブロッキングになるため）。既存パターン（`ShareSampleScreen.kt` の `writeText` 呼び出し等）を確認し、同じ形で `Dispatchers.IO` に逃がす
