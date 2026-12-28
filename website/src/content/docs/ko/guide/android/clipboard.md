---
title: "Clipboard 기능 (Android)"
sidebar:
  label: "Clipboard 기능"
  order: 10
translation:
  intro: "a5381f63"
---

Android 12 (API 31) 이상의 시스템 클립보드(`ClipboardManager`)입니다. Android 라이브러리는 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱은 Kotlin API를 사용합니다.

| API | 이름 | 헤더 / 패키지 | 산출물 |
|---|---|---|---|
| Kotlin API | `AndroidClipboardManager` | `com.jonghyunkim.nativetoolkit.clipboard` | `android-native-toolkit-{{lib.android}}.aar` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `android-native-toolkit-capi-{{lib.android}}.aar` |

- 최소 SDK: Android 12 (API 31)
- 민감한 콘텐츠 미리보기 억제: Android 13 (API 33) 이상
- 지원 범위: 복사(일반 텍스트, HTML, URI, 여러 텍스트), 민감 정보 복사, 읽기, 메타데이터 확인, 지우기, 클립보드 변경 감시입니다.

Android 라이브러리 2.0.0에서는 Kotlin 패키지가 `android.library.*`에서 `com.jonghyunkim.nativetoolkit.*`로 바뀌었습니다. 1.x 기준으로 작성한 코드는 그대로는 컴파일되지 않습니다. [Android 라이브러리를 2.0.0으로 마이그레이션](migrate-2-0.md)을 참고하세요.

<!-- id: androidclipboardmanager src: 6365c89c -->
## AndroidClipboardManager

`AndroidClipboardManager`는 클립보드의 진입점입니다. `getInstance(context)`는 프로세스에 하나뿐인 인스턴스를 반환합니다. Application Context만 보관하므로 어떤 `Context`를 전달해도 됩니다.

```kotlin
import com.jonghyunkim.nativetoolkit.clipboard.AndroidClipboardManager
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent

// 샘플 앱처럼 컴포저블 안에서 가져옵니다. 그 밖의 위치에서는 getInstance를 직접 호출합니다.
val context = LocalContext.current
val clipboardManager = remember(context) { AndroidClipboardManager.getInstance(context) }
```

복사, 읽기, 확인, 지우기 작업은 동기입니다. 결과를 반환하거나 `ClipboardDomainError`를 발생시킵니다([에러 처리](#error-handling) 참고). 1.x의 진입점인 `ClipboardUseCases(context)`와 `ClipboardChangeMonitor`는 3.0.0부터 사용 중단되었습니다. 계속 동작하지만 이후의 메이저 버전에서 제거됩니다. [Android 라이브러리를 3.0.0으로 마이그레이션](migrate-3-0.md)을 참고하세요. C ABI도 `AndroidClipboardManager`를 호출합니다.

<!-- id: threads-and-callbacks src: 13ef6c57 -->
### 스레드와 콜백

| 작업 | 스레드 |
|---|---|
| `copyPlainText`, `copyHtmlText`, `copyUri`, `copyMultipleText`, `clear`, `read`, `hasClip`, `getDescription`, `errorCodeOf` | 모든 스레드에서 호출할 수 있습니다. 호출한 스레드에서 실행되며, 시스템 호출이 반환되면 반환합니다 |
| `startObserving`, `stopObserving`, `isObserving` | 메인 스레드 전용입니다. 다른 스레드에서는 `IllegalStateException`이 발생합니다 |
| `changes.addListener`, `EventHub.Registration.remove` | 메인 스레드 전용입니다. 다른 스레드에서는 `IllegalStateException`이 발생합니다 |
| `changes`의 리스너 | 메인 스레드에서 호출됩니다. 리스너가 던진 예외는 잡아서 로그로 남기며, 다른 리스너는 그대로 호출됩니다 |

<!-- id: setup src: 0ecddf15 -->
## 설정

<!-- id: gradle-dependency src: db9e8a79 -->
### Gradle 의존성

`dist/{{release}}/android/`에는 AAR과, 이를 POM과 함께 담은 파일 기반 Maven 저장소 `m2/`가 있습니다. `m2/`에서 라이브러리를 해석하는 방법을 권장합니다. Gradle이 라이브러리가 의존하는 androidx 라이브러리도 함께 해석하기 때문입니다.

**settings.gradle.kts:**

```kotlin
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        // dist/{{release}}/android/m2를 프로젝트에 복사한 것
        maven { url = uri("third_party/native-toolkit-m2") }
    }
}
```

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation("io.github.kimjh4941:android-native-toolkit:{{lib.android}}")
}
```

대신 `android-native-toolkit-{{lib.android}}.aar`를 파일로 추가하면 Gradle이 그 의존성을 알 수 없으므로 직접 선언해야 합니다. 두 방법의 절차, 의존성 목록, 라이브러리가 매니페스트에 추가하는 권한은 [라이브러리 통합 방법](index.md)에 정리되어 있습니다.

| 요구 사항 | 값 |
|---|---|
| `minSdk` | 31 이상 |
| `compileSdk` | 36 이상 |
| Kotlin 컴파일러(Kotlin에서 호출하는 경우) | 2.1 이상 |

라이브러리는 초기화 처리를 androidx.startup(`InitializationProvider`)에 등록합니다. 클립보드는 이에 의존하지 않습니다. androidx.startup을 비활성화한 앱에서도 클립보드 작업은 모두 동작합니다. 그런 앱은 다른 기능을 위해 `LibraryRuntime.ensureInitialized(activity)`(`com.jonghyunkim.nativetoolkit.common.runtime`)에 현재 Activity를 전달해 라이브러리를 초기화합니다. [라이브러리 통합 방법](index.md)을 참고하세요.

클립보드에는 권한도 매니페스트 설정도 필요하지 않습니다. `content://` URI를 복사하려면([URI 복사](#copy-uri) 참고) 그 파일을 제공할 수 있는 `FileProvider`가 필요합니다. 샘플 앱은 라이브러리가 Share 기능을 위해 선언한 것을 재사용합니다. 그 authority는 `<applicationId>.native_toolkit.share.fileprovider`이며, 앱의 files, cache, 외부 files 디렉터리를 제공합니다. 자체 프로바이더를 쓰려는 앱은 `FileProvider`의 서브클래스(예: `class ClipboardFileProvider : FileProvider()`)를 자체 authority로 선언합니다. `androidx.core.content.FileProvider` 자체를 다시 선언하면 매니페스트 병합에서 라이브러리의 항목과 충돌합니다.

<!-- id: copy src: 8c6bef2c -->
## 복사

복사할 때마다 클립보드 전체가 하나의 클립으로 바뀝니다. 모든 `ClipContent`는 선택 사항인 `label`(기본값 `""`)과 `isSensitive`(기본값 `false`, [복사 - 민감 정보](#copy-sensitive) 참고)를 받습니다.

<!-- id: copy-plain-text src: 18b68c3b -->
### 일반 텍스트 복사

```kotlin
try {
    clipboardManager.copyPlainText(
        ClipContent.PlainText(text = "Hello from native-toolkit", label = "sample")
    )
} catch (e: ClipboardDomainError) {
    // 에러 처리(에러 처리 절 참고)
}
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainText.webp" alt="Example_ClipboardSampleScreen_CopyPlainText" width="400" />
</p>

<!-- id: copy-plain-text-empty src: 8a5d7180 -->
### 일반 텍스트 복사（빈 문자열）

빈 문자열은 허용되며 예외가 발생하지 않습니다.

```kotlin
clipboardManager.copyPlainText(ClipContent.PlainText(text = ""))
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainTextEmpty.webp" alt="Example_ClipboardSampleScreen_CopyPlainTextEmpty" width="400" />
</p>

<!-- id: copy-html-text src: 38612510 -->
### HTML 텍스트 복사

`htmlText`는 비어 있으면 안 됩니다(`ClipboardDomainError.EmptyContent`). `plainText`는 HTML을 지원하지 않는 앱이 붙여넣는 일반 텍스트 대체 값입니다.

```kotlin
clipboardManager.copyHtmlText(
    ClipContent.HtmlText(plainText = "Hello", htmlText = "<b>Hello</b>")
)
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_CopyHtmlText.webp" alt="Example_ClipboardSampleScreen_CopyHtmlText" width="400" />
</p>

<!-- id: copy-uri src: 823a70ba -->
### URI 복사

URI 문자열을 복사합니다. `content`와 `file` 스킴만 허용되며, 빈 URI나 그 외 스킴은 `ClipboardDomainError.InvalidUri`를 발생시킵니다. 붙여넣는 앱이 파일을 읽을 수 있도록 `FileProvider`의 `content://` URI를 사용하세요.

샘플 앱은 백그라운드 스레드에서 파일을 쓴 뒤 그 URI를 복사합니다.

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
            // 에러 처리(에러 처리 절 참고)
        }
    }
}
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_CopyUri.webp" alt="Example_ClipboardSampleScreen_CopyUri" width="400" />
</p>

<!-- id: copy-multiple-text src: cdf8085a -->
### 여러 텍스트 복사

여러 일반 텍스트를 하나의 클립에 담습니다(하나의 `ClipData`에 텍스트마다 항목 하나를 저장합니다). 리스트는 비어 있으면 안 됩니다(`ClipboardDomainError.EmptyItemList`).

```kotlin
clipboardManager.copyMultipleText(
    ClipContent.MultipleText(texts = listOf("first", "second", "third"))
)
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_CopyMultipleText.webp" alt="Example_ClipboardSampleScreen_CopyMultipleText" width="400" />
</p>

<!-- id: copy-sensitive src: 1eeaef52 -->
## 복사 - 민감 정보

`isSensitive = true`를 지정하면 복사한 내용을 민감 정보(비밀번호, 일회용 코드 등)로 표시할 수 있습니다. 라이브러리는 클립에 `ClipDescription.EXTRA_IS_SENSITIVE`를 설정합니다.

- Android 13 (API 33) 이상에서는 시스템 표준 복사 확인 UI가 콘텐츠 미리보기를 억제합니다.
- Android 12L (API 32) 이하에서는 시스템 확인 UI 자체가 없으므로, 복사 후 직접 피드백(`Toast` 등)을 표시해야 합니다.

<!-- id: copy-sensitive-text src: 6007ea59 -->
### 민감 정보 텍스트 복사

```kotlin
clipboardManager.copyPlainText(
    ClipContent.PlainText(text = "P@ssw0rd-sample", isSensitive = true)
)

if (Build.VERSION.SDK_INT <= Build.VERSION_CODES.S_V2) {
    Toast.makeText(context, "Copied (sensitive)", Toast.LENGTH_SHORT).show()
}
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_CopySensitiveText.webp" alt="Example_ClipboardSampleScreen_CopySensitiveText" width="400" />
</p>

<!-- id: read-inspect src: cbaa9c6c -->
## 읽기 / 확인

<!-- id: read-clipboard src: 5b6acd18 -->
### 클립보드 읽기

빈 클립보드는 **정상 케이스**이며 에러가 아닙니다. `read()`는 `null`을 반환합니다.

Android 10부터는 입력 포커스를 가진 앱(또는 기본 키보드)만 클립보드를 읽을 수 있습니다. 포커스가 없을 때, 예를 들어 창이 아직 포커스를 얻기 전에는 시스템이 아무것도 돌려주지 않으며 `read()`도 `null`을 반환합니다. 빈 클립보드와 구별할 수 없습니다. 샘플 앱처럼 사용자 작업에 응답해 읽으세요. `ClipboardDomainError.ReadNotAllowed`는 시스템이 `SecurityException`으로 읽기를 거부한 경우에만 발생합니다.

```kotlin
try {
    val result = clipboardManager.read()
    if (result != null) {
        // result.label, result.mimeTypes
        // result.items: 각 항목의 text / htmlText / uri / coercedText
    } else {
        // 클립보드가 비어 있음(정상)이거나 앱에 입력 포커스가 없음
    }
} catch (e: ClipboardDomainError) {
    // 에러 처리(에러 처리 절 참고)
}
```

각 `ClipItemData`에는 `text`, `htmlText`, `uri`가 있으며, 항목이 그것을 갖고 있지 않으면 각각 `null`입니다. `coercedText`는 가능한 범위에서 일반 텍스트로 만든 형태(텍스트, 없으면 URI 문자열)입니다. `coercedText`는 `content://` URI를 해석해 그 내용을 읽지 않습니다.

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_ReadClipboard.webp" alt="Example_ClipboardSampleScreen_ReadClipboard" width="400" />
</p>

<!-- id: has-clip src: af6707a7 -->
### 데이터 존재 여부 확인

```kotlin
val hasClip: Boolean = clipboardManager.hasClip()
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_HasClip.webp" alt="Example_ClipboardSampleScreen_HasClip" width="400" />
</p>

<!-- id: get-description src: 1a1dfbda -->
### 메타데이터 가져오기

클립 본문에 접근하지 않고 메타데이터만 읽습니다(Android 12 이상의 "클립보드에서 붙여넣었습니다" 접근 알림을 피할 수 있습니다). 클립보드가 비어 있을 때도 `null`(정상 케이스)을 반환합니다.

```kotlin
val info = clipboardManager.getDescription()
if (info != null) {
    // info.label, info.mimeTypes
    // info.isStyledText: 서식이 있는(리치) 텍스트인지 여부
    // info.classificationStatus: ClipDescription.CLASSIFICATION_* 원시 값. 가져올 수 없으면 null
}
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_GetDescription.webp" alt="Example_ClipboardSampleScreen_GetDescription" width="400" />
</p>

<!-- id: clear src: c0989b3d -->
## 지우기

<!-- id: clear-clipboard src: c6c59bad -->
### 클립보드 지우기

```kotlin
clipboardManager.clear()
```

<p align="center">
    <img src="/images/android/clipboard/Example_ClipboardSampleScreen_ClearClipboard.webp" alt="Example_ClipboardSampleScreen_ClearClipboard" width="400" />
</p>

<!-- id: observe src: e2fb6524 -->
## 변경 감시

클립보드 감시는 프로세스에 하나이며, `changes`의 모든 리스너(와 C ABI의 리스너)가 공유합니다. 감시와 리스너 등록은 별개입니다.

- `startObserving()`과 `stopObserving()`은 하나뿐인 시스템 리스너를 시작하고 중지합니다. 둘 다 이미 그 상태라면 아무것도 하지 않습니다. 상태는 `isObserving()`으로 확인할 수 있습니다.
- `changes.addListener`는 리스너를 추가하고 그 `EventHub.Registration`을 반환합니다. 리스너는 감시 중일 때만 변경을 받습니다. 등록된 리스너가 하나도 없는 동안 도착한 변경은 버려집니다.
- 리스너를 제거해도 감시는 멈추지 않으며, 감시를 중지하면 모든 리스너에 대해 멈춥니다.

이들은 모두 메인 스레드 전용이며, 리스너도 메인 스레드에서 호출됩니다. 감시는 앱이 포그라운드에 있는 동안에만 확실히 동작합니다. 앱에 입력 포커스가 없는 동안에는 시스템이 변경을 알리지 않습니다(Android 10 이상).

<!-- id: start-observing src: 28d138a9 -->
### 감시 시작

샘플 앱에서는 클립보드 화면만 감시하므로 이 화면이 감시를 소유합니다. 화면이 표시될 때 리스너를 추가하고, 버튼으로 감시를 시작하며, 닫힐 때 리스너 제거와 감시 중지를 모두 수행합니다.

```kotlin
// 이 화면이 감시를 소유합니다. 표시되어 있는 동안 변경이 메인 스레드로 도착합니다.
DisposableEffect(clipboardManager) {
    val registration = clipboardManager.changes.addListener { _, _ ->
        changeCount++
        statusText = "Clipboard changed ($changeCount)"
    }
    onDispose {
        registration.remove()
        // 이 화면이 감시의 유일한 소유자이기 때문에 중지합니다.
        clipboardManager.stopObserving()
    }
}

clipboardManager.startObserving()
val isObserving: Boolean = clipboardManager.isObserving()
```

리스너의 두 번째 인수는 그 리스너 자신의 `Registration`이므로, 리스너는 실행 중에 자신을 제거할 수 있습니다. 시스템 `ClipboardManager`를 가져올 수 없으면 `startObserving()`은 시작하지 않으며 `isObserving()`은 `false`로 남습니다.

<!-- id: stop-observing src: 303301fb -->
### 감시 중지

```kotlin
clipboardManager.stopObserving()
```

구독하는 쪽은 각자 해제될 때 자신의 리스너를 제거합니다. 중지는 사정이 다릅니다. 감시는 프로세스에 하나이므로 `stopObserving()`은 `changes`의 모든 구독자(와 C ABI의 리스너)에 대해 감시를 멈춥니다. 위 예처럼 감시의 소유자가 하나인 경우와 달리, 각 구독자의 해제 처리에서 호출하면 처음 닫힌 화면이 다른 모든 화면의 감시를 멈추게 됩니다. 여러 곳에서 감시하는 앱은 시작과 중지를 한 곳에 맡깁니다. 예를 들어 앱 쪽에서 참조 카운트를 두고, 첫 구독자가 생길 때 `startObserving()`을, 마지막 구독자가 떠날 때 `stopObserving()`을 호출합니다.

<!-- id: error-handling src: b28c528a -->
## 에러 처리

동기 작업은 `ClipboardDomainError`의 서브타입을 발생시킵니다. `errorCodeOf(error)`는 모든 실패를 7개의 `ClipboardErrorCode` 값 중 하나로 분류합니다. C ABI가 반환하는 것과 같은 분류입니다(`ClipboardErrorCode.of(error)`도 같습니다). 예외를 읽기만 하며, 발생하는 타입은 바뀌지 않습니다.

| `ClipboardDomainError` | `ClipboardErrorCode` | 발생시키는 작업 | 원인 |
|---|---|---|---|
| `EmptyContent` | `EMPTY_CONTENT` | `copyHtmlText` | `htmlText`가 비어 있음 |
| `EmptyItemList` | `EMPTY_ITEMS` | `copyMultipleText` | `texts`가 비어 있음 |
| `InvalidUri` | `INVALID_URI` | `copyUri` | `uri`가 비어 있거나 스킴이 `content`도 `file`도 아님. `uri` 프로퍼티에 거부된 값이 들어 있습니다 |
| `ClipboardUnavailable` | `UNAVAILABLE` | 모든 복사, 읽기, 확인, 지우기 작업 | 시스템 `ClipboardManager`를 가져올 수 없음 |
| `ReadNotAllowed` | `READ_NOT_ALLOWED` | `read` | 시스템이 읽기를 거부함(`SecurityException`) |
| (시스템의 `SecurityException`) | `SECURITY` | 그 밖의 작업 | 그대로 전달됩니다 |
| (그 밖의 모든 것) | `UNKNOWN` | - | - |

빈 클립보드는 이러한 에러에 **포함되지 않습니다**. `read()`와 `getDescription()`은 정상 케이스로 `null`을 반환합니다.

샘플 앱은 에러 이름에 그 코드를 덧붙여 표시합니다.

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

<!-- id: c-abi src: 8e648c46 -->
## C ABI

- C에서, 그리고 C 함수를 호출할 수 있는 언어(C#, Dart, Rust, Go 등)에서 같은 클립보드를 사용하기 위한 API입니다. Kotlin과 Java 앱은 대신 `AndroidClipboardManager`를 직접 호출합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있으며 메인 스레드를 **기다리지 않습니다**. 복사, 지우기, 읽기, 조회는 호출한 스레드에서 실행되어 결과를 반환합니다. `ntk_clipboard_start_observing`과 `ntk_clipboard_stop_observing`은 메인 스레드에 포스트됩니다. `NTK_CLIPBOARD_ERROR_NONE`은 요청이 수락되었다는 뜻이며, 감시가 시작되었다는 뜻이 아닙니다.
- 변경 이벤트와, 수락된 리스너의 `release`는 **Android 메인 스레드**에서 호출됩니다. 메인 스레드를 블록하지 마세요. 또한 콜백 밖으로 예외가 나가지 않게 하세요. 라이브러리까지 도달한 예외는 프로세스를 종료시킵니다.
- 읽기는 호출자가 소유하는 핸들로 반환됩니다. `ntk_clipboard_content`와 `ntk_clipboard_description`이 있으며 각각 대응하는 `_free`로 해제합니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다. 리스너의 `user_data`는 호출자의 것이며, `release`가 호출된 뒤에 해제해도 됩니다.
- 복사 옵션은 `ntk_clipboard_copy_options` 구조체입니다. `NULL`은 레이블 없음, 민감 정보 아님을 뜻합니다.
- C ABI는 64비트 ABI(`arm64-v8a`, `x86_64`)에만 있습니다. 앱에는 Kotlin 또는 Java 코드도 있어야 합니다(C ABI는 JNI를 통해 Kotlin 라이브러리를 호출합니다). 또한 C ABI를 직접 초기화하지 않는 한 앱의 기본 프로세스에서 호출합니다.

<!-- id: building src: 44d03a82 -->
### 빌드

두 AAR을 모두 추가하고 Prefab을 활성화한 뒤, APK와 CMake 빌드를 모두 64비트 ABI로 제한합니다. AGP는 CMake 빌드가 대상으로 하는 모든 ABI에 대해 Prefab 패키지를 확인하므로, 32비트 ABI도 대상으로 하는 CMake 빌드는 CXX1210으로 실패합니다(매뉴얼 홈의 [C ABI](index.md#c-abi) 참고). 32비트 코드도 함께 배포하는 앱은 32비트 기기에 `libntk.so` 없이 설치됩니다. 크래시는 나지 않지만 라이브러리 로드가 실패하며(C#에서는 `DllNotFoundException`, Dart에서는 `DynamicLibrary.open`의 예외), 앱에서 이를 처리해야 합니다.

**app/build.gradle.kts:**

```kotlin
android {
    defaultConfig {
        minSdk = 31
        // APK에 포함할 ABI입니다.
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        // CMake 빌드가 대상으로 하는 ABI입니다. 여기에 적은 ABI는 모두 Prefab 패키지에 있어야 합니다.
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
    implementation("io.github.kimjh4941:android-native-toolkit-capi:{{lib.android}}")
    implementation("io.github.kimjh4941:android-native-toolkit:{{lib.android}}")
}
```

**CMakeLists.txt:**

```cmake
find_package(ntk REQUIRED CONFIG)

add_library(app SHARED app.c)
target_link_libraries(app PRIVATE ntk::ntk)
```

헤더는 `NativeToolkitC/Common.h`, `NativeToolkitC/Android.h`, `NativeToolkitC/Clipboard.h`입니다. AAR에는 자체 R8 keep 규칙이 포함되어 있습니다. 바인딩 생성 도구(ClangSharp, bindgen, ffigen)를 위해 같은 헤더가 `dist/{{release}}/android/include/NativeToolkitC/`에도 있습니다.

<!-- id: initialization src: 62ad4669 -->
### 초기화

기본적으로는 호출할 것이 없습니다. capi AAR이 앱 시작 시 androidx.startup을 통해 C ABI를 초기화합니다. 초기화가 끝나기 전까지 `ntk_clipboard_error`를 반환하는 클립보드 함수는 모두 `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED`를 반환합니다(인수 에러가 먼저 보고됩니다). 읽기용 함수와 `_free` 함수는 초기화와 관계없이 동작합니다.

앱이 androidx.startup을 비활성화한 경우, 기본 프로세스가 아닌 프로세스에서 실행되는 경우, `libntk.so`를 `dlopen`으로만 로드하는 경우, 자체 `ContentProvider`(androidx.startup보다 먼저 실행될 수 있습니다)에서 호출하는 경우에는 `ntk_android_init`을 직접 호출합니다. 이 함수는 기다리지 않으며 여러 번 호출해도 됩니다. 초기화가 끝났으면 `NTK_ANDROID_ERROR_NONE`을 반환합니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>

/* JNI 코드에서 호출합니다. env: 호출 스레드의 JNIEnv*. context: 임의의 Context
   (jobject). 헤더가 jni.h를 필요로 하지 않도록 둘 다 void*로 전달합니다. */
static int32_t init_native_toolkit(void* env, void* context)
{
    ntk_android_error error = ntk_android_init(env, context);
    if (error == NTK_ANDROID_ERROR_IN_PROGRESS || error == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* 아직 준비되지 않았습니다. 나중에 다시 호출합니다. */
    } else if (error == NTK_ANDROID_ERROR_CLASS_NOT_FOUND) {
        /* Kotlin 클래스가 없거나 이름이 바뀌었습니다(R8). 다시 호출해도 해결되지 않습니다. */
    }
    return ntk_android_is_initialized();   /* 초기화되었으면 0이 아닌 값 */
}
```

Kotlin 코드에서는 대신 `NativeToolkitCApi.init(context)`를 호출할 수 있습니다.

<!-- id: copying-and-clearing src: 0e8eeee1 -->
### 복사와 지우기

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* 일반 텍스트입니다. NULL 옵션은 레이블 없음, 민감 정보 아님입니다. 빈 문자열도 유효합니다. */
ntk_clipboard_error error = ntk_clipboard_copy_text("Hello from native-toolkit", NULL);

/* 레이블이나 민감 정보 플래그를 지정하려면 구조체를 0으로 채운 뒤 struct_size를 설정합니다. */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.label = "sample";
error = ntk_clipboard_copy_text("Hello from native-toolkit", &options);

memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.sensitive = 1;
error = ntk_clipboard_copy_text("P@ssw0rd-sample", &options);

/* HTML과 그 일반 텍스트입니다. 빈 html은 EMPTY_CONTENT, NULL plain_text는 ""입니다. */
error = ntk_clipboard_copy_html("<b>Hello</b>", "Hello", NULL);

/* content:// URI입니다. 빈 URI나 다른 스킴은 INVALID_URI입니다. */
const char* uri = "content://com.example.app.native_toolkit.share.fileprovider/cache/clipboard_sample.txt";
error = ntk_clipboard_copy_uri(uri, NULL);

/* 여러 텍스트를 하나의 클립에 담습니다. count가 0이면 EMPTY_ITEMS입니다. */
const char* texts[3];
texts[0] = "first";
texts[1] = "second";
texts[2] = "third";
error = ntk_clipboard_copy_texts(texts, 3, NULL);

/* 클립보드를 비웁니다. */
error = ntk_clipboard_clear();
```

<!-- id: reading-and-querying src: 493f0771 -->
### 읽기와 조회

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

ntk_clipboard_content* content = NULL;
ntk_clipboard_error error = ntk_clipboard_read(&content);
if (error == NTK_CLIPBOARD_ERROR_NONE && content == NULL) {
    /* 비어 있거나 앱에 입력 포커스가 없습니다. 둘은 구별할 수 없습니다. */
} else if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* label = ntk_clipboard_content_label(content, NULL);   /* 없으면 NULL */
    size_t mime_count = ntk_clipboard_content_mime_type_count(content);
    size_t item_count = ntk_clipboard_content_item_count(content);
    size_t i;
    for (i = 0; i < mime_count; ++i) {
        const char* mime_type = ntk_clipboard_content_mime_type_at(content, i, NULL);
        (void)mime_type;
    }
    for (i = 0; i < item_count; ++i) {
        size_t size = 0;
        /* 항목이 그것을 갖고 있지 않으면 각각 NULL입니다. */
        const char* text = ntk_clipboard_content_item_text_at(content, i, &size);
        const char* html = ntk_clipboard_content_item_html_at(content, i, NULL);
        const char* uri = ntk_clipboard_content_item_uri_at(content, i, NULL);
        const char* coerced = ntk_clipboard_content_item_coerced_text_at(content, i, NULL);
        (void)text; (void)html; (void)uri; (void)coerced;
    }
    (void)label;
    ntk_clipboard_content_free(content);
} else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
    /* 시스템이 읽기를 거부했습니다. */
}

/* 클립이 있는지 여부입니다. 실패는 에러로 반환되며 0으로 보고되지 않습니다. */
int32_t has_clip = 0;
error = ntk_clipboard_has_clip(&has_clip);

/* 클립 본문을 읽지 않고 메타데이터를 가져옵니다. 클립보드가 비어 있으면 NULL입니다. */
ntk_clipboard_description* description = NULL;
error = ntk_clipboard_get_description(&description);
if (error == NTK_CLIPBOARD_ERROR_NONE && description != NULL) {
    const char* label = ntk_clipboard_description_label(description, NULL);
    size_t mime_count = ntk_clipboard_description_mime_type_count(description);
    const char* first = ntk_clipboard_description_mime_type_at(description, 0, NULL);   /* 범위를 벗어나면 NULL */
    int32_t styled = ntk_clipboard_description_is_styled_text(description);
    int32_t classification = ntk_clipboard_description_classification_status(description);   /* -1: 보고되지 않음 */
    (void)label; (void)mime_count; (void)first; (void)styled; (void)classification;
    ntk_clipboard_description_free(description);
}
```

`Common.h`는 Windows와 공유하며 `ntk_string`, `ntk_bytes`, `ntk_string_list` 핸들도 선언합니다. Android 2.0.0에는 `ntk_bytes`나 `ntk_string_list` 핸들을 반환하는 함수가 없습니다. 이 보조 함수들은 공유 헤더를 위해 존재하며, 다른 읽기용 함수와 마찬가지로 `NULL`을 받습니다.

```c
#include <NativeToolkitC/Common.h>

/* 읽기용 함수는 NULL 핸들에 NULL 또는 0을 반환하고, _free는 NULL에 대해 아무것도 하지 않습니다. */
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

<!-- id: change-events src: 178ffd68 -->
### 변경 이벤트

리스너를 추가하는 것만으로는 감시가 시작되지 않으며, 제거해도 감시는 멈추지 않습니다. 감시는 각각 전용 함수로 시작하고 중지합니다. 감시는 Kotlin API가 사용하는 것과 같으므로 `ntk_clipboard_stop_observing`은 Kotlin 리스너에 대해서도 감시를 멈춥니다. `isObserving`에 해당하는 C 함수는 없습니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* Android 메인 스레드에서 호출됩니다. 짧게 끝내고 예외가 밖으로 나가지 않게 하세요. */
    (void)user_data;
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 정확히 한 번 호출됩니다. 리스너를 제거한 뒤 메인 스레드에서, 또는 실패한 경우
       ntk_clipboard_add_change_listener가 반환되기 전에 호출됩니다. user_data는 여기서 해제합니다. */
    (void)user_data;
}

void* state = NULL;   /* 자체 상태이며 user_data로 다시 전달됩니다 */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(
    &on_clipboard_changed, state, &release_listener_state, &listener);   /* release는 NULL이어도 됩니다 */

/* 메인 스레드에 포스트됩니다. NONE은 수락되었다는 뜻입니다. 다시 호출해도 아무것도 하지 않습니다. */
error = ntk_clipboard_start_observing();

/* 나중에. remove 뒤에는 핸들이 무효입니다. 메인 스레드에서 제거하면 리스너는 더 이상
   호출되지 않습니다. 다른 스레드에서 제거하면 release가 실행될 때까지 호출이 도착할 수 있습니다. */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing();
```

<!-- id: error-values src: 0cdf453f -->
### 에러 값

`ntk_clipboard_error`는 위 함수 중 읽기용 함수, `_free` 함수, `ntk_clipboard_listener_remove`를 제외한 모든 함수의 반환 값입니다. Android에서 `ntk_last_system_code()`는 항상 0입니다. `NULL` 인수, 잘못된 UTF-8, 잘못된 옵션은 초기화보다 먼저 확인되므로, C ABI가 초기화되기 전에도 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`가 반환됩니다. 공백뿐인 HTML과 `content://` 또는 `file://`로 시작하지 않는 URI는 초기화 후에 확인되므로, 초기화 전에는 `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED`가 반환됩니다.

| 값 | 이름 | 조건 | `ClipboardErrorCode` |
|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 성공 | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | `NULL` 인수, 잘못된 UTF-8, 2.0.0 크기보다 작거나 4096보다 큰 `struct_size`, 0이 아닌 예약 필드 | - |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | C ABI가 초기화되기 전에 호출됨 | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 이 버전이 모르는 구조체 부분에 0이 아닌 값이 있음 | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | 그 밖의 모든 경우. JNI 실패도 포함합니다(자세한 내용은 logcat에 있습니다) | `UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | 메모리 할당에 실패함 | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | `ntk_clipboard_copy_html`의 `html`이 비어 있음 | `EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | `ntk_clipboard_copy_texts`의 `count`가 0 | `EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | 빈 URI, 또는 `content`와 `file` 이외의 스킴 | `INVALID_URI` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | 시스템 `ClipboardManager`를 가져올 수 없음 | `UNAVAILABLE` |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | 시스템이 읽기를 거부함 | `READ_NOT_ALLOWED` |
| 11 | `NTK_CLIPBOARD_ERROR_SECURITY` | 시스템의 그 밖의 `SecurityException` | `SECURITY` |

| Kotlin API | C ABI |
|---|---|
| `AndroidClipboardManager.getInstance` | 없음(함수는 전역입니다) |
| `copyPlainText` / `copyHtmlText` / `copyUri` / `copyMultipleText` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_uri` / `_copy_texts` |
| `ClipContent`의 `label`과 `isSensitive` | `ntk_clipboard_copy_options`(`label`, `sensitive`) |
| `clear` | `ntk_clipboard_clear` |
| `read`와 `ClipReadResult` | `ntk_clipboard_read`와 `ntk_clipboard_content_label` / `_content_mime_type_count` / `_content_mime_type_at` / `_content_item_count` / `_content_item_text_at` / `_content_item_html_at` / `_content_item_uri_at` / `_content_item_coerced_text_at` / `_content_free` |
| `hasClip` | `ntk_clipboard_has_clip` |
| `getDescription`과 `ClipDescriptionInfo` | `ntk_clipboard_get_description`과 `ntk_clipboard_description_label` / `_description_mime_type_count` / `_description_mime_type_at` / `_description_is_styled_text` / `_description_classification_status` / `_description_free` |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing` / `_stop_observing` |
| `isObserving` | 없음 |
| `changes.addListener` / `EventHub.Registration.remove` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove` |
| `errorCodeOf`와 `ClipboardErrorCode` | 반환된 `ntk_clipboard_error` |
