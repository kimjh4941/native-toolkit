---
title: "ダイアログ機能 (Android)"
sidebar:
  label: "ダイアログ機能"
  order: 11
translation:
  intro: "b34dc4df"
---

Android ライブラリは、同じダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは Kotlin API を使用しています。

| API | 名前 | パッケージ / ヘッダー | AAR（Maven 座標） |
|---|---|---|---|
| Kotlin API | `AndroidDialogManager` | `com.jonghyunkim.nativetoolkit.dialog` | `android-native-toolkit-{{lib.android}}.aar`（`io.github.kimjh4941:android-native-toolkit:{{lib.android}}`） |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `android-native-toolkit-capi-{{lib.android}}.aar`（`io.github.kimjh4941:android-native-toolkit-capi:{{lib.android}}`） |

- ライブラリには minSdk 31 と compileSdk 36 が必要です。Kotlin のアプリには Kotlin 2.1 以降が必要です。
- 1.x のライブラリ向けに書いたコードは、パッケージ名と API が変わったため更新が必要です。[Android ライブラリを 2.0.0 へ移行する](migrate-2-0.md) を参照してください。`AndroidDialogFragment` とそのリスナーは 3.0.0 で非推奨になりました。引き続き動作しますが、今後のメジャーバージョンで削除されます。`AndroidDialogManager` を使用してください（[Android ライブラリを 3.0.0 へ移行する](migrate-3-0.md) を参照）。

<!-- id: androiddialogmanager src: bcec25c0 -->
## AndroidDialogManager

- `AndroidDialogManager.getInstance(context)` は、プロセス全体で 1 つのインスタンスを返します。`Context` は何でも構わず、保持されません。
- Activity や `FragmentManager` は渡しません。ダイアログは、アプリの前面にある Activity に表示されます。その Activity が `FragmentActivity` でない場合（例えば素の `ComponentActivity` やゲームの Activity）は、ライブラリがダイアログを載せるための透明な Activity を自前で開きます。
- アプリが前面にある必要があります。バックグラウンドから呼び出すと、リクエストは `DialogResult.Failed(DialogError.NOT_FOREGROUND)` で終わります。
- ライブラリはアプリの起動時に androidx.startup で自身を初期化するため、先に呼び出すものはありません。Startup のイニシャライザーを外したアプリは、最初の Activity の `onCreate` から、その Activity を渡して `LibraryRuntime.ensureInitialized(activity)`（`com.jonghyunkim.nativetoolkit.common.runtime`）を呼び出します。それまでのリクエストは `DialogResult.Failed(DialogError.NOT_INITIALIZED)` で終わります。アプリケーションコンテキストだけを渡すと、ライブラリはすでに画面にある Activity を把握できず、次の Activity が開始するまでダイアログは `DialogError.NOT_FOREGROUND` で終わります。
- `show(request, onResult)` はどのスレッドからでも呼び出せます。戻り値は `cancel` に渡すリクエスト ID（`Long`）です。`onResult` はメインスレッドでちょうど 1 回呼ばれ、`show` の中で呼ばれることはありません。
- ダイアログは、回転などの構成変更の後も残ります。ライブラリがダイアログを復元し、結果は同じ `onResult` に届きます。
- 不正なリクエスト（空の項目リスト、項目数と要素数が異なる `checked` リスト、範囲外の `checkedIndex`）を渡すと、`show` は `IllegalArgumentException` をスローします。
- 指定しなかった文言は、端末の言語にかかわらず英語です。ボタン（`OK`、`Cancel`、`Yes`、`No`、`Login`）と、ログインの入力欄のヒント（`Username`、`Password`）が該当します。ライブラリは翻訳を持ちません。アプリの文字列リソースなどから、利用者の言語の文言を渡してください。

結果は、次の 4 つの `DialogResult` のいずれかです。

| 結果 | 返る場面 |
|---|---|
| `DialogResult.Button(which, text, value)` | 利用者がボタンを押した場合です。`which` は `DialogButton.POSITIVE` または `DialogButton.NEGATIVE` で、`text` はそのラベルです |
| `DialogResult.Dismissed` | 利用者が戻る操作または外側のタップでダイアログを閉じた場合です（`DialogOptions` が許可している場合のみ） |
| `DialogResult.Canceled(reason)` | 応答がないままリクエストが終わった場合です。`cancel` の後は `CancelReason.REQUESTED`、ダイアログを表示していた Activity が完全に破棄された場合は `CancelReason.HOST_DESTROYED` です |
| `DialogResult.Failed(error)` | ダイアログを表示できなかった場合です。`DialogError.NOT_INITIALIZED`、`NOT_FOREGROUND`、`HOST_START_FAILED`（透明な Activity が開始しなかった）、`SHOW_FAILED` のいずれかです |

`Button.value` は、利用者が入力した内容を持ちます。否定ボタンでは常に `DialogValue.None` です。`DialogValue.Text` と `DialogValue.Login` は `toString()` で中身を隠すため、結果を出力しても利用者の入力はログに残りません。

| リクエスト | 肯定ボタンの `value` |
|---|---|
| `DialogRequest.Alert`, `DialogRequest.Confirm` | `DialogValue.None` |
| `DialogRequest.SingleChoice` | `DialogValue.SingleChoice(index)`。何も選択されていない場合、`index` は `null` です |
| `DialogRequest.MultiChoice` | `DialogValue.MultiChoice(checked)`。項目ごとに 1 つの `Boolean` です |
| `DialogRequest.TextInput` | `DialogValue.Text(text)` |
| `DialogRequest.Login` | `DialogValue.Login(username, password)` |

<!-- id: basic-dialog src: f8b616a5 -->
### 基本ダイアログ

- メッセージとボタン 1 つを表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult

// Context は何でも構いません。保持されません。
val manager = AndroidDialogManager.getInstance(context)

val request = DialogRequest.Alert(
    // タイトルを設定します。必須項目です。
    title = "Hello from Android",
    // メッセージを設定します。必須項目です。
    message = "This is a native Android dialog!",
    // ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    buttonText = "OK",
    // 戻る操作と外側のタップでダイアログを閉じるかを設定します。未設定の場合、どちらでも閉じます。
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

// cancel() に渡すリクエスト ID を返します。
// リクエストが不正な場合は IllegalArgumentException をスローします。
val requestId = manager.show(request) { result ->
    // メインスレッドで 1 回だけ呼ばれます。
    when (result) {
        is DialogResult.Button -> Log.d(TAG, "button: ${result.which} (${result.text})")
        DialogResult.Dismissed -> Log.d(TAG, "Dismissed")
        is DialogResult.Canceled -> Log.d(TAG, "Canceled: ${result.reason}")
        is DialogResult.Failed -> Log.d(TAG, "Unavailable: ${result.error}")
    }
}
```

<p align="center">
    <img src="/images/android/dialog/Example_AndroidDialogFragment_ShowDialog.webp" alt="Example_AndroidDialogFragment_ShowDialog" width="400" />
</p>

<!-- id: confirmation-dialog src: 6318c07f -->
### 確認ダイアログ

- メッセージと、否定ボタン・肯定ボタンを表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogButton
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult

val request = DialogRequest.Confirm(
    // タイトルを設定します。必須項目です。
    title = "Confirmation",
    // メッセージを設定します。必須項目です。
    message = "Do you want to proceed with this action?",
    // 否定ボタンのテキストを設定します。未設定の場合、"No" が使用されます。
    negativeText = "No",
    // 肯定ボタンのテキストを設定します。未設定の場合、"Yes" が使用されます。
    positiveText = "Yes",
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

AndroidDialogManager.getInstance(context).show(request) { result ->
    when (result) {
        is DialogResult.Button -> {
            if (result.which == DialogButton.POSITIVE) {
                // 利用者が "Yes" を押しました。
            }
        }
        else -> Log.d(TAG, "result: $result")
    }
}
```

<p align="center">
    <img src="/images/android/dialog/Example_AndroidDialogFragment_ShowConfirmDialog.webp" alt="Example_AndroidDialogFragment_ShowConfirmDialog" width="400" />
</p>

<!-- id: single-choice-dialog src: 0bf64538 -->
### シングル選択ダイアログ

- 1 つの項目を選択できるリストを表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogValue

val request = DialogRequest.SingleChoice(
    // タイトルを設定します。必須項目です。
    title = "Please select one",
    // 選択肢を設定します。必須項目で、空にはできません。
    items = listOf("Option 1", "Option 2", "Option 3"),
    // 最初に選択しておく項目を設定します。選択しない場合は null です。未設定の場合、0 が使用されます。
    checkedIndex = 0,
    // 否定ボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    negativeText = "Cancel",
    // 肯定ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    positiveText = "OK",
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

AndroidDialogManager.getInstance(context).show(request) { result ->
    if (result is DialogResult.Button) {
        // 肯定ボタンでは DialogValue.SingleChoice、否定ボタンでは DialogValue.None です。
        val value = result.value
        if (value is DialogValue.SingleChoice) {
            // 選択された項目の index です。何も選択されていない場合は null です。
            Log.d(TAG, "button: ${result.which}, index: ${value.index}")
        }
    }
}
```

<p align="center">
    <img src="/images/android/dialog/Example_AndroidDialogFragment_ShowSingleChoiceItemDialog.webp" alt="Example_AndroidDialogFragment_ShowSingleChoiceItemDialog" width="400" />
</p>

<!-- id: multi-choice-dialog src: 7b4fe301 -->
### マルチ選択ダイアログ

- 任意の数の項目を選択できるリストを表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogValue

val request = DialogRequest.MultiChoice(
    // タイトルを設定します。必須項目です。
    title = "Multiple Selection",
    // 選択肢を設定します。必須項目で、空にはできません。
    items = listOf("Option 1", "Option 2", "Option 3", "Option 4"),
    // 最初の選択状態を設定します。必須項目で、項目ごとに 1 つの値を指定します。
    checked = listOf(false, true, false, true),
    // 否定ボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    negativeText = "Cancel",
    // 肯定ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    positiveText = "OK",
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

AndroidDialogManager.getInstance(context).show(request) { result ->
    if (result is DialogResult.Button) {
        val value = result.value
        if (value is DialogValue.MultiChoice) {
            // 項目ごとに 1 つの値です。選択されている項目は true です。
            Log.d(TAG, "button: ${result.which}, checked: ${value.checked}")
        }
    }
}
```

<p align="center">
    <img src="/images/android/dialog/Example_AndroidDialogFragment_ShowMultiChoiceItemDialog.webp" alt="Example_AndroidDialogFragment_ShowMultiChoiceItemDialog" width="400" />
</p>

<!-- id: text-input-dialog src: d5a748bb -->
### 入力ダイアログ

- メッセージと入力欄 1 つを表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogValue

val request = DialogRequest.TextInput(
    // タイトルを設定します。必須項目です。
    title = "Text Input",
    // メッセージを設定します。必須項目です。
    message = "Please enter your name",
    // ヒントを設定します。未設定の場合、空文字列が使用されます。
    hint = "Enter here...",
    // 否定ボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    negativeText = "Cancel",
    // 肯定ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    positiveText = "OK",
    // 入力欄が空のときに肯定ボタンを押せるかを設定します。未設定の場合、false が使用されます。
    enablePositiveWhenEmpty = false,
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

AndroidDialogManager.getInstance(context).show(request) { result ->
    if (result is DialogResult.Button) {
        val value = result.value
        if (value is DialogValue.Text) {
            // value.text は利用者が入力した文字列です。文字列そのものではなく長さをログに出します。
            Log.d(TAG, "button: ${result.which}, textLength: ${value.text.length}")
        }
    }
}
```

<p align="center">
    <img src="/images/android/dialog/Example_AndroidDialogFragment_ShowTextInputDialog.webp" alt="Example_AndroidDialogFragment_ShowTextInputDialog" width="400" />
</p>

<!-- id: login-dialog src: 3602b9fb -->
### ログインダイアログ

- メッセージと、ユーザー名・パスワードの入力欄を表示します。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogValue

val request = DialogRequest.Login(
    // タイトルを設定します。必須項目です。
    title = "Login",
    // メッセージを設定します。必須項目です。
    message = "Please enter your credentials",
    // ユーザー名のヒントを設定します。未設定の場合、"Username" が使用されます。
    usernameHint = "Username",
    // パスワードのヒントを設定します。未設定の場合、"Password" が使用されます。
    passwordHint = "Password",
    // 否定ボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    negativeText = "Cancel",
    // 肯定ボタンのテキストを設定します。未設定の場合、"Login" が使用されます。
    positiveText = "Login",
    // いずれかの入力欄が空のときに肯定ボタンを押せるかを設定します。未設定の場合、false が使用されます。
    enablePositiveWhenEmpty = false,
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

AndroidDialogManager.getInstance(context).show(request) { result ->
    if (result is DialogResult.Button) {
        val value = result.value
        if (value is DialogValue.Login) {
            // value.username と value.password は利用者が入力した値です。パスワードは決してログに出さないでください。
            Log.d(TAG, "usernameLength: ${value.username.length}, passwordLength: ${value.password.length}")
        }
    }
}
```

<p align="center">
    <img src="/images/android/dialog/Example_AndroidDialogFragment_ShowLoginDialog.webp" alt="Example_AndroidDialogFragment_ShowLoginDialog" width="400" />
</p>

<!-- id: waiting-with-a-coroutine src: b4ab9a07 -->
### コルーチンで待つ

- コールバックを渡さない `show(request)` は `suspend` 関数です。応答として `DialogResult.Button` または `DialogResult.Dismissed`（どちらも `DialogResult.Answer`）を返します。
- 応答がないまま終わったリクエストは `DialogDomainError.Canceled(reason)` を、表示できなかったダイアログは `DialogDomainError.Unavailable(error)` をスローします。
- コルーチンをキャンセルすると、ダイアログが閉じます。コルーチンを画面に結び付けておくと（Compose では `rememberCoroutineScope()`）、画面を離れたときにダイアログも閉じます。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.error.DialogDomainError
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult
import kotlinx.coroutines.launch

val manager = AndroidDialogManager.getInstance(context)
val request = DialogRequest.Confirm(
    title = "Confirmation",
    message = "Do you want to proceed with this action?",
    negativeText = "No",
    positiveText = "Yes",
    options = DialogOptions(cancelable = false, cancelableOnTouchOutside = false)
)

scope.launch {
    try {
        when (val answer = manager.show(request)) {
            is DialogResult.Button -> Log.d(TAG, "button: ${answer.which} (${answer.text})")
            DialogResult.Dismissed -> Log.d(TAG, "Dismissed")
        }
    } catch (e: DialogDomainError.Canceled) {
        // e.reason は CancelReason.REQUESTED または CancelReason.HOST_DESTROYED です。
        Log.d(TAG, "Canceled: ${e.reason}")
    } catch (e: DialogDomainError.Unavailable) {
        // e.error は DialogError です。例えば NOT_FOREGROUND です。
        Log.d(TAG, "Unavailable: ${e.error}")
    }
}
```

<!-- id: closing-with-back-or-an-outside-tap src: cdb5cb31 -->
### 戻る操作や外側のタップで閉じる

- 引数なしの `DialogOptions()` では、戻る操作と外側のタップでダイアログを閉じられます。このときの結果は `DialogResult.Dismissed` で、値は持ちません。

```kotlin
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogOptions
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogRequest
import com.jonghyunkim.nativetoolkit.dialog.domain.model.DialogResult

val request = DialogRequest.Alert(
    title = "Cancelable",
    message = "Tap outside or press Back.",
    buttonText = "OK",
    // cancelable = true、cancelableOnTouchOutside = true です。
    options = DialogOptions()
)

AndroidDialogManager.getInstance(context).show(request) { result ->
    if (result == DialogResult.Dismissed) {
        // 利用者が戻る操作をしたか、ダイアログの外側をタップしました。
    }
}
```

<!-- id: canceling-a-dialog src: a5578bd0 -->
### ダイアログをキャンセルする

- `cancel(requestId)` は、コードからダイアログを閉じます。まだ結果が出ていなければ、結果は `DialogResult.Canceled(CancelReason.REQUESTED)` になります。
- `cancel` はどのスレッドからでも呼び出せます。不明な ID や、すでに結果が出たダイアログの ID は無視されます。

```kotlin
import android.os.Handler
import android.os.Looper
import com.jonghyunkim.nativetoolkit.dialog.AndroidDialogManager

val manager = AndroidDialogManager.getInstance(context)
// request: 任意の DialogRequest です。例えば基本ダイアログのものを使います。
val requestId = manager.show(request) { result ->
    // cancel() が先に呼ばれた場合は DialogResult.Canceled(CancelReason.REQUESTED) です。
    Log.d(TAG, "result: $result")
}

// 2 秒後にダイアログを閉じます。
Handler(Looper.getMainLooper()).postDelayed({ manager.cancel(requestId) }, 2_000)
```

<!-- id: c-abi src: 3a9e6a24 -->
## C ABI

- 同じダイアログを、C と、C の関数を呼べる言語（C#、Dart、Rust など）から使うための API です。Kotlin や Java のアプリは、代わりに `AndroidDialogManager` を呼び出してください。C ABI は JNI を通じてそれを呼ぶため、往復が増えるだけです。
- アプリには両方の AAR を追加します。`android-native-toolkit-capi-{{lib.android}}.aar` は `libntk.so` とヘッダーを含み、隣に `android-native-toolkit-{{lib.android}}.aar` が必要です。`libntk.so` は 64 ビット ABI（`arm64-v8a`、`x86_64`）向けにしかありません。32 ビットとしてインストールされたアプリも起動はしますが、`libntk.so` がないため読み込みに失敗します。
- ヘッダーと `libntk.so` は Prefab で提供されます。Prefab を有効にし、アプリの ABI と CMake ビルドの両方を 64 ビット ABI に限定してください。理由は [セットアップ](index.md#c-abi) で説明しています（`CMakeLists.txt` の `if()` では `CXX1210` のビルドエラーを避けられません。独自の 32 ビットのネイティブコードは、Prefab を使わない別のモジュールに置きます）。

```kotlin
android {
    buildFeatures { prefab = true }
    defaultConfig {
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake { abiFilters("arm64-v8a", "x86_64") }
        }
    }
}
```

```cmake
find_package(ntk REQUIRED CONFIG)
target_link_libraries(your_library PRIVATE ntk::ntk)
```

- androidx.startup が、アプリの起動時にライブラリを初期化します。Startup を無効にしたアプリ、既定以外のプロセスから呼び出すアプリ、`libntk.so` を `dlopen` だけで読み込むアプリは、先に `ntk_android_init(env, context)`（`<NativeToolkitC/Android.h>`）を呼び出します。ライブラリが初期化されるまで、`ntk_dialog_show_*_async` 関数は `NTK_DIALOG_ERROR_NOT_INITIALIZED` を返します。引数の検査が先に行われるため、不正な引数にはその場合も `NTK_DIALOG_ERROR_INVALID_PARAMETER` が返り、`ntk_dialog_cancel` は何もせずに `NTK_DIALOG_ERROR_NONE` を返します。結果を読む関数と `ntk_dialog_result_free` は、初期化の有無に関係なく動作します。
- ヘッダーは素の C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。文字列は NUL 終端の UTF-8 です。ボタンやヒントのテキストが `NULL` の場合は Kotlin の既定値（`"OK"`、`"Cancel"` など）が使われ、タイトルやメッセージの `NULL` は空文字列になります。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値です。既定値を 0 に保つため、2 つのフラグは Kotlin API と名前の向きが逆になっています。`not_cancelable` は `cancelable` の逆、`not_cancelable_on_touch_outside` は `cancelableOnTouchOutside` の逆です。
- どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。戻り値は、リクエストが受け付けられたかどうかだけを示します。呼び出しの時点で拒否された場合（不正な引数、`NOT_INITIALIZED`）、コールバックは呼ばれず、`release` は呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。
- 受け付けられたリクエストは Android のメインスレッドでちょうど 1 回完了し、その後に `release` が呼ばれます。どちらも、リクエストを開始した呼び出しの中では実行されません。メインスレッド以外から呼び出した場合は、その呼び出しが戻る前に完了が届くことがあるため、完了とリクエストは `user_data` で対応付けてください。アプリがバックグラウンドにあるときに呼び出すと、リクエストは `NTK_DIALOG_ERROR_NOT_FOREGROUND` で完了します。
- コールバックに渡される `ntk_dialog_result` は受け取った側が所有し、コールバックの中またはその後に `ntk_dialog_result_free` で解放します。エラーが `NTK_DIALOG_ERROR_NONE` でない場合は `NULL` です。Android では、`system_code` と `ntk_last_system_code()` は常に 0 です。
- リクエスト ID は `uint64_t` で、再利用されません。`ntk_dialog_cancel` はどのスレッドからでも ID を受け取り、不明な ID やすでに完了したリクエストは無視します。
- コールバックでメインスレッドをブロックしたり、例外を外に漏らしたりしないでください。ライブラリは例外を捕捉しないため、プロセスが終了します。

<!-- id: alert-and-confirmation-dialogs src: b6a0848d -->
### アラートダイアログと確認ダイアログ

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>
#include <NativeToolkitC/Dialog.h>

static void NTK_CALL on_dialog_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                      uint32_t system_code, ntk_dialog_result* result)
{
    /* Android のメインスレッドで、受け付けたリクエストごとに 1 回呼ばれます。system_code は常に 0 です。 */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result は NULL です。ntk_dialog_cancel の後は CANCELED、Activity がなくなった場合は
           CANCELED_BY_SYSTEM、アプリがバックグラウンドにあった場合は NOT_FOREGROUND です。 */
        return;
    }
    if (ntk_dialog_result_answer(result) == NTK_DIALOG_ANSWER_BUTTON) {
        ntk_dialog_button button = ntk_dialog_result_button(result);
        size_t size = 0;
        const char* label = ntk_dialog_result_button_text(result, &size);
        (void)button; (void)label;
    } else {
        /* NTK_DIALOG_ANSWER_DISMISSED: 戻る操作または外側のタップです。値は持ちません。 */
    }
    /* 結果は受け取った側のものです。ここで解放するか、後でどのスレッドからでも解放します。 */
    ntk_dialog_result_free(result);
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* ちょうど 1 回呼ばれます。完了の後にメインスレッドで呼ばれるか、呼び出しが拒否された
       場合は、その呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。 */
    (void)user_data;
}

/* ヘッダーと libntk.so は同じ版である必要があります。 */
if (ntk_version() != NTK_VERSION) {
    return;
}
/* androidx.startup がアプリの起動時にライブラリを初期化します。Startup を無効にした
   アプリは、先に ntk_android_init(env, context) を呼び出します。 */
if (!ntk_android_is_initialized()) {
    return;
}

/* --- 基本ダイアログ ------------------------------------------------- */
ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from Android";
alert.message = "This is a native Android dialog!";
alert.button_text = "OK";                    /* NULL の場合: "OK" */
alert.not_cancelable = 1;                    /* 戻る操作では閉じません */
alert.not_cancelable_on_touch_outside = 1;   /* 外側のタップでも閉じません */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_dialog_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* 拒否されました。コールバックは呼ばれず、release_user_data はすでに実行されています。 */
    return;
}

/* 後で、例えば画面を閉じるとき: ダイアログが閉じ、NTK_DIALOG_ERROR_CANCELED で
   完了します。完了済みの ID や不明な ID では何も起きません。 */
ntk_dialog_cancel(request_id);

/* --- 確認ダイアログ ------------------------------------------------- */
ntk_dialog_confirm_request confirm;
memset(&confirm, 0, sizeof(confirm));
confirm.struct_size = (uint32_t)sizeof(confirm);
confirm.title = "Confirmation";
confirm.message = "Do you want to proceed with this action?";
confirm.negative_text = "No";                /* NULL の場合: "No" */
confirm.positive_text = "Yes";               /* NULL の場合: "Yes" */
confirm.not_cancelable = 1;
confirm.not_cancelable_on_touch_outside = 1;

/* ダイアログをキャンセルしない場合、out_request_id は NULL で構いません。 */
error = ntk_dialog_show_confirm_async(&confirm, &on_dialog_result, NULL, &release_user_data, NULL);
```

<!-- id: choice-list-dialogs src: 25b7b468 -->
### 選択リストのダイアログ

`ntk_dialog_result_checked_index` はシングル選択の応答を読み、何も選択されていない場合は -1 です。`ntk_dialog_result_checked_count` と `ntk_dialog_result_checked_at` はマルチ選択の応答を読み、選択されている項目では 0 以外です。否定ボタンは選択を持ちません。

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

static void NTK_CALL on_single_choice(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                      uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_answer(result) == NTK_DIALOG_ANSWER_BUTTON
        && ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        int32_t index = ntk_dialog_result_checked_index(result);   /* -1: 選択なし */
        (void)index;
    }
    ntk_dialog_result_free(result);
}

static void NTK_CALL on_multi_choice(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_answer(result) == NTK_DIALOG_ANSWER_BUTTON
        && ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        size_t count = ntk_dialog_result_checked_count(result);
        size_t i;
        for (i = 0; i < count; ++i) {
            int32_t checked = ntk_dialog_result_checked_at(result, i);   /* 0 以外: 選択あり */
            (void)checked;
        }
    }
    ntk_dialog_result_free(result);
}

/* --- 1 つの項目 ----------------------------------------------------- */
const char* const single_items[] = { "Option 1", "Option 2", "Option 3" };

ntk_dialog_single_choice_request single;
memset(&single, 0, sizeof(single));
single.struct_size = (uint32_t)sizeof(single);
single.title = "Please select one";
single.items = single_items;
single.item_count = 3;                       /* 0 にはできません */
single.checked_index = 0;                    /* -1: 選択なし */
single.negative_text = "Cancel";             /* NULL の場合: "Cancel" */
single.positive_text = "OK";                 /* NULL の場合: "OK" */
single.not_cancelable = 1;
single.not_cancelable_on_touch_outside = 1;

/* 解放するものがない場合、user_data と release は NULL で構いません。 */
ntk_dialog_error error = ntk_dialog_show_single_choice_async(&single, &on_single_choice, NULL, NULL, NULL);

/* --- 任意の数の項目 ------------------------------------------------- */
const char* const multi_items[] = { "Option 1", "Option 2", "Option 3", "Option 4" };
const int32_t multi_checked[] = { 0, 1, 0, 1 };

ntk_dialog_multi_choice_request multi;
memset(&multi, 0, sizeof(multi));
multi.struct_size = (uint32_t)sizeof(multi);
multi.title = "Multiple Selection";
multi.items = multi_items;
multi.item_count = 4;
multi.checked = multi_checked;               /* NULL: 選択なし。それ以外は item_count 個の値 */
multi.negative_text = "Cancel";
multi.positive_text = "OK";
multi.not_cancelable = 1;
multi.not_cancelable_on_touch_outside = 1;

error = ntk_dialog_show_multi_choice_async(&multi, &on_multi_choice, NULL, NULL, NULL);
```

<!-- id: text-input-and-login-dialogs src: 9c96593f -->
### 入力ダイアログとログインダイアログ

テキスト、ユーザー名、パスワードは結果の中を指しており、結果を解放するまで有効です。

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

static void NTK_CALL on_text_input(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                   uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_answer(result) == NTK_DIALOG_ANSWER_BUTTON
        && ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        size_t size = 0;
        const char* text = ntk_dialog_result_text(result, &size);   /* UTF-8 */
        (void)text;
    }
    ntk_dialog_result_free(result);
}

static void NTK_CALL on_login(void* user_data, uint64_t request_id, ntk_dialog_error error,
                              uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_answer(result) == NTK_DIALOG_ANSWER_BUTTON
        && ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        const char* username = ntk_dialog_result_username(result, NULL);
        const char* password = ntk_dialog_result_password(result, NULL);   /* 決してログに出さないでください */
        (void)username; (void)password;
    }
    ntk_dialog_result_free(result);
}

/* --- 入力 ----------------------------------------------------------- */
ntk_dialog_text_input_request input;
memset(&input, 0, sizeof(input));
input.struct_size = (uint32_t)sizeof(input);
input.title = "Text Input";
input.message = "Please enter your name";
input.hint = "Enter here...";                /* NULL の場合: ヒントなし */
input.negative_text = "Cancel";              /* NULL の場合: "Cancel" */
input.positive_text = "OK";                  /* NULL の場合: "OK" */
input.enable_positive_when_empty = 0;
input.not_cancelable = 1;
input.not_cancelable_on_touch_outside = 1;

ntk_dialog_error error = ntk_dialog_show_text_input_async(&input, &on_text_input, NULL, NULL, NULL);

/* --- ログイン ------------------------------------------------------- */
ntk_dialog_login_request login;
memset(&login, 0, sizeof(login));
login.struct_size = (uint32_t)sizeof(login);
login.title = "Login";
login.message = "Please enter your credentials";
login.username_hint = "Username";            /* NULL の場合: "Username" */
login.password_hint = "Password";            /* NULL の場合: "Password" */
login.negative_text = "Cancel";              /* NULL の場合: "Cancel" */
login.positive_text = "Login";               /* NULL の場合: "Login" */
login.enable_positive_when_empty = 0;
login.not_cancelable = 1;
login.not_cancelable_on_touch_outside = 1;

error = ntk_dialog_show_login_async(&login, &on_login, NULL, NULL, NULL);
```

| エラー | 返り値 / 完了 | 意味 |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | 両方 | 受け付けた、または応答があった |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 返り値（まれに完了） | `NULL` のコールバックやリクエスト、不正な UTF-8、項目なし、範囲外の index、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 でない予約フィールドです。受け付けた後に Kotlin API が `IllegalArgumentException` で拒否したリクエストも、このエラーで完了することがあります |
| `NTK_DIALOG_ERROR_NOT_INITIALIZED` | 返り値 | 初期化の前に呼び出しました。引数の検査が先に行われ、`ntk_dialog_cancel` は `NONE` を返します |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | 返り値 | このライブラリが知らない 0 以外のフィールドを持つ、新しい `struct_size` です |
| `NTK_DIALOG_ERROR_UNKNOWN` | 両方 | その他のエラーです（詳細は logcat にあります） |
| `NTK_DIALOG_ERROR_OUT_OF_MEMORY` | 両方 | メモリ不足です |
| `NTK_DIALOG_ERROR_CANCELED` | 完了 | `ntk_dialog_cancel`（`CancelReason.REQUESTED`） |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | 完了 | ダイアログを表示していた Activity が破棄されました（`CancelReason.HOST_DESTROYED`） |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | 完了 | アプリが前面にありませんでした（`DialogError.NOT_FOREGROUND`） |
| `NTK_DIALOG_ERROR_HOST_START_FAILED` | 完了 | 透明な Activity が開始しませんでした（`DialogError.HOST_START_FAILED`） |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | 完了 | ダイアログの表示に失敗しました（`DialogError.SHOW_FAILED`） |

| Kotlin API | C ABI |
|---|---|
| `show(DialogRequest.Alert(...))` | `ntk_dialog_show_alert_async` |
| `show(DialogRequest.Confirm(...))` | `ntk_dialog_show_confirm_async` |
| `show(DialogRequest.SingleChoice(...))` | `ntk_dialog_show_single_choice_async` |
| `show(DialogRequest.MultiChoice(...))` | `ntk_dialog_show_multi_choice_async` |
| `show(DialogRequest.TextInput(...))` | `ntk_dialog_show_text_input_async` |
| `show(DialogRequest.Login(...))` | `ntk_dialog_show_login_async` |
| `cancel(requestId)` | `ntk_dialog_cancel` |
| `DialogResult.Button` / `DialogResult.Dismissed` | `ntk_dialog_result_answer` |
| `DialogResult.Button.which` / `text` | `ntk_dialog_result_button`, `ntk_dialog_result_button_text` |
| `DialogValue` | `ntk_dialog_result_checked_index`, `ntk_dialog_result_checked_count`, `ntk_dialog_result_checked_at`, `ntk_dialog_result_text`, `ntk_dialog_result_username`, `ntk_dialog_result_password` |
| - | `ntk_dialog_result_free` |
