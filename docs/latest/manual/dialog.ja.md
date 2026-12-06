# ダイアログ機能

言語:

- 日本語（このページ）
- English: [dialog.md](dialog.md)
- 한국어: [dialog.ko.md](dialog.ko.md)

← [マニュアルトップに戻る](index.ja.md)

---

## 目次

- [Android](#android)
  - [AndroidDialogManager](#androiddialogmanager)
    - [基本ダイアログ](#基本ダイアログ)
    - [確認ダイアログ](#確認ダイアログ)
    - [シングル選択ダイアログ](#シングル選択ダイアログ)
    - [マルチ選択ダイアログ](#マルチ選択ダイアログ)
    - [入力ダイアログ](#入力ダイアログ)
    - [ログインダイアログ](#ログインダイアログ)
    - [コルーチンで待つ](#コルーチンで待つ)
    - [戻る操作や外側のタップで閉じる](#戻る操作や外側のタップで閉じる)
    - [ダイアログをキャンセルする](#ダイアログをキャンセルする)
  - [C ABI](#c-abi)
    - [アラートダイアログと確認ダイアログ](#アラートダイアログと確認ダイアログ)
    - [選択リストのダイアログ](#選択リストのダイアログ)
    - [入力ダイアログとログインダイアログ](#入力ダイアログとログインダイアログ)
- [iOS](#ios)
  - [IosDialogManager](#iosdialogmanager)
    - [基本ダイアログ](#基本ダイアログ-1)
    - [確認ダイアログ](#確認ダイアログ-1)
    - [ディストラクティブなダイアログ](#ディストラクティブなダイアログ)
    - [アクションシート](#アクションシート)
    - [入力ダイアログ](#入力ダイアログ-1)
    - [ログインダイアログ](#ログインダイアログ-1)
    - [1 つのリクエストに 1 つの結果](#1-つのリクエストに-1-つの結果)
    - [表示元のビューコントローラーを選ぶ](#表示元のビューコントローラーを選ぶ)
    - [ダイアログをキャンセルする](#ダイアログをキャンセルする-1)
  - [C ABI](#c-abi-1)
    - [アラート、確認、ディストラクティブなダイアログ](#アラート確認ディストラクティブなダイアログ)
    - [アクションシート](#アクションシート-1)
    - [入力ダイアログとログインダイアログ](#入力ダイアログとログインダイアログ-1)
- [Windows](#windows)
  - [NativeToolkit::Dialog](#nativetoolkitdialog)
    - [ShowAlert - 基本ダイアログ](#showalert---基本ダイアログ)
    - [ShowOpenFile - ファイル選択ダイアログ](#showopenfile---ファイル選択ダイアログ)
    - [ShowOpenFiles - 複数ファイル選択ダイアログ](#showopenfiles---複数ファイル選択ダイアログ)
    - [ShowPickFolder - フォルダー選択ダイアログ](#showpickfolder---フォルダー選択ダイアログ)
    - [ShowPickFolders - 複数フォルダー選択ダイアログ](#showpickfolders---複数フォルダー選択ダイアログ)
    - [ShowSaveFile - 保存ダイアログ](#showsavefile---保存ダイアログ)
  - [C ABI](#c-abi-2)
    - [メッセージボックス](#メッセージボックス)
    - [ファイルの選択](#ファイルの選択)
    - [フォルダーの選択](#フォルダーの選択)
- [macOS](#macos)
  - [MacDialogManager](#macdialogmanager)
    - [ShowDialog - 基本ダイアログ](#showdialog---基本ダイアログ)
    - [ShowFileDialog - ファイル選択ダイアログ](#showfiledialog---ファイル選択ダイアログ)
    - [ShowMultiFileDialog - 複数ファイル選択ダイアログ](#showmultifiledialog---複数ファイル選択ダイアログ)
    - [ShowFolderDialog - フォルダ選択ダイアログ](#showfolderdialog---フォルダ選択ダイアログ)
    - [ShowMultiFolderDialog - 複数フォルダ選択ダイアログ](#showmultifolderdialog---複数フォルダ選択ダイアログ)
    - [ShowSaveFileDialog - ファイル保存ダイアログ](#showsavefiledialog---ファイル保存ダイアログ)
    - [ShowQueuedDialogs - 1 つのリクエストに 1 つの結果](#showqueueddialogs---1-つのリクエストに-1-つの結果)
    - [ShowDialogThenCancel - ダイアログをキャンセルする](#showdialogthencancel---ダイアログをキャンセルする)
    - [ShowDialogWithTick - ダイアログの表示中のメインキュー](#showdialogwithtick---ダイアログの表示中のメインキュー)
    - [ShowDialogUnderHostAlert - アプリ自身のアラートの下で](#showdialogunderhostalert---アプリ自身のアラートの下で)
    - [Presenter - 表示の前に確認すること](#presenter---表示の前に確認すること)
  - [C ABI](#c-abi-3)
    - [アラート](#アラート)
    - [オープンパネルと保存パネル](#オープンパネルと保存パネル)

---

## Android

Android ライブラリは、同じダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは Kotlin API を使用しています。

| API | 名前 | パッケージ / ヘッダー | AAR（Maven 座標） |
|---|---|---|---|
| Kotlin API | `AndroidDialogManager` | `com.jonghyunkim.nativetoolkit.dialog` | `android-native-toolkit-2.0.0.aar`（`io.github.kimjh4941:android-native-toolkit:2.0.0`） |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `android-native-toolkit-capi-2.0.0.aar`（`io.github.kimjh4941:android-native-toolkit-capi:2.0.0`） |

- ライブラリには minSdk 31 と compileSdk 36 が必要です。Kotlin のアプリには Kotlin 2.1 以降が必要です。
- 1.x のライブラリ向けに書いたコードは、パッケージ名と API が変わったため更新が必要です。[Android ライブラリを 2.0.0 へ移行する](index.ja.md#android-ライブラリを-200-へ移行する) を参照してください。`AndroidDialogFragment` とそのリスナーは引き続き `com.jonghyunkim.nativetoolkit.dialog` で公開されていますが、新しいコードでは `AndroidDialogManager` を使用してください。

### AndroidDialogManager

- `AndroidDialogManager.getInstance(context)` は、プロセス全体で 1 つのインスタンスを返します。`Context` は何でも構わず、保持されません。
- Activity や `FragmentManager` は渡しません。ダイアログは、アプリの前面にある Activity に表示されます。その Activity が `FragmentActivity` でない場合（例えば素の `ComponentActivity` やゲームの Activity）は、ライブラリがダイアログを載せるための透明な Activity を自前で開きます。
- アプリが前面にある必要があります。バックグラウンドから呼び出すと、リクエストは `DialogResult.Failed(DialogError.NOT_FOREGROUND)` で終わります。
- ライブラリはアプリの起動時に androidx.startup で自身を初期化するため、先に呼び出すものはありません。Startup のイニシャライザーを外したアプリは、最初の Activity の `onCreate` から、その Activity を渡して `LibraryRuntime.ensureInitialized(activity)`（`com.jonghyunkim.nativetoolkit.common.runtime`）を呼び出します。それまでのリクエストは `DialogResult.Failed(DialogError.NOT_INITIALIZED)` で終わります。アプリケーションコンテキストだけを渡すと、ライブラリはすでに画面にある Activity を把握できず、次の Activity が開始するまでダイアログは `DialogError.NOT_FOREGROUND` で終わります。
- `show(request, onResult)` はどのスレッドからでも呼び出せます。戻り値は `cancel` に渡すリクエスト ID（`Long`）です。`onResult` はメインスレッドでちょうど 1 回呼ばれ、`show` の中で呼ばれることはありません。
- ダイアログは、回転などの構成変更の後も残ります。ライブラリがダイアログを復元し、結果は同じ `onResult` に届きます。
- 不正なリクエスト（空の項目リスト、項目数と要素数が異なる `checked` リスト、範囲外の `checkedIndex`）を渡すと、`show` は `IllegalArgumentException` をスローします。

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

#### 基本ダイアログ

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
    <img src="images/android/dialog/Example_AndroidDialogFragment_ShowDialog.png" alt="Example_AndroidDialogFragment_ShowDialog" width="400" />
</p>

#### 確認ダイアログ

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
    <img src="images/android/dialog/Example_AndroidDialogFragment_ShowConfirmDialog.png" alt="Example_AndroidDialogFragment_ShowConfirmDialog" width="400" />
</p>

#### シングル選択ダイアログ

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
    <img src="images/android/dialog/Example_AndroidDialogFragment_ShowSingleChoiceItemDialog.png" alt="Example_AndroidDialogFragment_ShowSingleChoiceItemDialog" width="400" />
</p>

#### マルチ選択ダイアログ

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
    <img src="images/android/dialog/Example_AndroidDialogFragment_ShowMultiChoiceItemDialog.png" alt="Example_AndroidDialogFragment_ShowMultiChoiceItemDialog" width="400" />
</p>

#### 入力ダイアログ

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
    <img src="images/android/dialog/Example_AndroidDialogFragment_ShowTextInputDialog.png" alt="Example_AndroidDialogFragment_ShowTextInputDialog" width="400" />
</p>

#### ログインダイアログ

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
    <img src="images/android/dialog/Example_AndroidDialogFragment_ShowLoginDialog.png" alt="Example_AndroidDialogFragment_ShowLoginDialog" width="400" />
</p>

#### コルーチンで待つ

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

#### 戻る操作や外側のタップで閉じる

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

#### ダイアログをキャンセルする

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

### C ABI

- 同じダイアログを、C と、C の関数を呼べる言語（C#、Dart、Rust など）から使うための API です。Kotlin や Java のアプリは、代わりに `AndroidDialogManager` を呼び出してください。C ABI は JNI を通じてそれを呼ぶため、往復が増えるだけです。
- アプリには両方の AAR を追加します。`android-native-toolkit-capi-2.0.0.aar` は `libntk.so` とヘッダーを含み、隣に `android-native-toolkit-2.0.0.aar` が必要です。`libntk.so` は 64 ビット ABI（`arm64-v8a`、`x86_64`）向けにしかありません。32 ビットとしてインストールされたアプリも起動はしますが、`libntk.so` がないため読み込みに失敗します。
- ヘッダーと `libntk.so` は Prefab で提供されます。Prefab を有効にし、アプリの ABI と CMake ビルドの両方を 64 ビット ABI に限定してください。理由は [セットアップ](index.ja.md#c-abi) で説明しています（`CMakeLists.txt` の `if()` では `CXX1210` のビルドエラーを避けられません。独自の 32 ビットのネイティブコードは、Prefab を使わない別のモジュールに置きます）。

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

#### アラートダイアログと確認ダイアログ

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

#### 選択リストのダイアログ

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

#### 入力ダイアログとログインダイアログ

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

---

## iOS

iOS ライブラリは、ダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift API | `IosDialogManager` | `IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `ios-native-toolkit-capi-2.0.0.xcframework`（`ios-native-toolkit-2.0.0.xcframework` と一緒に埋め込みます） |

- ライブラリには iOS 18.0 以降が必要です。Swift API を使うアプリは Xcode 26.3 以降でビルドします。
- iOS には、Android にないディストラクティブなダイアログとアクションシートがあります。Android のシングル選択ダイアログとマルチ選択ダイアログに当たるものは iOS にはありません。iOS のアラートは外側をタップしても閉じないため、Android のような「閉じられた」という応答はありません。
- 1.x のライブラリ向けに書いたコードは更新が必要です。[iOS ライブラリを 2.0.0 へ移行する](index.ja.md#ios-ライブラリを-200-へ移行する) を参照してください。ダイアログについては、`show...` メソッドの名前、引数、既定値は変わりませんが、次の点が変わりました。
  - コールバックは `@MainActor @Sendable` で、メインスレッドで呼ばれます。
  - 失敗は `completion` だけで報告されます。`showLoginDialog` が `isSuccess == false` で `onLogin` を呼ぶことはなくなりました。UIKit が表示を拒んだ場合は、`completion(false, "Failed to present the dialog")` が 1 回呼ばれます。
  - `getRootViewController()` は `@MainActor` です。同期的な nonisolated のコンテキストからは呼び出せません。
  - 2.0.0 で追加されたもの: リクエストごとに 1 つの結果を報告する `show(_:presenter:requestBox:completion:)` とその `async` 版、`cancel(_:)`、`foregroundViewController()`、そして `DialogRequest`、`DialogAnswer`、`DialogInput`、`DialogError`、`PresenterSelection`、`RequestBox` の各型です。

### IosDialogManager

- `IosDialogManager.shared` は、プロセス全体で 1 つのインスタンスです。`getRootViewController()` と `foregroundViewController()` 以外のメソッドは、どのスレッドからでも呼び出せます。この 2 つは UIKit の状態を読むため、`@MainActor` です。
- ダイアログを表示する方法は 2 つあり、サンプルの画面は両方をこの順で示しています。
  - 種類ごとに 1 つの `show...` メソッド（`showAlert`、`showConfirmDialog`、`showDestructiveDialog`、`showActionSheet`、`showTextInputDialog`、`showLoginDialog`）。1.x の API です。ボタンのコールバックが押されたボタンを報告し、`completion` がダイアログを表示できたかどうかを報告します。独自の `UIAlertAction` を渡す `showDialog(...)` も引き続き使えます。
  - `show(_:presenter:requestBox:completion:)` は `DialogRequest` を受け取り、1 つの `Result<DialogAnswer, DialogError>` を報告します。押されたボタンか、ボタンが押されないままリクエストが終わった理由のどちらかです。キャンセルでき、どのビューコントローラーから表示するかも指定できます。
- どのコールバックもメインスレッドで最大 1 回呼ばれ、ダイアログを表示した呼び出しの中で呼ばれることはありません。その呼び出しをメインスレッドから行った場合も同じです。コールバックの型は `@MainActor @Sendable` のため、SwiftUI のビューの中で書いたクロージャーからビューの状態を直接使えます。
- ダイアログの表示には、前面にあるウィンドウシーンが必要です。ライブラリは表示中のダイアログを弱参照で保持し、リクエストが終わるとコールバックを手放します。大きなオブジェクトをクロージャーで強参照しないようにしてください。

`show...` メソッドは次のように報告します。

| コールバック | 呼ばれる場面 |
|---|---|
| ボタンのコールバック（`onButton`、`onConfirm`、`onCancel`、`onDestructive`、`onAction`、`onLogin`） | 利用者がそのボタンを押した場合です。ボタンのテキスト（入力ダイアログとログインダイアログでは入力された内容も）、`isSuccess == true`、`errorMessage == nil` を受け取ります |
| `completion(true, nil)` | UIKit がダイアログを表示した場合です |
| `completion(false, "Failed to get root view controller")` | 表示元のビューコントローラーが見つからなかった場合です |
| `completion(false, "Failed to present the dialog")` | UIKit が表示を拒んだ場合です。例えば、見つかったビューコントローラーがすでに別のものを表示していた場合です |

- ボタンが押されないままダイアログが消えた場合（ほかのコードが閉じた、またはシーンが切断された）は、どれも呼ばれません。`show...` メソッドにはこの場合の結果がありません。`show(_:presenter:requestBox:completion:)` は `DialogError.dismissedBySystem` として報告します。
- `show...` メソッドは、最初の `foregroundActive` のシーンのキーウィンドウで最も上にあるビューコントローラーから表示し、待ちません。1 つ目のダイアログが表示される途中で 2 つ目を要求すると、`"Failed to present the dialog"` で失敗する可能性が高くなります。1 つ目の上に表示するには、`show(_:presenter:requestBox:completion:)` を `presenter: .foreground` で使用してください（[表示元のビューコントローラーを選ぶ](#表示元のビューコントローラーを選ぶ) を参照）。

#### 基本ダイアログ

- メッセージとボタン 1 つを表示します。

```swift
import IosLibrary

IosDialogManager.shared.showAlert(
    // タイトルを設定します。未設定の場合、タイトルは表示されません。
    title: "Hello from iOS",
    // メッセージを設定します。未設定の場合、メッセージは表示されません。
    message: "This is a native iOS dialog!",
    // ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    buttonText: "OK",
    // ボタンが押されたときに、メインスレッドで呼ばれます。
    onButton: { buttonText, isSuccess, errorMessage in
        // buttonText: ボタンのテキスト（"OK"）です。isSuccess は true、errorMessage は nil です。
    },
    // ダイアログを表示できたとき、またはできなかったときに、メインスレッドで 1 回呼ばれます。
    completion: { isSuccess, errorMessage in
        // isSuccess: ダイアログが表示されると true です。
        // errorMessage: 成功の場合は nil、それ以外は "Failed to get root view controller"
        // または "Failed to present the dialog" です。
    }
)
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowAlert.png" alt="Example_IosDialogManager_ShowAlert" width="400" />
</p>

#### 確認ダイアログ

- メッセージと、確認ボタン・キャンセルボタンを表示します。

```swift
import IosLibrary

IosDialogManager.shared.showConfirmDialog(
    // タイトルを設定します。未設定の場合、タイトルは表示されません。
    title: "Confirm Action",
    // メッセージを設定します。未設定の場合、メッセージは表示されません。
    message: "Are you sure you want to proceed?",
    // 確認ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    confirmTitle: "Yes",
    // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    cancelTitle: "No",
    // 確認ボタンが押されたときに呼ばれます。
    onConfirm: { confirmButtonText, isSuccess, errorMessage in
        // confirmButtonText: "Yes" です。
    },
    // キャンセルボタンが押されたときに呼ばれます。
    onCancel: { cancelButtonText, isSuccess, errorMessage in
        // cancelButtonText: "No" です。
    },
    // ダイアログを表示できたとき、またはできなかったときに 1 回呼ばれます。
    completion: { isSuccess, errorMessage in
        // showAlert と同じです。
    }
)
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowConfirmDialog.png" alt="Example_IosDialogManager_ShowConfirmDialog" width="400" />
</p>

#### ディストラクティブなダイアログ

- メッセージと、赤で表示されるディストラクティブなボタン・キャンセルボタンを表示します。iOS だけの機能です。

```swift
import IosLibrary

IosDialogManager.shared.showDestructiveDialog(
    // タイトルを設定します。未設定の場合、タイトルは表示されません。
    title: "Delete File",
    // メッセージを設定します。未設定の場合、メッセージは表示されません。
    message: "This action cannot be undone. Are you sure?",
    // ディストラクティブなボタンのテキストを設定します。未設定の場合、"Delete" が使用されます。
    destructiveTitle: "Delete",
    // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    cancelTitle: "Cancel",
    // ディストラクティブなボタンが押されたときに呼ばれます。
    onDestructive: { destructiveButtonText, isSuccess, errorMessage in
        // destructiveButtonText: "Delete" です。
    },
    // キャンセルボタンが押されたときに呼ばれます。
    onCancel: { cancelButtonText, isSuccess, errorMessage in
        // cancelButtonText: "Cancel" です。
    },
    // ダイアログを表示できたとき、またはできなかったときに 1 回呼ばれます。
    completion: { isSuccess, errorMessage in
        // showAlert と同じです。
    }
)
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowDestructiveDialog.png" alt="Example_IosDialogManager_ShowDestructiveDialog" width="400" />
</p>

#### アクションシート

- 選択肢の一覧とキャンセルボタンを表示します。iOS だけの機能です。
- iPad では、アクションシートは `sourceView` の中に固定されたポップオーバーになります。`sourceRect` は、ポップオーバーが指す `sourceView` 内の矩形です。`nil` の場合は `sourceView` の境界全体が使われます。`sourceView` が大きい場合（例えば画面全体）は、ポップオーバーの置き場所がなく、選択肢のないまま表示されます。サンプルが中心の点を渡しているように、小さな矩形を渡してください。
- iPad と、iOS 26 の iPhone では、アクションシートの外側をタップするとキャンセルボタンを選んだことになります。`onAction` は `cancelTitle` を受け取ります。
- `getRootViewController()` は `@MainActor` です。SwiftUI のボタンのアクションはメインアクターで実行されるため、直接呼び出せます。

```swift
import IosLibrary
import UIKit

if let rootVC = IosDialogManager.shared.getRootViewController() {
    IosDialogManager.shared.showActionSheet(
        // タイトルを設定します。未設定の場合、タイトルは表示されません。
        title: "Please select",
        // メッセージを設定します。未設定の場合、メッセージは表示されません。
        message: "Please choose an option",
        // 選択肢を設定します。必須項目です。
        options: ["Camera", "Photo Library", "Documents"],
        // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
        cancelTitle: "Cancel",
        // iPad のポップオーバーを固定するビューを設定します。必須項目です。
        sourceView: rootVC.view,
        // 中心の点です。ビュー全体（nil）では、iPad のポップオーバーに選択肢を置く場所がありません。
        sourceRect: CGRect(x: rootVC.view.bounds.midX, y: rootVC.view.bounds.midY, width: 0, height: 0),
        // アニメーションで表示するかを設定します。未設定の場合、true が使用されます。
        animated: true,
        // 選択肢またはキャンセルボタンが選ばれたときに呼ばれます。
        onAction: { action, isSuccess, errorMessage in
            // action: 選ばれた選択肢（"Camera" など）、またはキャンセルボタンの場合は "Cancel" です。
        },
        // アクションシートを表示できたとき、またはできなかったときに 1 回呼ばれます。
        completion: { isSuccess, errorMessage in
            // showAlert と同じです。
        }
    )
}
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowActionSheet.png" alt="Example_IosDialogManager_ShowActionSheet" width="400" />
</p>

#### 入力ダイアログ

- メッセージとテキストフィールド 1 つを表示します。

```swift
import IosLibrary

IosDialogManager.shared.showTextInputDialog(
    // タイトルを設定します。未設定の場合、タイトルは表示されません。
    title: "Enter Name",
    // メッセージを設定します。未設定の場合、メッセージは表示されません。
    message: "Please enter your name",
    // プレースホルダーを設定します。未設定の場合、プレースホルダーは表示されません。
    placeholder: "Your name here",
    // 確認ボタンのテキストを設定します。未設定の場合、"OK" が使用されます。
    confirmTitle: "OK",
    // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    cancelTitle: "Cancel",
    // フィールドが空のときも確認ボタンを有効にするかを設定します。未設定の場合、true が使用されます。
    enableConfirmWhenEmpty: false,
    // 確認ボタンが押されたときに呼ばれます。
    onConfirm: { confirmButtonText, inputText, isSuccess, errorMessage in
        // inputText: 利用者が入力した内容です。ログにはテキストではなく長さを出してください。
    },
    // キャンセルボタンが押されたときに呼ばれます。入力された内容は渡されません。
    onCancel: { cancelButtonText, isSuccess, errorMessage in
        // cancelButtonText: "Cancel" です。
    },
    // ダイアログを表示できたとき、またはできなかったときに 1 回呼ばれます。
    completion: { isSuccess, errorMessage in
        // showAlert と同じです。
    }
)
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowTextInputDialog.png" alt="Example_IosDialogManager_ShowTextInputDialog" width="400" />
</p>

#### ログインダイアログ

- メッセージと、ユーザー名のフィールド・パスワードのフィールド（セキュア入力）を表示します。

```swift
import IosLibrary

IosDialogManager.shared.showLoginDialog(
    // タイトルを設定します。未設定の場合、タイトルは表示されません。
    title: "Login Required",
    // メッセージを設定します。未設定の場合、メッセージは表示されません。
    message: "Please enter your credentials",
    // ユーザー名のプレースホルダーを設定します。未設定の場合、"Username" が使用されます。
    usernamePlaceholder: "Username",
    // パスワードのプレースホルダーを設定します。未設定の場合、"Password" が使用されます。
    passwordPlaceholder: "Password",
    // ログインボタンのテキストを設定します。未設定の場合、"Login" が使用されます。
    loginTitle: "Login",
    // キャンセルボタンのテキストを設定します。未設定の場合、"Cancel" が使用されます。
    cancelTitle: "Cancel",
    // フィールドが空のときもログインボタンを有効にするかを設定します。未設定の場合、true が使用されます。
    enableLoginWhenEmpty: false,
    // ログインボタンが押されたときだけ呼ばれます。失敗は completion に届きます。
    onLogin: { loginButtonText, username, password, isSuccess, errorMessage in
        // username と password: 利用者が入力した内容です。パスワードは決してログに出さないでください。
    },
    // キャンセルボタンが押されたときに呼ばれます。
    onCancel: { cancelButtonText, isSuccess, errorMessage in
        // cancelButtonText: "Cancel" です。
    },
    // ダイアログを表示できたとき、またはできなかったときに 1 回呼ばれます。
    completion: { isSuccess, errorMessage in
        // showAlert と同じです。
    }
)
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowLoginDialog.png" alt="Example_IosDialogManager_ShowLoginDialog" width="400" />
</p>

#### 1 つのリクエストに 1 つの結果

- `show(_:presenter:requestBox:completion:)` は 1 つの `DialogRequest` を表示し、`completion` をメインスレッドでちょうど 1 回、`Result<DialogAnswer, DialogError>` を渡して呼びます。戻り値はそのリクエストの `RequestBox` で、`cancel(_:)` に渡します。
- completion のない `show(_:presenter:)` は `async throws` です。`DialogAnswer` を返し、`DialogError` をスローします。タスクがキャンセルされるとリクエストもキャンセルされ、呼び出しは `CancellationError` をスローします（それより前にボタンが押されていた場合を除きます）。
- リクエストの既定値は `show...` メソッドと同じです。タイトル、メッセージ、プレースホルダーに `nil` を渡すと、それぞれ表示されません。

| リクエスト（`DialogRequest`） | ボタン（`DialogAnswer.Button`） | `DialogAnswer.input` |
|---|---|---|
| `.alert(title:message:buttonTitle:)` | `.primary` | `nil` |
| `.confirm(title:message:confirmTitle:cancelTitle:)` | `.primary`, `.cancel` | `nil` |
| `.destructive(title:message:destructiveTitle:cancelTitle:)` | `.destructive`, `.cancel` | `nil` |
| `.actionSheet(title:message:options:cancelTitle:)` | `.option(index:)`, `.cancel` | `nil` |
| `.textInput(title:message:placeholder:confirmTitle:cancelTitle:enableConfirmWhenEmpty:)` | `.primary`, `.cancel` | `.primary` では `.text(text)`, `.cancel` では `nil` |
| `.login(title:message:usernamePlaceholder:passwordPlaceholder:loginTitle:cancelTitle:enableLoginWhenEmpty:)` | `.primary`, `.cancel` | `.primary` では `.login(username:password:)`, `.cancel` では `nil` |

- `DialogAnswer.title` は、押されたボタンのテキストで、リクエストで指定したとおりです（`.option(index:)` では選択肢のテキストです）。`.option(index:)` は `options` 内のインデックスです。
- `DialogInput` の `description` は、入力された内容の長さだけを示します（`text(length: 5)`）。そのため、応答を出力しても利用者の入力はログに残りません。
- `show` で表示したアクションシートは、iPad では、表示元のビューコントローラーのビューの中心に固定されます。固定する位置を選ぶには `showActionSheet` を使用してください。
- `DialogAnswer.Button`、`DialogInput`、`DialogError` には、今後のバージョンでケースが増えることがあります。サンプルと同じように、switch では `@unknown default` の分岐を書いてください。

```swift
import IosLibrary

// 6 種類のリクエストです。テキストはサンプルのものです。
let alert: DialogRequest = .alert(title: "Request Alert", message: "Shown by show(_:presenter:)")
let confirm: DialogRequest = .confirm(title: "Request Confirm", message: "Proceed?", confirmTitle: "Yes", cancelTitle: "No")
let destructive: DialogRequest = .destructive(title: "Request Delete", message: "This cannot be undone.")
let actionSheet: DialogRequest = .actionSheet(title: "Request Sheet", message: "Choose a color", options: ["Red", "Green", "Blue"])
let textInput: DialogRequest = .textInput(title: "Request Name", message: "Enter your name", placeholder: "Your name here",
                                          enableConfirmWhenEmpty: false)
let login: DialogRequest = .login(title: "Request Login", message: "Enter your credentials", enableLoginWhenEmpty: false)

Task {
    do {
        let answer = try await IosDialogManager.shared.show(confirm, presenter: .foreground)
        switch answer.button {
        case .primary:
            // 確認ボタン（"Yes"）です。.textInput と .login では、answer.input に入力された内容があります。
            break
        case .cancel:
            // キャンセルボタン（"No"）です。
            break
        case .destructive:
            break
        case .option(let index):
            // options の index 番目の選択肢です。
            _ = index
        @unknown default:
            break
        }
        if case .text(let text)? = answer.input {
            // 利用者が入力ダイアログに入力した内容です。ログにはテキストではなく長さを出してください。
            _ = text.utf8.count
        }
        if case .login(let username, let password)? = answer.input {
            // パスワードは決してログに出さないでください。
            _ = (username, password)
        }
    } catch let error as DialogError {
        // .notForeground、.presentationFailed、.dismissedBySystem のいずれかです（下の表を参照）。
        print(error)
    } catch {
        // CancellationError: タスクがキャンセルされ、ダイアログは閉じられました。
    }
}
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowRequestConfirm.png" alt="Example_IosDialogManager_ShowRequestConfirm" width="400" />
</p>

次の場合、リクエストは応答がないまま終わります。

| `DialogError` | 返る場面 |
|---|---|
| `.canceled` | `cancel(_:)` がリクエストを終わらせた場合です。`async` 版は代わりに `CancellationError` をスローします |
| `.notForeground` | 表示元のビューコントローラーが見つからなかった場合です。アプリの前面にウィンドウシーンがないか、`.viewController(_:)` のクロージャーが `nil` を返しました |
| `.presentationFailed` | 1 回待った後も表示元のビューコントローラーが遷移中だった、UIKit が表示を拒んだ、または同じウィンドウでこのライブラリの共有シートが 10 秒以内に表示を終えなかった場合です |
| `.dismissedBySystem` | ボタンが押されないままダイアログが消えた場合です。ほかのコードが閉じたか、シーンが切断されてダイアログが解放されました |
| `.invalidRequest` | 渡した `RequestBox` が、すでに別のリクエストで使われている場合です。最初のリクエストには影響しません |

- ダイアログの表示中にアプリがウィンドウ、そのルートビューコントローラー、またはシーンを置き換えた場合や、表示されたアラートを保持し続けた場合は、結果が届く保証はありません。ダイアログのシーンが切断されてもダイアログが解放されない場合も同じです。その場合は、リクエストをキャンセルして結果を受け取ってください。
- `DialogError` の `errorDescription` は、ログ用の固定の英文です。そのまま利用者に見せないでください。

#### 表示元のビューコントローラーを選ぶ

- `presenter` は、ダイアログをどのビューコントローラーから表示するかを決めます。型は `PresenterSelection` です。

| `presenter` | ビューコントローラー | 待機 |
|---|---|---|
| `.firstActiveScene`（既定値） | 最初の `foregroundActive` のシーンのキーウィンドウで、最も上に表示されているビューコントローラーです。`show...` メソッドは常にこれを使用します | 待ちません。別のダイアログの表示中に要求したダイアログは、`.presentationFailed` で終わる可能性が高くなります |
| `.foreground` | `foregroundActive` または `foregroundInactive` のシーンのキーウィンドウで、閉じる途中ではない最も上のビューコントローラーです（`foregroundInactive` は、起動直後や、アプリの上にコントロールセンターを引き出している間です） | そのビューコントローラーが遷移中の場合、リクエストは遷移の終わりを 1 回待ちます。続けて行った 2 つのリクエストはどちらも表示され、2 つ目は 1 つ目の上に表示されます |
| `.viewController(_:)` | クロージャーが返すビューコントローラーです。クロージャーは、ダイアログを表示する直前にメインスレッドで 1 回呼ばれます | `.foreground` と同じです |

- アプリのウィンドウを 2 つ並べて表示している iPad では、両方のシーンが `foregroundActive` になることがあり、`.firstActiveScene` と `.foreground` は利用者が見ていないほうのウィンドウを選ぶ場合があります。その場合は `.viewController(_:)` でビューコントローラーを渡してください。
- `foregroundViewController()` は `.foreground` が選ぶビューコントローラーを、`getRootViewController()` は `.firstActiveScene` が選ぶビューコントローラーを返します。どちらも `@MainActor` です。

サンプルは、メインキューの同じ周回で `.foreground` を指定して 2 つのアラートを表示します。2 つ目は 1 つ目の上に表示されます。

```swift
import IosLibrary

for (title, button) in [("First", "First OK"), ("Second", "Second OK")] {
    IosDialogManager.shared.show(.alert(title: title, message: nil, buttonTitle: button),
                                 presenter: .foreground) { result in
        switch result {
        case .success(let answer):
            // answer.title は "First OK" または "Second OK" です。
            print(answer.button)
        case .failure(let error):
            print(error)
        }
    }
}
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowTwoInOneTurn.png" alt="Example_IosDialogManager_ShowTwoInOneTurn" width="400" />
</p>

独自のビューコントローラーでは、そのビューコントローラーを渡し、弱参照でキャプチャします。

```swift
import IosLibrary
import UIKit

final class SettingsViewController: UIViewController {
    func confirmReset() {
        IosDialogManager.shared.show(.confirm(title: "Confirm Action", message: "Are you sure you want to proceed?"),
                                     presenter: .viewController { [weak self] in self }) { result in
            if case .success(let answer) = result, answer.button == .primary {
                // 利用者が "OK" を押しました。
            }
        }
    }
}
```

#### ダイアログをキャンセルする

- `cancel(_:)` は、`show(_:presenter:requestBox:completion:)` が返したボックスを受け取ります。リクエストはすぐに `.failure(.canceled)` で終わり（completion はその後メインスレッドで呼ばれます）、ダイアログは閉じられます。すでに終わったリクエストは変わりません。
- `cancel(_:)` はどのスレッドからでも呼び出せ、待ちません。
- ダイアログの上に別のビューコントローラーが表示されている場合、ダイアログは閉じられません（閉じると、その上のビューコントローラーも閉じてしまうためです）。ダイアログはそのビューコントローラーが消えるまで残り、その後はボタンを押しても何も起きません。リクエストは、すでに `.canceled` で終わっています。
- リクエストを開始する前にボックスを持っておくには、`RequestBox()` で作成して `requestBox` に渡します。リクエストの開始前にキャンセルされたボックスを渡すと、リクエストは何も表示せずにすぐ `.canceled` で終わります。ボックスは 1 つのリクエストのものです。2 つ目のリクエストに渡すと、そのリクエストは `.invalidRequest` で終わります。
- `async` 版では、代わりに `Task` をキャンセルします。`CancellationError` がスローされます。

```swift
import IosLibrary

let box = IosDialogManager.shared.show(.alert(title: "Cancel Me", message: "Cancelled after 3 seconds"),
                                       presenter: .foreground) { result in
    // ボタンが押される前に cancel(_:) が呼ばれた場合は .failure(.canceled) です。
    print(result)
}

// 3 秒後にダイアログを閉じます。
DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
    IosDialogManager.shared.cancel(box)
}
```

<p align="center">
    <img src="images/ios/dialog/Example_IosDialogManager_ShowThenCancel.png" alt="Example_IosDialogManager_ShowThenCancel" width="400" />
</p>

### C ABI

- 同じダイアログを、C と、C の関数を呼べる言語（C#、Dart、Rust など）から使うための API です。Swift のアプリは、代わりに `IosDialogManager` を呼び出してください。
- `ios-native-toolkit-capi-2.0.0.xcframework` と `ios-native-toolkit-2.0.0.xcframework` を、どちらも **Embed & Sign** で、同じバージョンのものを埋め込みます。C ABI は Swift API を呼び出すためです。`<IosLibraryCApi/NativeToolkitC/Dialog.h>` を include するか、`dist/1.15.0/ios/include` をヘッダー検索パスに加えて `<NativeToolkitC/Dialog.h>` を include します。必要な条件と追加の手順はマニュアルトップの [対応プラットフォーム: iOS](index.ja.md#対応プラットフォーム-ios実機-arm64--simulator-arm64-x86_64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.ja.md#c-abi-1) にあります。
- ヘッダーは素の C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。文字列は NUL 終端の UTF-8 で、厳密に検査されます。不正な UTF-8 は拒否されます。タイトル、メッセージ、`placeholder` が `NULL` の場合は表示されません。それ以外のテキストが `NULL` の場合は Swift の既定値（`"OK"`、`"Cancel"`、`"Delete"`、`"Username"`、`"Password"`、`"Login"`）が使われます。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値で、`reserved` フィールドは 0 のままにする必要があります。既定値を 0 に保つため、2 つのフラグは Swift API と名前の向きが逆になっています。`confirm_disabled_when_empty` は `enableConfirmWhenEmpty` の逆、`login_disabled_when_empty` は `enableLoginWhenEmpty` の逆です。真偽値は `int32_t` です。
- C ABI は非同期のみです。どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。戻り値は、リクエストが受け付けられたかどうかだけを示します。呼び出しの時点で拒否された場合、コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。
- 受け付けられたリクエストはメインスレッド（メインキュー）でちょうど 1 回完了し、その後に `release` がちょうど 1 回呼ばれます。どちらも、リクエストを開始した呼び出しの中では実行されません。メインスレッド以外から呼び出した場合は、その呼び出しが戻る前、`out_request_id` が見えるようになる前に完了が届くことがあるため、完了とリクエストは `user_data` で対応付けてください。
- ダイアログの表示には、前面にあるウィンドウシーン（キーウィンドウを持つ `foregroundActive` または `foregroundInactive`）が必要です。アプリがバックグラウンドにあるときに呼び出すと、リクエストは `NTK_DIALOG_ERROR_NOT_FOREGROUND` で完了します。C ABI は Swift API の `.foreground` と同じく前面のビューコントローラーから表示するため、別のダイアログが表示される途中で行ったリクエストは、その表示を待ってから上に表示されます。
- アプリのウィンドウを複数並べて表示している iPad では、ダイアログがどのウィンドウに表示されるかは決まっていません。C ABI にはビューコントローラーを渡す方法がありません。Swift API の `.viewController(_:)` にはあります。iPad のアクションシートは、表示元のビューの中心に固定されたポップオーバーで、C ABI では別の位置を選べません。
- コールバックに渡される `ntk_dialog_result` は受け取った側が所有し、コールバックの中またはその後に、どのスレッドからでも `ntk_dialog_result_free` で解放します。エラーが `NTK_DIALOG_ERROR_NONE` でない場合は `NULL` です。結果を読む関数は結果の中を指すポインターを返し、それは結果を解放するまで有効です。`out_size` は `NULL` で構いません。`ntk_dialog_result_free(NULL)` は何もしません。iOS では、`system_code` と `ntk_last_system_code()` は常に 0 です。
- リクエスト ID は `uint64_t` で、再利用されません。`ntk_dialog_cancel` はどのスレッドからでも ID を受け取り、待たずに `NTK_DIALOG_ERROR_NONE` を返します。不明な ID やすでに完了したリクエストは無視します。別の画面に覆われたダイアログはその画面が消えるまで残りますが（その後はボタンを押しても何も起きません）、リクエストは `NTK_DIALOG_ERROR_CANCELED` で完了します。
- ダイアログの表示中にアプリがウィンドウやルートビューコントローラーを置き換えた場合や、システムがシーンを切断してもダイアログが解放されない場合は、コールバックと `release` が届かないことがあります。その場合は `ntk_dialog_cancel` でリクエストを終わらせます。
- コールバックでメインスレッドを長くブロックしたり、例外（C++、Objective-C、Rust の panic、C# の例外）を外に漏らしたりしないでください。
- Android のような「閉じられた」という応答はありません。アクションシートの外側のタップ（iPad と、iOS 26 の iPhone）はキャンセルボタン、つまり `NTK_DIALOG_BUTTON_NEGATIVE` です。ほかのコードが閉じたダイアログは `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` で完了します。

#### アラート、確認、ディストラクティブなダイアログ

`ntk_dialog_result_button` は押されたボタンを示し、`ntk_dialog_result_button_text` はそのテキストを返します。ボタンの値は今後のバージョンで増えることがあるため、`default` の分岐を書いてください。

```c
static void NTK_CALL on_dialog_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                      uint32_t system_code, ntk_dialog_result* result)
{
    /* メインスレッドで、受け付けたリクエストごとに 1 回呼ばれます。iOS では system_code は常に 0 です。 */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result は NULL です。ntk_dialog_cancel の後は CANCELED、ほかのコードがダイアログを
           閉じた場合は CANCELED_BY_SYSTEM、前面にシーンがなかった場合は NOT_FOREGROUND、
           ダイアログを表示できなかった場合は SHOW_FAILED です。 */
        return;
    }
    size_t size = 0;
    const char* label = ntk_dialog_result_button_text(result, &size);   /* "OK"、"Yes"、"Delete" など */
    switch (ntk_dialog_result_button(result)) {
    case NTK_DIALOG_BUTTON_POSITIVE:      /* アラートのボタン、または確認ボタン */
        break;
    case NTK_DIALOG_BUTTON_NEGATIVE:      /* キャンセルボタン */
        break;
    case NTK_DIALOG_BUTTON_DESTRUCTIVE:   /* ディストラクティブなボタン */
        break;
    default:
        break;
    }
    (void)label;
    /* 結果は受け取った側のものです。ここで解放するか、後でどのスレッドからでも解放します。 */
    ntk_dialog_result_free(result);
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* ちょうど 1 回呼ばれます。完了の後にメインスレッドで呼ばれるか、呼び出しが拒否された
       場合は、その呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。 */
    (void)user_data;
}

/* --- 基本ダイアログ ------------------------------------------------- */
ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from iOS";                   /* NULL の場合: タイトルなし */
alert.message = "This is a native iOS dialog!";   /* NULL の場合: メッセージなし */
alert.button_text = "OK";                         /* NULL の場合: "OK" */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_dialog_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* 拒否されました。コールバックは呼ばれず、release_user_data はすでに実行されています。 */
    return;
}

/* 後で、どのスレッドからでも: ダイアログが閉じ、NTK_DIALOG_ERROR_CANCELED で
   完了します。完了済みの ID や不明な ID では何も起きません。 */
ntk_dialog_cancel(request_id);

/* --- 確認ダイアログ ------------------------------------------------- */
ntk_dialog_confirm_request confirm;
memset(&confirm, 0, sizeof(confirm));
confirm.struct_size = (uint32_t)sizeof(confirm);
confirm.title = "Confirm Action";
confirm.message = "Are you sure you want to proceed?";
confirm.confirm_text = "Yes";                     /* NULL の場合: "OK" */
confirm.cancel_text = "No";                       /* NULL の場合: "Cancel" */

/* out_request_id は NULL で構いません。その場合、リクエストはキャンセルできません。 */
error = ntk_dialog_show_confirm_async(&confirm, &on_dialog_result, NULL, &release_user_data, NULL);

/* --- ディストラクティブなダイアログ --------------------------------- */
ntk_dialog_destructive_request destructive;
memset(&destructive, 0, sizeof(destructive));
destructive.struct_size = (uint32_t)sizeof(destructive);
destructive.title = "Delete File";
destructive.message = "This action cannot be undone. Are you sure?";
destructive.destructive_text = "Delete";          /* NULL の場合: "Delete" */
destructive.cancel_text = "Cancel";               /* NULL の場合: "Cancel" */

/* 解放するものがない場合、user_data と release は NULL で構いません。 */
error = ntk_dialog_show_destructive_async(&destructive, &on_dialog_result, NULL, NULL, NULL);
```

#### アクションシート

`ntk_dialog_result_option_index` は選ばれた選択肢の 0 から始まるインデックスで、ほかのボタンでは -1 です。`option_count` は 0 でも構わず、その場合はキャンセルボタンだけになります。個数が 0 でない場合、`options` を `NULL` にすることはできず、どの選択肢も `NULL` にはできません。

```c
static void NTK_CALL on_action_sheet(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_OPTION) {
        int64_t index = ntk_dialog_result_option_index(result);          /* "Camera" では 0 */
        const char* option = ntk_dialog_result_button_text(result, NULL);
        (void)index; (void)option;
    } else {
        /* NTK_DIALOG_BUTTON_NEGATIVE: キャンセルボタン、またはアクションシートの外側のタップです。 */
    }
    ntk_dialog_result_free(result);
}

const char* const options[] = { "Camera", "Photo Library", "Documents" };

ntk_dialog_action_sheet_request sheet;
memset(&sheet, 0, sizeof(sheet));
sheet.struct_size = (uint32_t)sizeof(sheet);
sheet.title = "Please select";
sheet.message = "Please choose an option";
sheet.options = options;
sheet.option_count = 3;
sheet.cancel_text = "Cancel";                     /* NULL の場合: "Cancel" */

ntk_dialog_error error = ntk_dialog_show_action_sheet_async(&sheet, &on_action_sheet, NULL, NULL, NULL);
```

#### 入力ダイアログとログインダイアログ

テキスト、ユーザー名、パスワードは `NTK_DIALOG_BUTTON_POSITIVE` の場合だけ読めます。キャンセルボタンでは、読む関数は `NULL` を返します。これらは結果の中を指しており、結果を解放するまで有効です。

```c
static void NTK_CALL on_text_input(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                   uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    if (ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
        size_t size = 0;
        const char* text = ntk_dialog_result_text(result, &size);   /* UTF-8。ログにはテキストではなく size を出してください */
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
    if (ntk_dialog_result_button(result) == NTK_DIALOG_BUTTON_POSITIVE) {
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
input.title = "Enter Name";
input.message = "Please enter your name";
input.placeholder = "Your name here";             /* NULL の場合: プレースホルダーなし */
input.confirm_text = "OK";                        /* NULL の場合: "OK" */
input.cancel_text = "Cancel";                     /* NULL の場合: "Cancel" */
input.confirm_disabled_when_empty = 1;            /* 0 の場合: 空でも確認ボタンが有効 */

ntk_dialog_error error = ntk_dialog_show_text_input_async(&input, &on_text_input, NULL, NULL, NULL);

/* --- ログイン ------------------------------------------------------- */
ntk_dialog_login_request login;
memset(&login, 0, sizeof(login));
login.struct_size = (uint32_t)sizeof(login);
login.title = "Login Required";
login.message = "Please enter your credentials";
login.username_placeholder = "Username";          /* NULL の場合: "Username" */
login.password_placeholder = "Password";          /* NULL の場合: "Password" */
login.login_text = "Login";                       /* NULL の場合: "Login" */
login.cancel_text = "Cancel";                     /* NULL の場合: "Cancel" */
login.login_disabled_when_empty = 1;              /* 0 の場合: 空でもログインボタンが有効 */

error = ntk_dialog_show_login_async(&login, &on_login, NULL, NULL, NULL);
```

| エラー | 返り値 / 完了 | 意味 |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | 両方 | 受け付けた、または応答があった |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 返り値 | `NULL` のコールバックやリクエスト、不正な UTF-8、2.0.0 のサイズ未満または 4096 を超える `struct_size`、0 でない予約フィールド、個数が 0 でないのに `NULL` の `options`、または `NULL` の選択肢です |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | 返り値 | このライブラリが知らない 0 以外のフィールドを持つ、新しい `struct_size` です |
| `NTK_DIALOG_ERROR_UNKNOWN` | 完了 | 2.0.0 では発生しない想定です。詳細はログにあります |
| `NTK_DIALOG_ERROR_CANCELED` | 完了 | `ntk_dialog_cancel`（`DialogError.canceled`） |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | 完了 | ボタンが押されないままダイアログが消えました。ほかのコードが閉じたか、シーンが切断されてダイアログが解放されました（`DialogError.dismissedBySystem`） |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | 完了 | 前面にウィンドウシーンがありませんでした（`DialogError.notForeground`） |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | 完了 | 1 回待った後もビューコントローラーが遷移中だった、UIKit が表示を拒んだ、または同じウィンドウの共有シートが 10 秒以内に表示を終えませんでした（`DialogError.presentationFailed`） |

`NTK_DIALOG_ERROR_NOT_INITIALIZED` と `NTK_DIALOG_ERROR_OUT_OF_MEMORY` はすべてのプラットフォーム向けに宣言されていますが、iOS では返りません。

| Swift API | C ABI |
|---|---|
| `show(.alert(...))` | `ntk_dialog_show_alert_async` |
| `show(.confirm(...))` | `ntk_dialog_show_confirm_async` |
| `show(.destructive(...))` | `ntk_dialog_show_destructive_async` |
| `show(.actionSheet(...))` | `ntk_dialog_show_action_sheet_async` |
| `show(.textInput(...))` | `ntk_dialog_show_text_input_async` |
| `show(.login(...))` | `ntk_dialog_show_login_async` |
| `cancel(_:)` | `ntk_dialog_cancel` |
| `DialogAnswer.button` | `ntk_dialog_result_button`, `ntk_dialog_result_option_index` |
| `DialogAnswer.title` | `ntk_dialog_result_button_text` |
| `DialogAnswer.input` | `ntk_dialog_result_text`, `ntk_dialog_result_username`, `ntk_dialog_result_password` |
| - | `ntk_dialog_result_free` |

---

## Windows

Windows ライブラリは、同じダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは C++ API を使用しています。

| API | 名前 | ヘッダー | NuGet パッケージ |
|---|---|---|---|
| C++ API | `NativeToolkit::Dialog` | `<NativeToolkit/Dialog.h>` | `NativeToolkit` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `NativeToolkit.CApi` |

### NativeToolkit::Dialog

- ダイアログはすべてモーダルで、呼び出したスレッドをブロックします。UI スレッドから呼び出してください。
- 戻り値は `Dialog::Result<T>` です。`has_value()` で成否を判定し、成功なら `value()`、失敗なら `error()`（`Dialog::Error`）を参照します。`Dialog::Error` は、定義済みの `code` と、OS が報告した生の値 `systemCode` を持ちます。
- 利用者がダイアログを閉じた場合は、呼び出しの失敗ではありませんが値でもないため、`Dialog::ErrorCode::Canceled` として返ります。
- 公開ヘッダーは `<windows.h>` を include しません。`request.owner` は `NativeToolkit::WindowHandle`（`HWND` と同じ型）を受け取ります。

#### ShowAlert - 基本ダイアログ

- メッセージボックスを表示し、押されたボタンを返します。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::AlertRequest request;
// タイトルを設定します。
request.title = L"Native Windows Dialog";
// メッセージを設定します。
request.message = L"This is a native Windows dialog!";
// 表示するボタンを設定します。ここでは OK と キャンセル です。
request.buttons = Dialog::AlertButtons::OkCancel;
// アイコンを設定します。ここでは情報アイコンです。
request.icon = Dialog::AlertIcon::Information;
// 最初にフォーカスが当たるボタンを設定します。ここでは 2 番目です。
request.defaultButton = Dialog::AlertDefaultButton::Second;
// 任意: 所有者ウィンドウ、MB_TOPMOST、MB_HELP も指定できます。
// request.owner = hwnd;
// request.topMost = true;
// request.showHelpButton = true;

const auto result = Dialog::ShowAlert(request);
if (result.has_value())
{
    // キャンセルも 1 つのボタンなので、失敗ではなく
    // AlertResult::Cancel として返ります。
    const Dialog::AlertResult pressed = result.value();
    if (pressed == Dialog::AlertResult::Ok)
    {
        // OK が押されたときの処理です。
    }
}
else
{
    // code が定義済みの区分、systemCode が OS の生の値です。
    const Dialog::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

<p align="center">
    <img src="images/windows/dialog/Example_WindowsDialogManager_ShowAlertDialog.png" alt="Example_WindowsDialogManager_ShowAlertDialog" width="300" />
</p>

#### ShowOpenFile - ファイル選択ダイアログ

- 既存のファイルを 1 つ選ばせ、そのフルパスを返します。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FileRequest request;
// タイトルを設定します。
request.title = L"Open File";
// 種類の一覧を設定します。1 項目は説明とパターンの組です。
// フィルターを 1 つも設定しない場合は、すべてのファイルが対象になります。
request.filters = { Dialog::FileFilter{ L"All Files", { L"*.*" } } };
// 選択するファイルが実在することを求めます（OFN_FILEMUSTEXIST）。既定値です。
request.fileMustExist = true;

const auto result = Dialog::ShowOpenFile(request);
if (result.has_value())
{
    // フルパスです。
    const std::wstring& filePath = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
else
{
    const uint32_t systemCode = result.error().systemCode;
}
```

<p align="center">
    <img src="images/windows/dialog/Example_WindowsDialogManager_ShowFileDialog.png" alt="Example_WindowsDialogManager_ShowFileDialog" width="1000" />
</p>

#### ShowOpenFiles - 複数ファイル選択ダイアログ

- 既存のファイルを 1 つ以上、ダイアログが返した順に取得します。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FileRequest request;
// タイトルを設定します。
request.title = L"Open Files";
// 種類の一覧を設定します。
request.filters = { Dialog::FileFilter{ L"All Files", { L"*.*" } } };

const auto result = Dialog::ShowOpenFiles(request);
if (result.has_value())
{
    // 各要素はフルパスで、フォルダー自体は要素に含まれません。
    const std::vector<std::wstring>& paths = result.value();
    for (const std::wstring& path : paths)
    {
        // 選択されたファイル 1 件です。
    }
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="images/windows/dialog/Example_WindowsDialogManager_ShowMultiFileDialog.png" alt="Example_WindowsDialogManager_ShowMultiFileDialog" width="1000" />
</p>

#### ShowPickFolder - フォルダー選択ダイアログ

- フォルダーを 1 つ選ばせます。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FolderRequest request;
// タイトルを設定します。空にすると OS の既定のタイトルになります。
request.title = L"Select Folder";

const auto result = Dialog::ShowPickFolder(request);
if (result.has_value())
{
    const std::wstring& folderPath = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="images/windows/dialog/Example_WindowsDialogManager_ShowFolderDialog.png" alt="Example_WindowsDialogManager_ShowFolderDialog" width="1000" />
</p>

#### ShowPickFolders - 複数フォルダー選択ダイアログ

- フォルダーを 1 つ以上選ばせます。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::FolderRequest request;
// タイトルを設定します。
request.title = L"Select Folders";

const auto result = Dialog::ShowPickFolders(request);
if (result.has_value())
{
    // 各要素はフルパスです。
    const std::vector<std::wstring>& paths = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="images/windows/dialog/Example_WindowsDialogManager_ShowMultiFolderDialog.png" alt="Example_WindowsDialogManager_ShowMultiFolderDialog" width="1000" />
</p>

#### ShowSaveFile - 保存ダイアログ

- 保存先を選ばせます。ファイル自体は作成されません。

```cpp
#include <NativeToolkit/Dialog.h>

namespace Dialog = NativeToolkit::Dialog;

Dialog::SaveFileRequest request;
// タイトルを設定します。
request.title = L"Save File";
// 種類の一覧を設定します。
request.filters = { Dialog::FileFilter{ L"All Files", { L"*.*" } } };
// 拡張子が入力されなかったときに付ける拡張子を設定します。
request.defaultExtension = L"txt";
// 既存のファイルを選んだときに確認します（OFN_OVERWRITEPROMPT）。既定値です。
request.overwritePrompt = true;

const auto result = Dialog::ShowSaveFile(request);
if (result.has_value())
{
    const std::wstring& savePath = result.value();
}
else if (result.error().code == Dialog::ErrorCode::Canceled)
{
    // 利用者がダイアログを閉じました。
}
```

<p align="center">
    <img src="images/windows/dialog/Example_WindowsDialogManager_ShowSaveFileDialog.png" alt="Example_WindowsDialogManager_ShowSaveFileDialog" width="1000" />
</p>

### C ABI

- C から、そして C の DLL を呼べる言語から使うための API です。ヘッダーは C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。
- 文字列は入出力とも NUL 終端の UTF-8 です。`NULL` は空文字列を意味します。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値です。既定値を 0 に保つため、2 つのフラグは C++ API と名前の向きが逆になっています。`allow_missing_file` は `fileMustExist` の逆、`skip_overwrite_prompt` は `overwritePrompt` の逆です。
- エラーは戻り値で報告されます。OS が返した生の値は、同じスレッドで失敗の直後に `ntk_last_system_code()` で読みます。
- ライブラリが返すものはハンドルで、対応する `_free` で解放します。ハンドルから取り出したポインターは、そのハンドルを解放するまで有効です。

#### メッセージボックス

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

/* ヘッダーと DLL は同じ版である必要があります。 */
if (ntk_version() != NTK_VERSION) {
    return;
}

/* 0 で埋めた状態が既定値です。struct_size は、この構造体がどの版かを
   DLL に伝えます。 */
ntk_dialog_alert_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.title = "Native Windows Dialog";
request.message = "This is a native Windows dialog!";
request.buttons = NTK_DIALOG_ALERT_BUTTONS_OK_CANCEL;
request.icon = NTK_DIALOG_ALERT_ICON_INFORMATION;
request.default_button = NTK_DIALOG_ALERT_DEFAULT_BUTTON_SECOND;
/* 任意: request.top_most = 1; request.show_help_button = 1;
   request.owner = hwnd; */

ntk_dialog_alert_result pressed = 0;
ntk_dialog_error error = ntk_dialog_show_alert(&request, &pressed);
if (error == NTK_DIALOG_ERROR_NONE) {
    /* キャンセルもボタンなので、ここでは NTK_DIALOG_ALERT_RESULT_CANCEL です。 */
} else if (error == NTK_DIALOG_ERROR_SYSTEM_ERROR) {
    uint32_t system_code = ntk_last_system_code();
    (void)system_code;
}
```

#### ファイルの選択

`ntk_dialog_show_open_file` と `ntk_dialog_show_save_file` はパスを 1 つ `ntk_string` で返します。`ntk_dialog_show_open_files` は `ntk_string_list` を返し、各項目は添字で読み、リストを解放するまで有効です。

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

/* 種類の一覧です。パターンは ';' で区切ります。すべてのファイルを対象に
   するときは NULL と 0 件を渡します。 */
ntk_dialog_filter filters[1];
filters[0].name = "All Files";
filters[0].patterns = "*.*";

/* --- 既存のファイルを 1 つ ----------------------------------------- */
ntk_dialog_file_request open_request;
memset(&open_request, 0, sizeof(open_request));
open_request.struct_size = (uint32_t)sizeof(open_request);
open_request.title = "Open File";
/* 0 は「選ぶファイルが実在すること」を求めます（OFN_FILEMUSTEXIST）。 */
open_request.allow_missing_file = 0;

ntk_string* path = NULL;
ntk_dialog_error error = ntk_dialog_show_open_file(&open_request, filters, 1, &path);
if (error == NTK_DIALOG_ERROR_NONE) {
    /* 借りたポインターです。ntk_string_free までは有効です。 */
    const char* utf8 = ntk_string_data(path);
    size_t size = ntk_string_size(path);
    (void)utf8; (void)size;
    ntk_string_free(path);
} else if (error == NTK_DIALOG_ERROR_CANCELED) {
    /* 利用者がダイアログを閉じました。path は NULL のままです。 */
}

/* --- 既存のファイルを 1 つ以上 ------------------------------------- */
ntk_string_list* paths = NULL;
error = ntk_dialog_show_open_files(&open_request, filters, 1, &paths);
if (error == NTK_DIALOG_ERROR_NONE) {
    size_t count = ntk_string_list_count(paths);
    size_t i;
    for (i = 0; i < count; ++i) {
        size_t size = 0;
        const char* entry = ntk_string_list_at(paths, i, &size);  /* フルパス */
        (void)entry; (void)size;
    }
    ntk_string_list_free(paths);
}

/* --- 保存先 --------------------------------------------------------- */
ntk_dialog_save_file_request save_request;
memset(&save_request, 0, sizeof(save_request));
save_request.struct_size = (uint32_t)sizeof(save_request);
save_request.title = "Save File";
save_request.default_extension = "txt";
/* 0 は「既存のファイルを選んだときに確認する」です。 */
save_request.skip_overwrite_prompt = 0;

ntk_string* save_path = NULL;
error = ntk_dialog_show_save_file(&save_request, filters, 1, &save_path);
if (error == NTK_DIALOG_ERROR_NONE) {
    ntk_string_free(save_path);
}
```

#### フォルダーの選択

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Dialog.h>

ntk_dialog_folder_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
/* NULL か "" にすると OS の既定のタイトルになります。 */
request.title = "Select Folder";

/* --- フォルダーを 1 つ ---------------------------------------------- */
ntk_string* folder = NULL;
ntk_dialog_error error = ntk_dialog_show_pick_folder(&request, &folder);
if (error == NTK_DIALOG_ERROR_NONE) {
    const char* utf8 = ntk_string_data(folder);
    (void)utf8;
    ntk_string_free(folder);
}

/* --- フォルダーを 1 つ以上 ------------------------------------------ */
request.title = "Select Folders";

ntk_string_list* folders = NULL;
error = ntk_dialog_show_pick_folders(&request, &folders);
if (error == NTK_DIALOG_ERROR_NONE) {
    size_t count = ntk_string_list_count(folders);
    size_t i;
    for (i = 0; i < count; ++i) {
        size_t size = 0;
        const char* entry = ntk_string_list_at(folders, i, &size);
        (void)entry; (void)size;
    }
    ntk_string_list_free(folders);
}
```

| C++ API | C ABI |
|---|---|
| `Dialog::ShowAlert` | `ntk_dialog_show_alert` |
| `Dialog::ShowOpenFile` | `ntk_dialog_show_open_file` |
| `Dialog::ShowOpenFiles` | `ntk_dialog_show_open_files` |
| `Dialog::ShowSaveFile` | `ntk_dialog_show_save_file` |
| `Dialog::ShowPickFolder` | `ntk_dialog_show_pick_folder` |
| `Dialog::ShowPickFolders` | `ntk_dialog_show_pick_folders` |
## macOS

macOS ライブラリは、ダイアログを 2 つの公開 API から提供します。どちらも実装は 1 つで、サンプルアプリは Swift API を使用しています。

| API | 名前 | モジュール / ヘッダー | XCFramework |
|---|---|---|---|
| Swift API | `MacDialogManager` | `MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_dialog_*` | `<NativeToolkitC/Dialog.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`（`mac-native-toolkit-2.0.0.xcframework` と一緒に埋め込みます） |

- ライブラリには macOS 15.0 以降が必要です。Swift API を使うアプリは Xcode 26.3 以降でビルドします。
- macOS にあるのは、アラート（`NSAlert`）と、オープンパネル・保存パネル（`NSOpenPanel`、`NSSavePanel`）です。iOS にある入力ダイアログ、ログインダイアログ、アクションシートや、Android にあるシングル選択・マルチ選択のリストはありません。
- 1.x のライブラリ向けに書いたコードは更新が必要です。[macOS ライブラリを 2.0.0 へ移行する](index.ja.md#macos-ライブラリを-200-へ移行する) を参照してください。ダイアログについては、`show...` メソッドの名前、引数、既定値は変わりませんが、次の点が変わりました。
  - 完了ハンドラーは `@MainActor @Sendable` で、メインスレッドで、常に非同期に、ちょうど 1 回呼ばれます。何かを表示する前に見つかった失敗（空のタイトル、ボタンがない、既定のボタンが 2 つ以上、不正な `IconConfiguration`。[ShowDialog](#showdialog---基本ダイアログ) の表を参照）も、呼び出しが戻った後に完了ハンドラーで届きます。
  - ダイアログの表示中も、メインキューとメインアクターに積まれたほかの処理は動き続けます。ほかの操作の完了ハンドラーも同じです。2.0.0 より前は、ダイアログが閉じるまで待たされていました。
  - このライブラリのダイアログ、パネル、共有ピッカーは 1 つのキューで待ち、1 つずつ表示されます。このライブラリの別のダイアログが開いている間に要求したダイアログは、そのダイアログが閉じた後に開きます。
  - ヘルプボタンでリクエストが完了することはなくなりました。アラートを開いたまま `DialogOptions.onHelp` を呼びます。`DialogResult.helpButtonPressed` は非推奨で、常に `false` です。
  - `NSApp.abortModal()` または `NSApp.stopModal()` で閉じられたダイアログは `DialogError.cancelledBySystem` で、ライブラリが知らない戻り値は `.executionFailed` で完了します。2.0.0 より前は、どちらも最初のボタンが押されたように見えることがありました。4 つ目以降のボタンは、そのボタン自身のインデックスで報告されるようになりました（4 つ目は `.button(index: 3)`）。2.0.0 より前は、最初のボタンとして報告されていました。
  - `showSaveFileDialog` は、ほかのパネルと同じく空のタイトルを拒否します。
  - `DialogError` には、固定の番号（1301〜1308）を持つ新しいケースがあります。また、`MacDialogManager` は `NSAlertDelegate` に準拠しなくなりました。
  - 2.0.0 で追加されたもの: リクエストごとに 1 つの `Result<DialogAnswer, DialogError>` を報告する `show(_:presenter:requestBox:completion:)` とその `async` 版、`cancel(_:)`、そして `DialogRequest`、`DialogAnswer`、`DialogStyle`、`DialogSuppression`、`PresenterSelection`、`RequestBox` の各型です。

### MacDialogManager

- `MacDialogManager.shared` は、プロセス全体で 1 つのインスタンスです。どのメソッドも、どのスレッドからでも呼び出せます。
- ダイアログはアプリケーションモーダルです。ライブラリが `runModal()` を実行し、ウィンドウは必要ありません。ライブラリは、呼び出しが戻った後に（メインキューではなくメインランループを通じて）メインスレッドでダイアログを開始します。呼び出しの中で開始することはありません。
- このライブラリのダイアログとパネル、そして共有ピッカーは 1 つのキューで待ち、リクエストがメインキューに届いた順に 1 つずつ表示されます。アプリ自身のダイアログが開いている間は、このライブラリのダイアログはその上に開きます。
- **ダイアログの表示中も、メインキューとメインアクターは動き続けます。** タイマー、`DispatchQueue.main.async` のブロック、ほかの操作の完了ハンドラーは通常どおり実行されます。完了ハンドラーから別のダイアログを開始することもできます。そのダイアログは、開いているダイアログが閉じるまでキューで待ちます。
- どの完了ハンドラーもメインスレッドでちょうど 1 回呼ばれ、ダイアログを表示した呼び出しの中で呼ばれることはありません。完了ハンドラーの型は `@MainActor @Sendable` のため、SwiftUI のビューの中で書いたクロージャーからビューの状態を直接使えます。
- ダイアログを閉じるには、`cancel(_:)`（`show(_:presenter:requestBox:completion:)` で行ったリクエスト）、`NSApp.abortModal()`、`NSApp.stopModal()` を使います。ダイアログのウィンドウを `close()` で閉じても `runModal()` は終わりません。ダイアログはモーダルのまま残り、完了ハンドラーは呼ばれません。
- `DispatchQueue.main.async` のブロックの中からアプリ自身のモーダルセッションを開始するアプリ（例えば、そこで `NSAlert` を実行する場合）は、そのセッションが開いている間メインキューを占有します。このライブラリの完了ハンドラーは、そのセッションが閉じるまで待ちます。
- クロージャーで大きなオブジェクトを強参照しないようにしてください。ライブラリは、リクエストが終わるまでクロージャーを保持します。

ダイアログを表示する方法は 2 つあり、サンプルの画面は両方をこの順で示しています。

- 種類ごとに 1 つの `show...` メソッド（`showDialog`、`showFileDialog`、`showMultiFileDialog`、`showFolderDialog`、`showMultiFolderDialog`、`showSaveFileDialog`、そして独自の `OpenDialogOptions` を渡す `showOpenDialog`）。1.x の API です。常にアプリケーションモーダルで、キャンセルできません。
- `show(_:presenter:requestBox:completion:)` は `DialogRequest` を受け取り、1 つの `Result<DialogAnswer, DialogError>` を報告します。キャンセルでき、ダイアログを表示する前に何を確認するかも指定できます。

`show...` メソッドは次のように報告します。

| メソッド | 成功 | 選ばずに閉じた場合 |
|---|---|---|
| `showDialog` | `DialogResult`: `buttonIndex`（0 から、`buttons` の順）、`buttonTitle`、`suppressionButtonState`、`isSuccess == true` | -（アラートはボタンでしか閉じません） |
| `showFileDialog`、`showMultiFileDialog`、`showFolderDialog`、`showMultiFolderDialog`、`showOpenDialog` | `OpenDialogResult`: `filePaths`、`fileCount`、`directoryURL`（パネルが閉じたときに表示していたディレクトリ）、`isCancelled == false`、`isSuccess == true` | `.success` で、`filePaths == []`、`fileCount == 0`、`directoryURL == ""`、`isCancelled == true` |
| `showSaveFileDialog` | `SaveDialogResult`: `filePath`、`fileCount == 1`、`directoryURL`（`filePath` のフォルダ）、`isCancelled == false`、`isSuccess == true` | `.success` で、`filePath == ""`、`fileCount == 0`、`directoryURL == ""`、`isCancelled == true` |

失敗は `.failure(DialogError)` です。ケースは [Presenter - 表示の前に確認すること](#presenter---表示の前に確認すること) を参照してください。

パネルで選ばれたパスは、プロセスが続く間、アプリが読み書きできます。サンドボックス化したアプリでも同じです（オープンパネルにはエンタイトルメント `com.apple.security.files.user-selected.read-only`、保存パネルには `com.apple.security.files.user-selected.read-write` が必要です）。ライブラリは、起動をまたいでアクセスを保持しません。

#### ShowDialog - 基本ダイアログ

- 3 つのボタン、ヘルプボタン、サプレッションチェックボックス、シンボルのアイコンを持つアラートを表示します。
- `buttons` には、少なくとも 1 つのボタンが必要で、既定のボタンは 1 つまでです。結果の `buttonIndex` は、`buttons` の順に 0 から数えます。
- `showsHelp: true` でヘルプボタンを表示します。押すと、アラートのモーダルセッションの中で、メインスレッドで `onHelp` が呼ばれます。アラートは開いたまま `onHelp` が戻るのを待つため、すぐに戻ってください。ヘルプボタンでは完了ハンドラーは呼ばれません。
- `accessoryView` は、メッセージの下に埋め込むビューです。Swift API にだけあります。

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "DialogSampleView")

let buttons = [
    // title: ボタンのテキストです。isDefault: 既定のボタン（Return）です。1 つまでです。
    // keyEquivalent: 1 文字のショートカットです。nil の場合、既定のボタンには Return を使います。
    DialogButton(title: "OK", isDefault: true),
    DialogButton(title: "Cancel", keyEquivalent: "\u{1b}"),
    DialogButton(title: "Delete", keyEquivalent: "d")
]

var options = DialogOptions(
    // アラートのスタイルです。.informational、.warning、.critical のいずれかです。
    alertStyle: .informational,
    // ボタンです。この順に並びます。少なくとも 1 つ必要です。
    buttons: buttons,
    // ヘルプボタンを表示します。既定値は false です。
    showsHelp: true,
    // サプレッションチェックボックスを表示します。既定値は false です。
    showsSuppressionButton: true,
    // チェックボックスのタイトルです。nil の場合はシステムのタイトルを使います。
    suppressionButtonTitle: "Don't show this again",
    // アプリのアイコンの代わりに表示するアイコンです（下の表を参照）。nil の場合はアプリのアイコンのままです。
    icon: IconConfiguration(
        type: .systemSymbol,
        value: "info.square.fill",
        renderingMode: .palette,
        colors: ["white", "systemblue", "systemblue"],
        size: 64,
        weight: .regular,
        scale: .medium
    ),
    // メッセージの下に置くビューです。既定値は nil です。
    accessoryView: nil
)
// ヘルプボタンが押されるたびに、メインスレッドで呼ばれます。アラートは開いたままです。
options.onHelp = {
    logger.debug("[ShowDialog] help pressed")
}

MacDialogManager.shared.showDialog(
    // タイトルです。空にはできません。
    title: "Hello from macOS",
    // タイトルの下のテキストです。nil の場合は表示しません。
    message: "This is a native macOS dialog!",
    options: options
) { result in
    // メインスレッドで 1 回呼ばれます。
    switch result {
    case .success(let dialogResult):
        // dialogResult.buttonIndex: "OK" は 0、"Cancel" は 1、"Delete" は 2 です。
        // dialogResult.buttonTitle: 押されたボタンのタイトルです。
        // dialogResult.suppressionButtonState: チェックボックスがチェックされていたかどうかです。
        logger.debug("[ShowDialog] button: \(dialogResult.buttonIndex, privacy: .public)")
    case .failure(let error):
        // 例えば、空のタイトルでは .invalidConfiguration、または .cancelledBySystem です。
        logger.error("[ShowDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/dialog/Example_MacDialogManager_ShowDialog.png" alt="Example_MacDialogManager_ShowDialog" width="400" />
</p>

`IconConfiguration` は、アラートのアプリのアイコンを置き換えます。`validateIconConfiguration()` で、使う前に確認できます。ライブラリも確認し、不正な場合は `.invalidConfiguration` で完了します（下の表を参照）。

| `type` | `value` | ほかのフィールド |
|---|---|---|
| `.systemSymbol` | SF Symbols の名前です。例: `"info.square.fill"`。必須です | `renderingMode` は必須です（`.monochrome`、`.hierarchical`、`.palette`、`.multicolor`）。`.palette` は 1〜3 個の `colors` を取り、`.hierarchical` は最初の 1 つを使います。色は `#RRGGBB`、または `"systemblue"` のようなシステムカラーの名前です。`size`（ポイント）、`weight`、`scale` は省略できます。アラートは `size` と `scale` を無視することがあります |
| `.filePath` | 画像ファイルのパスです。必須です | - |
| `.namedImage` | アプリのバンドルにある画像の名前です（`NSImage(named:)`）。必須です | - |
| `.appIcon` | 使いません | - |
| `.systemImage` | システムの画像の名前です。例: `"NSCaution"`。必須です | - |

1.x の Unity ブリッジが使っていた `IconConfiguration.from(json:)` は非推奨です。`IconConfiguration(type:value:renderingMode:colors:size:weight:scale:)` で値を作ってください。

#### ShowFileDialog - ファイル選択ダイアログ

- 1 つのファイルを選ぶオープンパネルを表示します。
- `allowedContentTypes` には、ドットを除いたファイル名の拡張子を渡します。`nil` の場合は絞り込みません。`directoryURL` は、パネルが最初に表示するフォルダです。`nil` の場合はシステムが選びます。

```swift
MacDialogManager.shared.showFileDialog(
    // パネルのタイトルです。空にはできません。
    title: "Select a file",
    // パネルに表示するテキストです。nil の場合は表示しません。
    message: "Please select a file to open.",
    // 許可するファイル名の拡張子です。nil の場合は絞り込みません。
    allowedContentTypes: ["txt", "png"],
    // 最初に表示するフォルダです。nil の場合はシステムが選びます。
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        if openResult.isCancelled {
            // 選ばずに閉じられました。filePaths は []、fileCount は 0 です。
        } else {
            // openResult.filePaths: 1 つのパスです。ログにはパスではなく個数を出します。
            logger.debug("[ShowFileDialog] files: \(openResult.fileCount, privacy: .public)")
        }
    case .failure(let error):
        logger.error("[ShowFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/dialog/Example_MacDialogManager_ShowFileDialog.png" alt="Example_MacDialogManager_ShowFileDialog" width="1000" />
</p>

#### ShowMultiFileDialog - 複数ファイル選択ダイアログ

- 1 つ以上のファイルを選ぶオープンパネルを表示します。

```swift
MacDialogManager.shared.showMultiFileDialog(
    title: "Select files",
    message: "Please select files to open.",
    allowedContentTypes: ["txt", "png"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 選ばれたファイルです。選ばずに閉じられた場合は [] です。
        // openResult.directoryURL: パネルが閉じたときに表示していたディレクトリです。
        logger.debug("[ShowMultiFileDialog] files: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/dialog/Example_MacDialogManager_ShowMultiFileDialog.png" alt="Example_MacDialogManager_ShowMultiFileDialog" width="1000" />
</p>

#### ShowFolderDialog - フォルダ選択ダイアログ

- 1 つのフォルダを選ぶオープンパネルを表示します。タイトルの既定値は `"Select Folder"` です。

```swift
MacDialogManager.shared.showFolderDialog(
    title: "Select a folder",
    message: "Please select a folder to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 1 つのフォルダです。選ばずに閉じられた場合は [] です。
        logger.debug("[ShowFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/dialog/Example_MacDialogManager_ShowFolderDialog.png" alt="Example_MacDialogManager_ShowFolderDialog" width="1000" />
</p>

#### ShowMultiFolderDialog - 複数フォルダ選択ダイアログ

- 1 つ以上のフォルダを選ぶオープンパネルを表示します。タイトルの既定値は `"Select Folders"` です。

```swift
MacDialogManager.shared.showMultiFolderDialog(
    title: "Select folders",
    message: "Please select folders to open.",
    directoryURL: nil
) { result in
    switch result {
    case .success(let openResult):
        // openResult.filePaths: 選ばれたフォルダです。選ばずに閉じられた場合は [] です。
        logger.debug("[ShowMultiFolderDialog] folders: \(openResult.fileCount, privacy: .public)")
    case .failure(let error):
        logger.error("[ShowMultiFolderDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/dialog/Example_MacDialogManager_ShowMultiFolderDialog.png" alt="Example_MacDialogManager_ShowMultiFolderDialog" width="1000" />
</p>

上の 4 つのメソッドが設定しないものは、`showOpenDialog(title:message:options:completion:)` に `OpenDialogOptions` で渡します。`canChooseFiles`、`canChooseDirectories`、`allowsMultipleSelection`、`showsHiddenFiles`、`canCreateDirectories`、`treatsFilePackagesAsDirectories`、`allowsOtherFileTypes`、`prompt`（確定ボタン。既定値は `"Choose"`）などです。

#### ShowSaveFileDialog - ファイル保存ダイアログ

- 保存パネルを表示します。タイトルの既定値は `"Save File"` です。空のタイトルは `.invalidConfiguration` で失敗します（2.0.0 から）。
- `nameFieldStringValue` は、提案するファイル名です。ライブラリは選ばれたパスを返すだけで、ファイルは書き込みません。

```swift
MacDialogManager.shared.showSaveFileDialog(
    title: "Save File",
    message: "Choose a destination",
    // 提案するファイル名です。nil の場合、欄は空のままです。
    nameFieldStringValue: "default",
    // 許可するファイル名の拡張子です。nil の場合は絞り込みません。
    allowedContentTypes: ["txt"],
    directoryURL: nil
) { result in
    switch result {
    case .success(let saveResult):
        if saveResult.isCancelled {
            // 選ばずに閉じられました。filePath は "" です。
        } else {
            // saveResult.filePath: 書き込む場所です。saveResult.directoryURL: そのフォルダです。
            logger.debug("[ShowSaveFileDialog] chosen")
        }
    case .failure(let error):
        logger.error("[ShowSaveFileDialog] error: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/dialog/Example_MacDialogManager_ShowSaveFileDialog.png" alt="Example_MacDialogManager_ShowSaveFileDialog" width="600" />
</p>

#### ShowQueuedDialogs - 1 つのリクエストに 1 つの結果

- `show(_:presenter:requestBox:completion:)` は 1 つの `DialogRequest` を表示し、`completion` をメインスレッドでちょうど 1 回、`Result<DialogAnswer, DialogError>` を渡して呼びます。
- 完了ハンドラーのない `show(_:presenter:requestBox:)` は `async throws(DialogError)` で、`DialogAnswer` を返します。`Task` をキャンセルしても、ダイアログはキャンセルされません。`RequestBox` を渡して `cancel(_:)` を呼んでください（[ShowDialogThenCancel - ダイアログをキャンセルする](#showdialogthencancel---ダイアログをキャンセルする) を参照）。
- サンプルは、1 回の操作で 2 つのアラートを要求します。2 つ目はライブラリのキューで待ち、1 つ目が閉じた後に開きます。

| リクエスト（`DialogRequest`） | 応答（`DialogAnswer`） |
|---|---|
| `.alert(title:message:style:buttons:suppression:icon:onHelp:)` | `.button(index:title:suppressionChecked:)`: `buttons` の中のボタンの位置（0 から）、そのタイトル、サプレッションチェックボックスがチェックされていたかどうか |
| `.openPanel(title:message:options:)` | `.openPanel(paths:directory:)`: 選ばずに閉じられた場合、`paths` は `[]`、`directory` は `""` です（失敗ではなく応答です） |
| `.savePanel(title:message:nameFieldStringValue:allowedContentTypes:directoryURL:)` | `.savePanel(path:)`: 選ばずに閉じられた場合、`path` は `nil` です |

- `style` は `DialogStyle`（`.informational`、`.warning`、`.critical`）です。`suppression: DialogSuppression(title:)` でサプレッションチェックボックスを表示し（`title: nil` の場合はシステムのタイトルを使います）、`onHelp` でヘルプボタンを表示します。`accessoryView` は `showDialog` でだけ使えます。
- リクエストの値はただのデータなので、リクエストはどのスレッドでも作れます。
- `DialogAnswer` と `DialogError` には、今後のバージョンでケースが増えることがあります。ライブラリは library evolution を有効にしてビルドしているため、その enum に対する `switch` には、すべてのケースを並べていても `@unknown default` の分岐が必要です。

```swift
import MacLibrary

let request = DialogRequest.alert(
    title: "Queued dialog 1",
    message: "Shown with the 2.0.0 API.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: nil
)

// 1 回の操作で 2 つのリクエスト: 2 つ目は 1 つ目が閉じた後に開きます。
for number in [1, 2] {
    let alert = DialogRequest.alert(title: "Queued dialog \(number)", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)
    MacDialogManager.shared.show(alert) { result in
        switch result {
        case .success(.button(let index, let title, let suppressionChecked)):
            // index: 0（"OK"）です。
            _ = (index, title, suppressionChecked)
        case .success(let answer):
            // ほかの種類のリクエストでは .openPanel または .savePanel です。
            print(answer)
        case .failure(let error):
            // error.errorCode: 1301〜1308 です。
            print(error.errorCode)
        }
    }
}

// async 版です。
Task {
    do {
        let answer = try await MacDialogManager.shared.show(request)
        switch answer {
        case .button(let index, _, _):
            print(index)
        case .openPanel(let paths, _):
            print(paths.count)
        case .savePanel(let path):
            print(path == nil)
        @unknown default:
            break
        }
    } catch {
        // error は DialogError です。
        print(error.errorCode)
    }
}
```

次の場合、リクエストは応答がないまま終わります。

| `DialogError` | `errorCode` | 返る場面 |
|---|---|---|
| `.invalidConfiguration(String)` | 1301 | 空のタイトル、2 つ以上の既定のボタン、または不正な `IconConfiguration`（[ShowDialog](#showdialog---基本ダイアログ) の表を参照）の場合です。値は問題を英語で説明します |
| `.noButtons` | 1302 | ボタンのないアラートの場合です |
| `.noPresenter` | 1303 | `presenter` が `.keyOrMainWindow` または `.window(_:)` で、ウィンドウが見つからなかった場合です |
| `.notForeground` | 1304 | `presenter` が `.foreground` で、アプリが前面になかった場合です |
| `.cancelled` | 1305 | `cancel(_:)` がリクエストを終わらせた場合です |
| `.cancelledBySystem` | 1306 | アプリまたはシステムが、ボタンも選択もないままダイアログのモーダルセッションを終わらせた場合です（`NSApp.abortModal()`、`NSApp.stopModal()`） |
| `.invalidRequest` | 1307 | 渡した `RequestBox` が、すでに別のリクエストで使われている場合です。最初のリクエストには影響しません |
| `.executionFailed(FailureDetail?)` | 1308 | ダイアログがライブラリの知らない値を返したか、システムが失敗した場合です。システムのエラーがある場合、詳細にそのドメインとコードが入ります |

- `DialogError` の `localizedDescription` は、ログ用の固定の英文です。そのまま利用者に見せないでください。ケースか `errorCode` で分岐してください。

#### ShowDialogThenCancel - ダイアログをキャンセルする

- `cancel(_:)` は、リクエストの `RequestBox` を受け取ります。完了ハンドラーはすぐに `.failure(.cancelled)` で呼ばれます。リクエストがまだ始まっていない場合も同じで、その後にリクエストの `onHelp` が呼ばれることはありません。すでに完了したリクエストは変わりません。
- `cancel(_:)` はどのスレッドからでも呼び出せ、メインスレッドを待ちません。完了ハンドラーは、メインキューではなくメインランループを通じてメインスレッドに届きます。そのため、アプリがメインキューのブロックの中から自身のモーダルセッションを実行している間も届きます。メインキューが届ける完了ハンドラーとの順序は決まっていません。
- ダイアログは自動的に閉じます（アプリが閉じる必要はありません）。キューで待っているリクエストは表示されず、開いているダイアログはすぐに閉じます。その上にアプリのモーダルセッションが開いている場合、ライブラリのダイアログはそのセッションが閉じるとすぐに閉じます。そのため、完了ハンドラーの後もしばらく見えたままのことがあります。
- ボックスを持っておくには、`RequestBox()` で作成して `requestBox` に渡します。ボックスは 1 つのリクエストのものです。2 つ目のリクエストに渡すと、そのリクエストは `.invalidRequest` で終わります。リクエストの開始前にキャンセルされたボックスを渡すと、リクエストは何も表示せずにすぐ `.cancelled` で終わります。
- サンプルは、ヘルプボタンが押されたときに、バックグラウンドのキューからリクエストをキャンセルします。

```swift
import MacLibrary

let box = RequestBox()
let request = DialogRequest.alert(
    title: "This dialog closes itself",
    message: "Press help to cancel it.",
    style: .informational,
    buttons: [DialogButton(title: "OK", isDefault: true)],
    suppression: nil,
    icon: nil,
    onHelp: {
        // ヘルプボタンで、バックグラウンドのキューからリクエストをキャンセルします。
        DispatchQueue.global().async {
            MacDialogManager.shared.cancel(box)
        }
    }
)
MacDialogManager.shared.show(request, requestBox: box) { result in
    // ボタンが押される前に cancel(_:) が呼ばれた場合は .failure(.cancelled)（1305）です。
    print(result)
}
```

#### ShowDialogWithTick - ダイアログの表示中のメインキュー

- このライブラリのダイアログが開いている間も、メインキューに積まれたブロックとメインアクターの処理は動き続けます。サンプルは `DispatchQueue.main.asyncAfter` から 0.1 秒ごとに自分のアラートがモーダルウィンドウかどうかを確かめ、アラートがまだ開いている間に `tick: during the dialog` と報告します。
- ダイアログが閉じるまでメインキューのすべてが待たされる 1.x の動きに頼っていたコードは、そうした処理がダイアログの表示中に動くこと（そして、その間に動くと想定していなかったコードに再入すること）を前提にする必要があります。

```swift
import AppKit
import MacLibrary

let title = "The main queue runs while this is open"
MacDialogManager.shared.show(.alert(title: title, message: "Shown with the 2.0.0 API.", style: .informational,
                                    buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil)) { result in
    print(result)
}

// アラートが開いている間に実行されます。NSApp.modalWindow はアラートのウィンドウです。
DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
    print(NSApp.modalWindow != nil)
}
```

#### ShowDialogUnderHostAlert - アプリ自身のアラートの下で

- サンプルは、ライブラリのアラートが表示されるのを待ち、その上に自身の `NSAlert` を開きます。0.5 秒後にバックグラウンドのキューからライブラリのリクエストをキャンセルし、自身のアラートは開いてから 5 秒後に、モーダルのランループモードに追加したタイマーで閉じます。
- ライブラリの完了ハンドラー（`.cancelled`）は、アプリのアラートがまだ開いている間、キャンセルの時点で届きます。ライブラリのアラートは、アプリのアラートが閉じるまでその下に残り、その後に閉じます。
- このライブラリのダイアログが、アプリのモーダルセッションを閉じることはありません。終わらせるのは自分のセッションだけです。

```swift
import AppKit
import MacLibrary

let box = RequestBox()
MacDialogManager.shared.show(.alert(title: "This dialog is cancelled under the app's alert", message: "Shown with the 2.0.0 API.",
                                    style: .informational, buttons: [DialogButton(title: "OK", isDefault: true)],
                                    suppression: nil, icon: nil, onHelp: nil),
                             requestBox: box) { result in
    // .failure(.cancelled) です。このとき、アプリ自身のアラートがまだモーダルウィンドウです。
    print(result)
}
runHostAlertWhenShown(cancelling: box)

// ライブラリのアラートは呼び出しが戻った後に表示されます。モーダルウィンドウになるまで待ちます。
@MainActor
func runHostAlertWhenShown(cancelling box: RequestBox) {
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) {
        guard NSApp.modalWindow != nil else {
            runHostAlertWhenShown(cancelling: box)
            return
        }
        runHostAlert(cancelling: box)
    }
}

// ライブラリのアラートの上に、アプリ自身のアラートを開きます。ライブラリのリクエストは 0.5 秒後に
// キャンセルされ、アプリのアラートは 5 秒後に、モーダルのランループモードのタイマーで閉じられます。
@MainActor
func runHostAlert(cancelling box: RequestBox) {
    let host = NSAlert()
    host.messageText = "The app's own alert"
    host.addButton(withTitle: "Close")
    DispatchQueue.global().asyncAfter(deadline: .now() + 0.5) {
        MacDialogManager.shared.cancel(box)
    }
    let closer = Timer(timeInterval: 5, repeats: false) { _ in
        MainActor.assumeIsolated { NSApp.stopModal() }
    }
    RunLoop.main.add(closer, forMode: .modalPanel)
    _ = host.runModal()
    closer.invalidate()
    // ライブラリのアラートは、このアラートが閉じた後に閉じます。
}
```

#### Presenter - 表示の前に確認すること

- `presenter` は `PresenterSelection` です。このライブラリのダイアログは、`presenter` が何であってもアプリケーションモーダルです。`presenter` が決めるのは、表示の前に何を確認するかだけです。`show...` メソッドは常に `.applicationModal` を使います。

| `presenter` | 表示の前に確認すること | 失敗したときのエラー |
|---|---|---|
| `.applicationModal`（既定値） | 何も確認しません。ウィンドウのないアプリ（メニューバーのアプリや、すべてのウィンドウを閉じた状態）でもダイアログを表示します | - |
| `.keyOrMainWindow` | アプリに、パネルでもモーダルセッションのウィンドウでもないキーウィンドウ（なければメインウィンドウ）があること | `.noPresenter` |
| `.foreground` | そのウィンドウがあり、アプリがアクティブで、ウィンドウが表示されていて、最小化されておらず、アクティブな Space にあること。C ABI は常にこれを使います | `.notForeground` |
| `.window(_:)` | クロージャーがウィンドウを返すこと。クロージャーはメインスレッドで 1 回呼ばれます | `.noPresenter` |

- 開いているダイアログは、アプリがバックグラウンドに移っても開いたままです。利用者は、アプリに戻った後に応答できます。

```swift
import MacLibrary

// アプリが前面にあるときだけ表示します。
MacDialogManager.shared.show(.savePanel(title: "Save File", message: "Choose a destination",
                                        nameFieldStringValue: "default", allowedContentTypes: ["txt"],
                                        directoryURL: nil),
                             presenter: .foreground) { result in
    if case .failure(.notForeground) = result {
        // アプリが前面にありませんでした。何も表示されていません。
    }
}
```

### C ABI

- 同じダイアログを、C と、C の関数を呼べる言語（C#、Dart、Rust など）から使うための API です。Swift のアプリは、代わりに `MacDialogManager` を呼び出してください。
- `mac-native-toolkit-capi-2.0.0.xcframework` と `mac-native-toolkit-2.0.0.xcframework` を、どちらも **Embed & Sign** で、同じバージョンのものを埋め込みます。C ABI は Swift API を呼び出すためです。`<MacLibraryCApi/NativeToolkitC/Dialog.h>` を include するか、`dist/1.15.0/mac/include` をヘッダー検索パスに加えて `<NativeToolkitC/Dialog.h>` を include します。必要な条件と追加の手順はマニュアルトップの [対応プラットフォーム: macOS](index.ja.md#対応プラットフォーム-macos-arm64-x86_64) に、すべての機能に共通する規則は同じくマニュアルトップの [C ABI](index.ja.md#c-abi-2) にあります。
- ヘッダーは素の C99 で、`<stddef.h>` と `<stdint.h>` 以外を include しません。文字列は NUL 終端の UTF-8 で、厳密に検査されます。不正な UTF-8 は拒否されます。メッセージが `NULL` の場合は表示されません。タイトルが `NULL` の場合は空として渡され、空のタイトルは `NTK_DIALOG_ERROR_INVALID_PARAMETER` で完了します。
- 要求の構造体は 0 で埋め、`struct_size` に自身の `sizeof` を入れます。0 が既定値で、`reserved` フィールドは 0 のままにする必要があります。タイトルを入れ、ほかのフィールドを 0 で埋めたオープンパネルのリクエストは、1 つのファイルを選びます。すべて 0 で埋めたリクエストはタイトルが空のため、`NTK_DIALOG_ERROR_INVALID_PARAMETER` で完了します。フラグは `uint8_t` で、0 が偽、それ以外の値が真です。
- C ABI は非同期のみです。どの関数もどのスレッドからでも呼び出せ、メインスレッドを待つことはありません。戻り値は、リクエストが受け付けられたかどうかだけを示します。呼び出しの時点で拒否された場合、コールバックは呼ばれず、`release`（`NULL` でない場合）は呼び出しが戻る前に呼び出し元のスレッドで呼ばれます。
- 受け付けられたリクエストはメインスレッドでちょうど 1 回完了し、その後に `release` がちょうど 1 回呼ばれます。どちらも、リクエストを開始した呼び出しの中では実行されません。メインスレッド以外から呼び出した場合は、その呼び出しが戻る前に完了が届くことがあるため、完了とリクエストは `user_data` で対応付けてください。`*out_request_id` は、関数が戻る前に書き込まれます。
- C ABI がダイアログを表示するのは、アプリが前面にある間だけです（Swift API の `.foreground`）。つまり、アプリがアクティブで、そのキーウィンドウ（なければメインウィンドウ）が表示されていて、最小化されておらず、アクティブな Space にある場合です。それ以外の場合、リクエストは `NTK_DIALOG_ERROR_NOT_FOREGROUND` で完了します。ウィンドウのないアプリ（メニューバーのアプリ）は、C ABI ではダイアログを表示できません。Swift API の既定値の `.applicationModal` なら表示できます。
- Swift API と同じく、ダイアログはアプリケーションモーダルで、ライブラリのキューで待ちます。ダイアログが開いている間も、ほかのリクエストの完了、イベント、`release` はメインスレッドに届き続けます。コールバックから別のダイアログを開始することもでき、そのダイアログはこのダイアログが閉じた後に開きます。
- アラートのヘルプボタンは、同じリクエストの完了より前に、メインスレッドで `help`（`NULL` でない場合）を 0 回以上呼びます。アラートは開いたままです。完了の後に呼ばれることはありません。
- コールバックに渡される `ntk_dialog_result` は受け取った側が所有し、コールバックの中またはその後に、どのスレッドからでも `ntk_dialog_result_free` で解放します。エラーが `NTK_DIALOG_ERROR_NONE` でない場合は `NULL` です。結果を読む関数は結果の中を指すポインターを返し、それは結果を解放するまで有効です。`out_size` は `NULL` で構いません。`ntk_dialog_result_free(NULL)` は何もしません。macOS では、`system_code` と `ntk_last_system_code()` は常に 0 です。
- リクエスト ID は `uint64_t` で、再利用されません。`ntk_dialog_cancel` はどのスレッドからでも ID を受け取り、待たずに `NTK_DIALOG_ERROR_NONE` を返します。不明な ID やすでに完了したリクエストは無視します。キャンセルされたリクエストは、メインキューではなくメインランループを通じて、メインスレッドですぐに `NTK_DIALOG_ERROR_CANCELED` で完了します。アプリのモーダルセッションが開いている間も同じです。ダイアログ自体は Swift API と同じように閉じます。その上にアプリのモーダルセッションが開いている場合、ダイアログはそのセッションが閉じるまで画面に残ります。
- アプリの `NSApp.abortModal()` または `NSApp.stopModal()` で閉じられたダイアログは、`NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` で完了します。ダイアログのウィンドウを閉じても、ダイアログは終わりません。
- コールバックでメインスレッドを長くブロックしたり、例外（C++、Objective-C、Rust の panic、C# の例外）を外に漏らしたりしないでください。
- パネルで選ばれたパスは、サンドボックスの有無にかかわらず、プロセスが続く間読み書きできます（エンタイトルメントは [MacDialogManager](#macdialogmanager) を参照）。

#### アラート

アラートでは、`ntk_dialog_result_answer_kind` は `NTK_DIALOG_ANSWER_BUTTON` です。`ntk_dialog_result_button_index` は、押されたボタンの `buttons` の中の位置（0 から）です。応答の種類は今後のバージョンで増えることがあるため、`default` の分岐を書いてください。

```c
static void NTK_CALL on_alert_help(void* user_data, uint64_t request_id)
{
    /* ヘルプボタンが押されるたびに、メインスレッドで呼ばれます。アラートは開いたままです。 */
    (void)user_data; (void)request_id;
}

static void NTK_CALL on_alert_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    /* メインスレッドで、受け付けたリクエストごとに 1 回呼ばれます。macOS では system_code は常に 0 です。 */
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        /* result は NULL です。ntk_dialog_cancel の後は CANCELED、アプリがモーダルセッションを
           終わらせた場合は CANCELED_BY_SYSTEM、アプリが前面になかった場合は NOT_FOREGROUND、
           空のタイトルや 2 つ以上の既定のボタンでは INVALID_PARAMETER です。 */
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_BUTTON: {
        int32_t index = ntk_dialog_result_button_index(result);              /* "OK" では 0 */
        size_t size = 0;
        const char* title = ntk_dialog_result_button_title(result, &size);   /* "OK" */
        int32_t suppressed = ntk_dialog_result_suppression_checked(result);  /* チェックされていた場合は 1 */
        (void)index; (void)title; (void)suppressed;
        break;
    }
    default:
        break;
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

ntk_dialog_alert_button buttons[3];
memset(buttons, 0, sizeof(buttons));
buttons[0].struct_size = (uint32_t)sizeof(buttons[0]);
buttons[0].title = "OK";
buttons[0].is_default = 1;                        /* 既定のボタン（Return） */
buttons[1].struct_size = (uint32_t)sizeof(buttons[1]);
buttons[1].title = "Cancel";
buttons[1].key_equivalent = "\x1b";               /* Escape */
buttons[2].struct_size = (uint32_t)sizeof(buttons[2]);
buttons[2].title = "Delete";
buttons[2].key_equivalent = "d";

const char* const colors[] = { "white", "systemblue", "systemblue" };
ntk_dialog_icon icon;
memset(&icon, 0, sizeof(icon));
icon.struct_size = (uint32_t)sizeof(icon);
icon.kind = NTK_DIALOG_ICON_SYSTEM_SYMBOL;
icon.value = "info.square.fill";
icon.rendering_mode = NTK_DIALOG_ICON_RENDERING_PALETTE;  /* シンボルにはレンダリングモードが必要です */
icon.colors = colors;
icon.color_count = 3;                             /* PALETTE では 1〜3 */
icon.point_size = 64.0;                           /* 0 の場合: 既定値 */
icon.weight = NTK_DIALOG_ICON_WEIGHT_REGULAR;     /* 0 の場合: 既定値 */
icon.scale = NTK_DIALOG_ICON_SCALE_MEDIUM;        /* 0 の場合: 既定値 */

ntk_dialog_alert_request alert;
memset(&alert, 0, sizeof(alert));
alert.struct_size = (uint32_t)sizeof(alert);
alert.title = "Hello from macOS";                 /* 空にはできません */
alert.message = "This is a native macOS dialog!"; /* NULL の場合: メッセージなし */
alert.style = NTK_DIALOG_STYLE_INFORMATIONAL;
alert.buttons = buttons;
alert.button_count = 3;                           /* 1 以上 */
alert.icon = &icon;                               /* NULL の場合: アプリのアイコン */
alert.show_suppression = 1;
alert.suppression_title = "Don't show this again"; /* NULL の場合: システムのタイトル */

uint64_t request_id = 0;
ntk_dialog_error error = ntk_dialog_show_alert_async(&alert, &on_alert_help, &on_alert_result, NULL,
                                                     &release_user_data, &request_id);
if (error != NTK_DIALOG_ERROR_NONE) {
    /* 拒否されました。コールバックは呼ばれず、release_user_data はすでに実行されています。 */
    return;
}

/* 後で、どのスレッドからでも: リクエストは NTK_DIALOG_ERROR_CANCELED で完了し、アラートが
   閉じます。完了済みの ID や不明な ID では何も起きません。 */
ntk_dialog_cancel(request_id);
```

#### オープンパネルと保存パネル

選ばずに閉じられたパネルはエラーではありません。リクエストは `NTK_DIALOG_ERROR_NONE` で完了し、オープンパネルでは `ntk_dialog_result_path_count` が 0、保存パネルでは `ntk_dialog_result_save_path` が `NULL` です。`ntk_dialog_result_directory` は、オープンパネルではパネルが閉じたときに表示していたディレクトリ、保存パネルでは選ばれたパスのフォルダです。選ばずに閉じられたパネルでは `""` で、`NULL` になるのはアラートだけです。`allowed_types` には、ドットを除いたファイル名の拡張子を入れます。`NULL` と 0 では絞り込みません。`directory` が `NULL` の場合は、最初のフォルダをシステムが選びます。`""` は拒否されます。

```c
static void NTK_CALL on_panel_result(void* user_data, uint64_t request_id, ntk_dialog_error error,
                                     uint32_t system_code, ntk_dialog_result* result)
{
    (void)user_data; (void)request_id; (void)system_code;
    if (error != NTK_DIALOG_ERROR_NONE) {
        return;
    }
    switch (ntk_dialog_result_answer_kind(result)) {
    case NTK_DIALOG_ANSWER_OPEN_PANEL: {
        size_t count = ntk_dialog_result_path_count(result);   /* 0 の場合: 選ばずに閉じられました */
        for (size_t i = 0; i < count; ++i) {
            size_t size = 0;
            const char* path = ntk_dialog_result_path_at(result, i, &size);   /* UTF-8 */
            (void)path;
        }
        const char* directory = ntk_dialog_result_directory(result, NULL);
        (void)directory;
        break;
    }
    case NTK_DIALOG_ANSWER_SAVE_PANEL: {
        const char* path = ntk_dialog_result_save_path(result, NULL);   /* NULL の場合: 選ばずに閉じられました */
        (void)path;
        break;
    }
    default:
        break;
    }
    ntk_dialog_result_free(result);
}

/* --- オープンパネル: ファイル ----------------------------------------- */
const char* const types[] = { "txt", "png" };

ntk_dialog_open_panel_request open;
memset(&open, 0, sizeof(open));
open.struct_size = (uint32_t)sizeof(open);
open.title = "Select files";
open.message = "Please select files to open.";
open.choose = NTK_DIALOG_CHOOSE_FILES;            /* 0 の場合: ファイル */
open.allows_multiple = 1;                         /* 0 の場合: 1 つのファイル */
open.allowed_types = types;
open.allowed_type_count = 2;
open.directory = NULL;                            /* NULL の場合: システムが選びます */

ntk_dialog_error error = ntk_dialog_show_open_panel_async(&open, &on_panel_result, NULL, NULL, NULL);

/* --- オープンパネル: 1 つのフォルダ ----------------------------------- */
ntk_dialog_open_panel_request folder;
memset(&folder, 0, sizeof(folder));
folder.struct_size = (uint32_t)sizeof(folder);
folder.title = "Select a folder";
folder.message = "Please select a folder to open.";
folder.choose = NTK_DIALOG_CHOOSE_DIRECTORIES;

error = ntk_dialog_show_open_panel_async(&folder, &on_panel_result, NULL, NULL, NULL);

/* --- 保存パネル ------------------------------------------------------- */
const char* const save_types[] = { "txt" };

ntk_dialog_save_panel_request save;
memset(&save, 0, sizeof(save));
save.struct_size = (uint32_t)sizeof(save);
save.title = "Save File";
save.message = "Choose a destination";
save.name_field = "default";                      /* NULL の場合: 空の名前 */
save.allowed_types = save_types;
save.allowed_type_count = 1;

/* out_request_id は NULL で構いません。その場合、リクエストはキャンセルできません。 */
error = ntk_dialog_show_save_panel_async(&save, &on_panel_result, NULL, NULL, NULL);
```

| エラー | 返り値 / 完了 | 意味 |
|---|---|---|
| `NTK_DIALOG_ERROR_NONE` | 両方 | 受け付けた、または応答があった（選ばずに閉じられたパネルも含みます） |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 返り値 | `NULL` のリクエストやコールバック、不正な UTF-8、2.0.0 のサイズ未満の `struct_size`、0 でない予約フィールド、ボタンがない、またはタイトルのないボタン、範囲外のスタイル・アイコンの種類（0 を含む）・レンダリングモード・ウェイト・スケール・`choose`、負または有限でない `point_size`、個数が 0 でないのに `NULL` の配列、`show_suppression` が 0 なのに指定した `suppression_title`、または `""` の `directory` です |
| `NTK_DIALOG_ERROR_INVALID_PARAMETER` | 完了 | 空のタイトル（`NULL` のタイトルを含む）、2 つ以上の既定のボタン、または不正なアイコン（レンダリングモードのないシンボルや、1〜3 個の色を持たないパレットなど）です（`DialogError.invalidConfiguration`） |
| `NTK_DIALOG_ERROR_NOT_SUPPORTED` | 返り値 | このライブラリが知らない 0 以外のフィールドを持つ、新しい `struct_size` です |
| `NTK_DIALOG_ERROR_CANCELED` | 完了 | `ntk_dialog_cancel`（`DialogError.cancelled`） |
| `NTK_DIALOG_ERROR_CANCELED_BY_SYSTEM` | 完了 | アプリがダイアログのモーダルセッションを終わらせました（`DialogError.cancelledBySystem`） |
| `NTK_DIALOG_ERROR_NOT_FOREGROUND` | 完了 | ダイアログを表示しようとしたときに、アプリが前面にありませんでした（`DialogError.notForeground`） |
| `NTK_DIALOG_ERROR_SHOW_FAILED` | 完了 | ダイアログがライブラリの知らない値を返したか、システムが失敗しました（`DialogError.executionFailed`） |

`NTK_DIALOG_ERROR_NOT_INITIALIZED`、`NTK_DIALOG_ERROR_UNKNOWN`、`NTK_DIALOG_ERROR_OUT_OF_MEMORY`、`NTK_DIALOG_ERROR_HOST_START_FAILED` はすべてのプラットフォーム向けに宣言されていますが、macOS では返りません。

| Swift API | C ABI |
|---|---|
| `show(.alert(...), presenter: .foreground)`、`showDialog` | `ntk_dialog_show_alert_async` |
| `show(.openPanel(...), presenter: .foreground)`、`showFileDialog`、`showMultiFileDialog`、`showFolderDialog`、`showMultiFolderDialog` | `ntk_dialog_show_open_panel_async`（`choose`、`allows_multiple`） |
| `show(.savePanel(...), presenter: .foreground)`、`showSaveFileDialog` | `ntk_dialog_show_save_panel_async` |
| `cancel(_:)` | `ntk_dialog_cancel` |
| `onHelp` | `ntk_dialog_show_alert_async` の `help` コールバック |
| `DialogAnswer` | `ntk_dialog_result_answer_kind` |
| `DialogAnswer.button(index:title:suppressionChecked:)` | `ntk_dialog_result_button_index`、`ntk_dialog_result_button_title`、`ntk_dialog_result_suppression_checked` |
| `DialogAnswer.openPanel(paths:directory:)` | `ntk_dialog_result_path_count`、`ntk_dialog_result_path_at`、`ntk_dialog_result_directory` |
| `DialogAnswer.savePanel(path:)` | `ntk_dialog_result_save_path` |
| - | `ntk_dialog_result_free` |

Swift API には、C ABI にないものがあります。`accessoryView`、C のオープンパネルのリクエストにない `OpenDialogOptions`（C のリクエストにあるのは、何を選ぶか、`allows_multiple`、`allowed_types`、`directory` です。`showsHiddenFiles`、`canCreateDirectories`、`canSelectHiddenExtension`、`treatsFilePackagesAsDirectories`、`allowsOtherFileTypes`、`resolvesAliases`、`isExtensionHidden`、`prompt` は Swift にだけあります）、前面にウィンドウがないアプリでのダイアログ（`.applicationModal`）、そして確認するウィンドウの指定（`.keyOrMainWindow`、`.window(_:)`）です。
