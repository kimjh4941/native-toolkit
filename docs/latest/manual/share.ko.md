# Share 기능

Language:

- 日本語: [share.ja.md](share.ja.md)
- English: [share.md](share.md)
- 한국어（이 페이지）

← [매뉴얼 홈으로 돌아가기](index.ko.md)

---

## 목차

- [Android](#android)
  - [AndroidShareManager](#androidsharemanager)
  - [설정](#설정)
    - [라이브러리 추가](#라이브러리-추가)
    - [FileProvider](#fileprovider)
    - [스레드와 이벤트](#스레드와-이벤트)
  - [텍스트 공유](#텍스트-공유)
    - [텍스트 공유](#텍스트-공유-1)
    - [URL 공유](#url-공유)
    - [리치 프리뷰 포함 텍스트 공유](#리치-프리뷰-포함-텍스트-공유)
    - [커스텀 Chooser Action 포함 텍스트 공유](#커스텀-chooser-action-포함-텍스트-공유)
    - [Chooser Action 이벤트](#chooser-action-이벤트)
    - [잘못된 Action 포함 텍스트 공유](#잘못된-action-포함-텍스트-공유)
    - [제목 및 서브젝트 포함 공유](#제목-및-서브젝트-포함-공유)
  - [이미지 공유](#이미지-공유)
  - [여러 이미지 공유](#여러-이미지-공유)
  - [파일 공유](#파일-공유)
  - [여러 파일 공유](#여러-파일-공유)
  - [Direct Share Target](#direct-share-target)
    - [Direct Share Target 등록](#direct-share-target-등록)
    - [Direct Share Target 삭제](#direct-share-target-삭제)
  - [콜백 포함 공유](#콜백-포함-공유)
    - [기본 콜백](#기본-콜백)
    - [리치 프리뷰 포함 콜백](#리치-프리뷰-포함-콜백)
    - [대기 중인 콜백 취소](#대기-중인-콜백-취소)
  - [선택 이벤트](#선택-이벤트)
    - [선택 이벤트 포함 공유](#선택-이벤트-포함-공유)
    - [공유 선택 대기 취소](#공유-선택-대기-취소)
  - [수신 공유 콘텐츠 처리](#수신-공유-콘텐츠-처리)
  - [에러 처리](#에러-처리)
  - [C ABI](#c-abi)
    - [빌드](#빌드)
    - [Sharesheet 열기](#sharesheet-열기)
    - [선택과 Chooser Action 이벤트](#선택과-chooser-action-이벤트)
    - [Direct Share Target 등록과 삭제](#direct-share-target-등록과-삭제)
    - [에러 값](#에러-값)
- [iOS](#ios)
  - [IosShareManager](#iossharemanager)
  - [설정](#설정-1)
    - [라이브러리 추가](#라이브러리-추가-1)
    - [스레드와 표시](#스레드와-표시)
  - [텍스트 공유](#텍스트-공유-2)
    - [텍스트 공유](#텍스트-공유-3)
  - [URL 공유](#url-공유-1)
    - [URL 공유](#url-공유-2)
    - [프리뷰 포함 URL 공유](#프리뷰-포함-url-공유)
  - [이미지 공유](#이미지-공유-1)
    - [이미지 공유](#이미지-공유-2)
    - [여러 이미지 공유](#여러-이미지-공유-1)
  - [파일 공유](#파일-공유-1)
    - [파일 공유](#파일-공유-2)
    - [여러 파일 공유](#여러-파일-공유-1)
  - [결합 콘텐츠](#결합-콘텐츠)
    - [여러 항목 공유](#여러-항목-공유)
    - [제목(Subject) 포함 공유](#제목subject-포함-공유)
    - [액티비티 타입 제외](#액티비티-타입-제외)
  - [에러 처리](#에러-처리-1)
  - [프레젠터와 결과](#프레젠터와-결과)
    - [포그라운드에서 공유](#포그라운드에서-공유)
    - [결과 콜백](#결과-콜백)
    - [같은 턴에서 두 번 공유](#같은-턴에서-두-번-공유)
  - [C ABI](#c-abi-1)
    - [빌드](#빌드-1)
    - [콘텐츠 공유](#콘텐츠-공유)
    - [한 번에 하나의 공유 시트](#한-번에-하나의-공유-시트)
    - [에러 값](#에러-값-1)
- [macOS](#macos)
  - [MacShareManager](#macsharemanager)
  - [설정](#설정-2)
    - [라이브러리 추가](#라이브러리-추가-2)
    - [스레드와 표시](#스레드와-표시-1)
  - [피커 - 기본](#피커---기본)
    - [텍스트 공유](#텍스트-공유-4)
    - [URL 공유](#url-공유-3)
    - [이미지 공유](#이미지-공유-3)
    - [파일 공유](#파일-공유-3)
  - [피커 - 여러 항목](#피커---여러-항목)
    - [여러 이미지 공유](#여러-이미지-공유-2)
    - [여러 파일 공유](#여러-파일-공유-2)
    - [텍스트와 URL 공유](#텍스트와-url-공유)
  - [피커 - 필터](#피커---필터)
    - [특정 서비스 제외하고 공유](#특정-서비스-제외하고-공유)
  - [개별 서비스 직접 실행](#개별-서비스-직접-실행)
    - [Mail 직접 실행으로 공유](#mail-직접-실행으로-공유)
    - [서비스 실행 가능 여부 확인](#서비스-실행-가능-여부-확인)
  - [에러 처리](#에러-처리-2)
  - [프레젠터와 앵커](#프레젠터와-앵커)
    - [윈도우 선택](#윈도우-선택)
    - [뷰를 앵커로 공유](#뷰를-앵커로-공유)
    - [동시에 두 번 공유](#동시에-두-번-공유)
    - [다이얼로그 뒤의 공유](#다이얼로그-뒤의-공유)
  - [C ABI](#c-abi-2)
    - [빌드](#빌드-2)
    - [피커로 공유](#피커로-공유)
    - [이름으로 지정한 서비스로 공유](#이름으로-지정한-서비스로-공유)
    - [한 번에 하나의 공유](#한-번에-하나의-공유)
    - [에러 값](#에러-값-2)
---

## Android

Android의 Sharesheet입니다. 텍스트·URL·이미지·파일 공유, 리치 프리뷰, 커스텀 Chooser Action, Direct Share Target, 사용자가 선택한 앱을 다룹니다. Android 라이브러리 2.0.0은 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱(`AndroidLibraryExample`)은 Kotlin API를 사용합니다.

| API | 이름 | 헤더 / 패키지 | Maven 좌표 |
|---|---|---|---|
| Kotlin API | `AndroidShareManager` | `com.jonghyunkim.nativetoolkit.share` | `io.github.kimjh4941:android-native-toolkit:2.0.0` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `io.github.kimjh4941:android-native-toolkit-capi:2.0.0` |

- 라이브러리: `android-native-toolkit-2.0.0.aar`(Kotlin API)와 `android-native-toolkit-capi-2.0.0.aar`(C ABI)입니다.
- 최소 SDK: Android 12 (API 31)입니다. 앱은 compileSdk 36 이상으로 컴파일하며, 라이브러리를 호출하는 Kotlin 코드에는 Kotlin 2.1 이상이 필요합니다.
- 커스텀 Chooser Action: Android 14 (API 34) 이상입니다.
- 1.x에서 마이그레이션하는 경우: [Android 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#android-라이브러리를-200으로-마이그레이션)을 참조하십시오.

아래 섹션은 샘플 앱의 Share 화면 순서를 따릅니다. 마지막의 [C ABI](#c-abi)에서는 같은 작업을 C에서 수행하는 방법을 설명합니다.

---

### AndroidShareManager

`AndroidShareManager`는 공유의 진입점입니다. 인스턴스는 프로세스당 하나이며 Application Context만 보관합니다. 따라서 `getInstance`에는 어떤 Context를 전달해도 됩니다.

```kotlin
import com.jonghyunkim.nativetoolkit.share.AndroidShareManager

val shareManager = AndroidShareManager.getInstance(activity)
```

| 멤버 | 설명 |
|---|---|
| `shareText(content, preview)` | 텍스트 또는 URL을 공유합니다 |
| `shareTextWithActions(content, actions, preview)` | 커스텀 Chooser Action과 함께 텍스트를 공유합니다 |
| `shareImage(filePath, mimeType)` / `shareImages(filePaths)` | 이미지를 하나 / 여러 개 공유합니다 |
| `shareFile(filePath)` / `shareFiles(filePaths)` | 파일을 하나 / 여러 개 공유합니다 |
| `registerDirectShareTarget(target, iconBytes)` / `removeDirectShareTargets(ids)` | Direct Share Target을 추가 / 삭제합니다 |
| `shareWithCallback(content, preview, onResult, onFinished)` / `cancelPendingCallback()` | 텍스트를 공유하고 선택된 앱을 콜백으로 알립니다 / 대기를 중단합니다 |
| `shareForSelection(content, preview)` / `cancelShareSelection(token)` | 텍스트를 공유하고 토큰을 반환합니다. 선택된 앱은 `selections` 이벤트로 도착합니다 / 대기를 중단합니다 |
| `chooserActions` | `EventHub<String>`: 커스텀 Chooser Action의 탭을 액션 ID로 알립니다 |
| `selections` | `EventHub<ShareSelection>`: `shareForSelection`으로 연 Sharesheet에서 선택된 앱을 알립니다 |

모델 타입(`ShareContent`, `SharePreviewOptions`, `ShareChooserAction`, `DirectShareTarget`, `ShareSelection`)은 `com.jonghyunkim.nativetoolkit.share.domain.model`에, `ShareDomainError`는 `com.jonghyunkim.nativetoolkit.share.domain.error`에 있습니다. `preview`는 어디에 나타나든 기본값이 `SharePreviewOptions()`(프리뷰 없음)입니다.

---

### 설정

#### 라이브러리 추가

릴리스에는 `dist/1.15.0/android/m2/`에 Maven 저장소가 포함되어 있습니다. 이를 프로젝트에, 예를 들어 `third_party/native-toolkit-m2/`로 복사하고 저장소에 추가합니다.

**settings.gradle.kts:**

```kotlin
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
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

저장소에는 POM과 Gradle Module Metadata가 포함되어 있으므로, 라이브러리가 의존하는 androidx 라이브러리도 Gradle이 해결합니다. AAR 파일 단독으로는 이것들이 포함되지 않습니다. AAR 파일을 직접 추가하는 경우 [라이브러리 통합 방법](index.ko.md#라이브러리-통합-방법)을 참조하십시오.

#### FileProvider

AAR은 authority가 `${applicationId}.native_toolkit.share.fileprovider`인 자체 `FileProvider`를 선언하며, 이미지·파일·썸네일 공유는 이를 거칩니다. 앱이 공유를 위해 `FileProvider`를 선언할 필요는 없습니다. 대상 디렉터리는 다음과 같습니다.

| 경로 요소 | 디렉터리 |
|---|---|
| `files-path` | `context.filesDir` |
| `cache-path` | `context.cacheDir` |
| `external-files-path` | `context.getExternalFilesDir(...)` |

그 외의 위치에 있는 파일은 `context.externalCacheDir`를 포함하여 `ShareDomainError.IllegalFileAccess`로 실패합니다.

앱 자체의 매니페스트에서 `androidx.core.content.FileProvider`를 선언하지 마십시오. 매니페스트 병합은 provider를 `android:name`으로 대조하므로 라이브러리의 선언과 충돌합니다. 1.x 매뉴얼은 공유를 위해 이 선언을 요구했습니다. 2.0.0으로 마이그레이션할 때는 그 선언을 삭제하십시오([Android 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#android-라이브러리를-200으로-마이그레이션) 참조). 앱이 자체 용도로 provider가 필요하다면 `FileProvider`의 서브클래스를 자체 authority로 선언하십시오. 라이브러리는 그것을 사용하지 않습니다.

#### 스레드와 이벤트

- 공유 작업은 어느 스레드에서나 호출할 수 있습니다. 샘플은 `Dispatchers.IO`에서 파일을 준비하고 메인 스레드에서 라이브러리를 호출합니다.
- `shareWithCallback`의 `onResult`와 `onFinished`, 그리고 `chooserActions`와 `selections` 이벤트는 메인 스레드에서 호출됩니다.
- `addListener`와 `EventHub.Registration.remove`는 메인 스레드 전용입니다. 다른 스레드에서는 `IllegalStateException`을 던집니다.
- `chooserActions`와 `selections` 모두 이벤트를 보관하지 않습니다. 리스너가 등록되지 않은 동안 도착한 이벤트는 버려집니다. Sharesheet를 열기 전에 리스너를 등록하십시오.
- 이벤트 리스너가 던진 예외는 포착되어 로그에 기록되며, 다른 리스너는 그대로 실행됩니다.
- 공유는 라이브러리의 androidx.startup 이니셜라이저에 의존하지 않습니다. Startup을 비활성화한 앱은 다른 기능을 위해 Activity를 전달하여 `LibraryRuntime.ensureInitialized(activity)`를 호출합니다([초기화](index.ko.md#초기화) 참조).

---

### 텍스트 공유

#### 텍스트 공유

```kotlin
val shareManager = AndroidShareManager.getInstance(activity)

try {
    shareManager.shareText(
        ShareContent(text = "Hello from native-toolkit")
    )
} catch (e: ShareDomainError) {
    // 에러 처리 참조
}
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareText.png" alt="Example_ShareSampleScreen_ShareText" width="400" />
</p>

#### URL 공유

```kotlin
shareManager.shareText(
    ShareContent(text = "https://developer.android.com/", mimeType = "text/plain")
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareURL.png" alt="Example_ShareSampleScreen_ShareURL" width="400" />
</p>

#### 리치 프리뷰 포함 텍스트 공유

`SharePreviewOptions`는 Sharesheet 프리뷰에 제목과 썸네일을 추가합니다. 썸네일은 [FileProvider](#fileprovider) 디렉터리 중 하나에 있는 파일이어야 합니다. 존재하지 않거나 디렉터리 밖에 있는 썸네일은 logcat에 경고를 남기고 생략되며, 텍스트는 그대로 공유됩니다.

```kotlin
val bmp = BitmapFactory.decodeResource(context.resources, android.R.mipmap.sym_def_app_icon)
val file = File(context.cacheDir, "share_preview.png")
file.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }

shareManager.shareText(
    ShareContent(
        text = "https://developer.android.com/",
        mimeType = "text/plain"
    ),
    SharePreviewOptions(
        title = "Introducing content previews",
        thumbnailPath = file.absolutePath
    )
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareTextWithRichPreview.png" alt="Example_ShareSampleScreen_ShareTextWithRichPreview" width="400" />
</p>

#### 커스텀 Chooser Action 포함 텍스트 공유

`shareTextWithActions`는 Sharesheet에 `ShareChooserAction`을 추가합니다. 액션은 Android 14 (API 34) 이상에서 표시됩니다. 그보다 이전 버전에서는 액션 없이 텍스트가 공유되지만, 액션 검사는 수행됩니다.

| 필드 | 설명 |
|---|---|
| `id` | [`chooserActions` 이벤트](#chooser-action-이벤트)로 돌아옵니다. 비어 있으면 안 되며, 한 번의 호출 안에서 고유해야 합니다 |
| `label` | 아이콘 아래에 표시되는 텍스트입니다 |
| `iconBytes` | `BitmapFactory`가 디코딩할 수 있는 이미지(PNG, JPEG, WebP)입니다 |

호출할 때마다 이전 호출의 액션은 더 이상 동작하지 않습니다. 오래된 Sharesheet의 액션을 탭해도 전달되지 않습니다. `InvalidChooserAction`으로 거부된 호출에서는 이전 액션이 계속 동작합니다. `BroadcastReceiver`나 매니페스트 항목은 필요하지 않습니다.

```kotlin
val bmp = BitmapFactory.decodeResource(context.resources, android.R.drawable.ic_menu_edit)
val iconBytes = ByteArrayOutputStream().use { baos ->
    bmp.compress(Bitmap.CompressFormat.PNG, 100, baos)
    baos.toByteArray()
}

shareManager.shareTextWithActions(
    ShareContent(
        text = "Shared with a custom chooser action",
        mimeType = "text/plain"
    ),
    listOf(ShareChooserAction(id = "custom", label = "Custom", iconBytes = iconBytes))
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareTextWithCustomAction.png" alt="Example_ShareSampleScreen_ShareTextWithCustomAction" width="400" />
</p>

#### Chooser Action 이벤트

커스텀 액션의 탭은 `chooserActions`를 통해 액션의 `id`로 메인 스레드에 도착합니다. 샘플은 `MainActivity`가 존재하는 동안 리스너를 등록해 두므로, 어느 화면을 표시하고 있어도 탭을 받을 수 있습니다.

```kotlin
class MainActivity : AppCompatActivity() {

    private var chooserActionRegistration: EventHub.Registration? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val appContext = applicationContext
        val share = AndroidShareManager.getInstance(this)
        chooserActionRegistration = share.chooserActions.addListener { id, _ ->
            // id는 탭된 ShareChooserAction.id입니다(위 예에서는 "custom")
            Toast.makeText(appContext, "Custom chooser action tapped", Toast.LENGTH_SHORT).show()
        }
    }

    override fun onDestroy() {
        chooserActionRegistration?.remove()
        chooserActionRegistration = null
        super.onDestroy()
    }
}
```

`EventHub`는 `com.jonghyunkim.nativetoolkit.common.event.EventHub`입니다. 리스너의 두 번째 파라미터는 그 리스너 자신의 `Registration`이며, 리스너 안에서 등록을 해제할 수 있습니다.

#### 잘못된 Action 포함 텍스트 공유

`id`가 같은 액션이 두 개 있으면 Sharesheet가 열리기 전에 `ShareDomainError.InvalidChooserAction`으로 거부됩니다. 빈 `id`나 읽을 수 있는 이미지가 아닌 아이콘도 같은 방식으로 거부됩니다.

```kotlin
val icon = ByteArrayOutputStream().use { out ->
    Bitmap.createBitmap(4, 4, Bitmap.Config.ARGB_8888).compress(Bitmap.CompressFormat.PNG, 100, out)
    out.toByteArray()
}

try {
    shareManager.shareTextWithActions(
        ShareContent(text = "This share is rejected"),
        listOf(ShareChooserAction("dup", "First", icon), ShareChooserAction("dup", "Second", icon))
    )
} catch (e: ShareDomainError.InvalidChooserAction) {
    // e.id == "dup". 아무것도 열리지 않으며, 이전 공유의 액션은 계속 동작합니다.
}
```

#### 제목 및 서브젝트 포함 공유

`subject`는 이메일 제목줄(`Intent.EXTRA_SUBJECT`)로 전송됩니다. `title`은 Sharesheet 제목을 설정합니다.

```kotlin
shareManager.shareText(
    ShareContent(
        text = "Body text shared from native-toolkit",
        title = "Choose an app",
        subject = "Sample subject line",
        mimeType = "text/plain"
    )
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareWithSubjectAndTitle.png" alt="Example_ShareSampleScreen_ShareWithSubjectAndTitle" width="400" />
</p>

---

### 이미지 공유

파일은 [FileProvider](#fileprovider) 디렉터리 중 하나에 있어야 합니다.

```kotlin
val bmp = BitmapFactory.decodeResource(context.resources, android.R.drawable.ic_menu_share)
val file = File(context.cacheDir, "share_sample.png")
file.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }

shareManager.shareImage(file.absolutePath, "image/png")
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareImage.png" alt="Example_ShareSampleScreen_ShareImage" width="400" />
</p>

---

### 여러 이미지 공유

MIME 타입은 파일 확장자로 정해집니다. 모든 이미지의 타입이 같으면 그 타입, 다르면 `image/*`입니다.

```kotlin
val bmp = BitmapFactory.decodeResource(context.resources, android.R.drawable.ic_menu_share)
val file1 = File(context.cacheDir, "share_sample_1.png")
val file2 = File(context.cacheDir, "share_sample_2.png")
file1.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
file2.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }

shareManager.shareImages(listOf(file1.absolutePath, file2.absolutePath))
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareMultipleImages.png" alt="Example_ShareSampleScreen_ShareMultipleImages" width="400" />
</p>

---

### 파일 공유

MIME 타입은 파일 확장자로 정해집니다(라이브러리가 모르는 확장자는 `*/*`입니다).

```kotlin
val file = File(context.cacheDir, "share_sample.txt")
    .apply { writeText("Share sample from native-toolkit") }

shareManager.shareFile(file.absolutePath)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareFile.png" alt="Example_ShareSampleScreen_ShareFile" width="400" />
</p>

---

### 여러 파일 공유

MIME 타입은 모든 파일의 타입이 같으면 그 타입, 다르면 `*/*`입니다.

```kotlin
val file1 = File(context.cacheDir, "share_sample_1.txt")
    .apply { writeText("Share sample 1 from native-toolkit") }
val file2 = File(context.cacheDir, "share_sample_2.txt")
    .apply { writeText("Share sample 2 from native-toolkit") }

shareManager.shareFiles(listOf(file1.absolutePath, file2.absolutePath))
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareMultipleFiles.png" alt="Example_ShareSampleScreen_ShareMultipleFiles" width="400" />
</p>

---

### Direct Share Target

Direct Share Target은 Sharesheet에 앱 내 추천 수신자로 표시됩니다. 라이브러리는 각 타깃을 장기 유지되는 동적 바로가기로 게시합니다. Sharesheet에 표시되게 하려면, 샘플처럼 타깃의 `category`와 일치하는 카테고리의 share target을 앱이 선언합니다. 아래의 `com.example.app.ShareReceiverActivity`는 매니페스트에 등록되어 있고 `ACTION_SEND`를 받는 자신의 Activity로 바꾸십시오.

**AndroidManifest.xml**(공유를 받는 `<activity>` 안):

```xml
<meta-data
    android:name="android.app.shortcuts"
    android:resource="@xml/shortcuts" />
```

**res/xml/shortcuts.xml:**

```xml
<?xml version="1.0" encoding="utf-8"?>
<shortcuts xmlns:android="http://schemas.android.com/apk/res/android">
    <share-target android:targetClass="com.example.app.ShareReceiverActivity">
        <data android:mimeType="text/plain" />
        <category android:name="android.shortcut.conversation" />
    </share-target>
</shortcuts>
```

#### Direct Share Target 등록

`iconBytes`는 `BitmapFactory`가 디코딩할 수 있는 이미지입니다. 같은 `id`를 다시 등록하면 그 타깃이 교체됩니다.

```kotlin
val bmp = BitmapFactory.decodeResource(context.resources, android.R.mipmap.sym_def_app_icon)
val baos = ByteArrayOutputStream()
bmp.compress(Bitmap.CompressFormat.PNG, 100, baos)
val iconBytes = baos.toByteArray()

shareManager.registerDirectShareTarget(
    DirectShareTarget(
        id = "sample_1",
        label = "Sample User",
        category = "android.shortcut.conversation"
    ),
    iconBytes
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_RegisterDirectShareTarget.png" alt="Example_ShareSampleScreen_RegisterDirectShareTarget" width="400" />
</p>

#### Direct Share Target 삭제

```kotlin
shareManager.removeDirectShareTargets(listOf("sample_1"))
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_RemoveDirectShareTarget.png" alt="Example_ShareSampleScreen_RemoveDirectShareTarget" width="400" />
</p>

---

### 콜백 포함 공유

`shareWithCallback`은 텍스트의 Sharesheet를 열고, 사용자가 선택한 앱의 패키지명을 `onResult`에 전달합니다. Android가 패키지명을 알려주지 않은 경우에는 `null`입니다. `onFinished`는 Sharesheet가 알린 결과 뒤에 한 번 실행됩니다. Android 15 (API 35) 이상에서는 복사와 편집도 결과에 포함되며, `onResult` 없이 `onFinished`가 호출됩니다. 그보다 이전 버전에서는 선택된 앱만 알려집니다. 아무것도 선택하지 않고 Sharesheet를 닫으면 아무것도 알려지지 않으므로 어느 콜백도 실행되지 않습니다.

라이브러리는 한 번에 하나의 결과만 기다리며, 이 대기는 [`shareForSelection`](#선택-이벤트)과 공유됩니다. 어느 함수로든 다른 Sharesheet를 열면 대기가 교체됩니다. 교체된 콜백은 호출되지 않으며, 이전 Sharesheet에서의 선택은 새 Sharesheet로 전달되지 않습니다. `onResult`와 `onFinished`가 던진 예외는 라이브러리가 포착하지 않습니다.

#### 기본 콜백

```kotlin
shareManager.shareWithCallback(
    ShareContent(text = "Hello with callback from native-toolkit"),
    onResult = { pkg ->
        // 앱이 선택된 경우에만 호출됩니다. Android가 패키지명을 알려주지 않은 경우 pkg == null입니다
        val status = if (pkg != null) "Selected: $pkg" else "Shared (package unavailable)"
    }
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareWithCallback.png" alt="Example_ShareSampleScreen_ShareWithCallback" width="400" />
</p>

#### 리치 프리뷰 포함 콜백

```kotlin
val bmp = BitmapFactory.decodeResource(context.resources, android.R.mipmap.sym_def_app_icon)
val file = File(context.cacheDir, "callback_preview.png")
file.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }

shareManager.shareWithCallback(
    ShareContent(
        text = "https://developer.android.com/",
        mimeType = "text/plain"
    ),
    SharePreviewOptions(
        title = "Callback with rich preview",
        thumbnailPath = file.absolutePath
    ),
    onResult = { pkg ->
        val status = if (pkg != null) "Selected: $pkg" else "Shared (package unavailable)"
    },
    onFinished = {
        // 결과를 처리한 뒤 한 번 실행됩니다
    }
)
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareWithCallbackRichPreview.png" alt="Example_ShareSampleScreen_ShareWithCallbackRichPreview" width="400" />
</p>

#### 대기 중인 콜백 취소

대기를 중단합니다. 이후에는 어느 콜백도 실행되지 않습니다. 대기가 공유되므로 `shareForSelection`이 시작한 대기도 중단합니다. 요청한 화면이 사라질 때 호출하십시오. 그러면 늦게 도착한 선택이 더 이상 존재하지 않는 화면을 갱신하지 않습니다. 샘플은 [선택 이벤트](#선택-이벤트)에 나오는 `onDispose`에서 호출합니다.

```kotlin
shareManager.cancelPendingCallback()
```

---

### 선택 이벤트

`shareForSelection`은 텍스트의 Sharesheet를 열고 토큰(프로세스 안에서 재사용되지 않는 `Long`)을 반환합니다. 사용자가 선택한 앱은 그 토큰과 패키지명(Android가 알려주지 않은 경우 `null`)을 담은 `ShareSelection`으로 `selections`에 도착합니다. Sharesheet를 닫은 경우나 앱이 아닌 결과(복사, 편집)에서는 아무것도 전송되지 않습니다. `selections` 이벤트를 만드는 것은 `shareForSelection`으로 연 Sharesheet뿐입니다.

샘플은 Share 화면을 표시하는 동안 리스너를 등록합니다.

```kotlin
@Composable
fun ShareSampleScreen(activity: AppCompatActivity) {
    val shareManager = remember(activity) { AndroidShareManager.getInstance(activity) }
    var statusText by remember { mutableStateOf("Result will be displayed here") }
    // shareForSelection으로 연 Sharesheet의 토큰. 선택을 기다리는 동안만 보관합니다
    var selectionToken by remember { mutableStateOf<Long?>(null) }

    DisposableEffect(shareManager) {
        val registration = shareManager.selections.addListener { selection, _ ->
            if (selection.token == selectionToken) selectionToken = null
            statusText = "Selected (token=${selection.token}): ${selection.packageName ?: "(unknown package)"}"
        }
        onDispose {
            registration.remove()
            shareManager.cancelPendingCallback()
        }
    }

    // 아래에 버튼이 이어집니다
}
```

#### 선택 이벤트 포함 공유

```kotlin
try {
    val token = shareManager.shareForSelection(
        ShareContent(text = "Hello with a selection event from native-toolkit")
    )
    selectionToken = token
} catch (e: ShareDomainError) {
    statusText = e.javaClass.simpleName
}
```

<p align="center">
    <img src="images/android/share/Example_ShareSampleScreen_ShareForSelection.png" alt="Example_ShareSampleScreen_ShareForSelection" width="400" />
</p>

#### 공유 선택 대기 취소

`token`의 선택 대기를 중단합니다. 그 사이에 다른 Sharesheet가 열렸다면 아무것도 하지 않습니다.

```kotlin
val token = selectionToken
if (token != null) {
    shareManager.cancelShareSelection(token)
    selectionToken = null
}
```

---

### 수신 공유 콘텐츠 처리

샘플 앱은 다른 앱에서 `ACTION_SEND`와 `ACTION_SEND_MULTIPLE`로 공유한 콘텐츠의 수신도 보여 줍니다. 이는 일반적인 Android 기능이며 라이브러리를 사용하지 않습니다. 수신하는 `Activity`에 intent-filter를 선언하고 `onCreate`와 `onNewIntent`에서 Intent를 읽습니다.

```xml
<activity
    android:name=".MainActivity"
    android:exported="true"
    android:launchMode="singleTask">
    <intent-filter>
        <action android:name="android.intent.action.SEND" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:mimeType="text/plain" />
    </intent-filter>
    <intent-filter>
        <action android:name="android.intent.action.SEND" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:mimeType="image/*" />
    </intent-filter>
    <intent-filter>
        <action android:name="android.intent.action.SEND_MULTIPLE" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:mimeType="text/plain" />
    </intent-filter>
    <intent-filter>
        <action android:name="android.intent.action.SEND_MULTIPLE" />
        <category android:name="android.intent.category.DEFAULT" />
        <data android:mimeType="image/*" />
    </intent-filter>
</activity>
```

---

### 에러 처리

각 작업은 `ShareDomainError`의 서브타입을 던집니다. 메시지를 갖지 않으므로(`message`는 `null`) 타입으로 구별하고 프로퍼티를 읽으십시오.

| 에러 | 던지는 작업 | 원인 |
|---|---|---|
| `EmptyContent` | `shareText`, `shareTextWithActions`, `shareWithCallback`, `shareForSelection` | `text`가 공백입니다 |
| `InvalidMimeType(mimeType)` | `shareText`, `shareTextWithActions`, `shareImage` | MIME 타입이 공백입니다 |
| `InvalidChooserAction(id)` | `shareTextWithActions` | 액션의 `id`가 비어 있거나 중복되었거나, 아이콘이 읽을 수 있는 이미지가 아닙니다 |
| `FileNotFound(path)` | `shareImage`, `shareImages`, `shareFile`, `shareFiles` | 파일이 존재하지 않습니다 |
| `IllegalFileAccess(path)` | `shareImage`, `shareImages`, `shareFile`, `shareFiles` | 파일이 [FileProvider](#fileprovider) 디렉터리 밖에 있습니다 |
| `EmptyFileList` | `shareImages`, `shareFiles` | 리스트가 비어 있습니다 |
| `NoShareTarget` | Sharesheet를 여는 모든 작업 | 공유를 처리할 수 있는 Activity가 없습니다 |
| `DirectShareRegistrationFailed(reason)` | `registerDirectShareTarget` | Android가 바로가기를 게시하지 않았습니다 |
| `InvalidBase64Icon(id)` | `registerDirectShareTarget` | 아이콘이 읽을 수 있는 이미지가 아닙니다. 이름은 아이콘이 Base64였던 1.x의 것을 유지합니다 |
| `EmptyIdList` | `removeDirectShareTargets` | 리스트가 비어 있습니다 |

```kotlin
try {
    shareManager.shareText(ShareContent(text = "Hello"))
} catch (e: ShareDomainError.NoShareTarget) {
    // 이 공유를 처리할 수 있는 앱이 없습니다
} catch (e: ShareDomainError.EmptyContent) {
    // 텍스트가 공백이었습니다
} catch (e: ShareDomainError) {
    // 그 밖의 도메인 에러
}
```

---

### C ABI

- C에서, 그리고 공유 라이브러리의 C 함수를 호출할 수 있는 언어에서 같은 공유를 사용하기 위한 API입니다. Kotlin과 Java 코드는 `AndroidShareManager`를 호출합니다.
- `android-native-toolkit-capi-2.0.0.aar`에는 `arm64-v8a`와 `x86_64`용 `libntk.so`만, 그리고 Prefab 패키지로서 헤더 `NativeToolkitC/*.h`가 포함됩니다. 32비트로 설치된 앱에는 `libntk.so`가 없습니다.
- C ABI는 JNI를 통해 Kotlin API를 호출하므로, 두 AAR과 그 의존성을 앱의 Gradle 빌드에 포함합니다. C ABI는 앱이 시작될 때 androidx.startup이 초기화합니다. Startup을 비활성화한 앱이나 기본 프로세스가 아닌 프로세스에서 호출하는 경우에는 먼저 `ntk_android_init(env, context)`(`<NativeToolkitC/Android.h>`)를 호출합니다. 그 전까지 작업은 `NTK_SHARE_ERROR_NOT_INITIALIZED`를 반환합니다.
- 모든 함수는 어느 스레드에서나 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 완료, 이벤트, 수락된 호출의 `release`는 Android 메인 스레드에서 도착합니다. 그 안에서 블로킹하지 말고, 콜백 밖으로 예외가 나가지 않게 하십시오. 프로세스가 종료됩니다.
- Sharesheet를 여는 작업은 비동기이며 앱이 포그라운드에 있어야 합니다. 반환값은 요청이 수락되었는지를 나타냅니다. 그 후 완료(`ntk_share_done_fn`)가 한 번 실행됩니다. Sharesheet가 열렸으면 `NTK_SHARE_ERROR_NONE`, 열리지 않았으면 그 이유입니다. 백그라운드에서 호출한 경우에는 `NTK_SHARE_ERROR_NOT_FOREGROUND`입니다. 완료는 사용자가 무엇을 선택하는지에 대해서는 알려주지 않습니다. 선택된 앱은 나중에 요청 ID를 담은 선택 이벤트로 도착합니다.
- 메인 스레드가 아닌 스레드에서 호출하면 함수가 반환되기 전에 완료가 도착할 수 있습니다. 완료와 요청은 `user_data`로 대응시키십시오.
- 진입 시점에 거부된 호출(`NULL` 인수, 잘못된 UTF-8, 빈 리스트, 빈 텍스트, 비어 있거나 중복된 Chooser Action ID)은 에러를 반환하고, 완료를 호출하지 않으며, 반환하기 전에 호출한 스레드에서 `release`를 한 번 호출합니다. 수락된 호출의 `release`는 완료 뒤에 메인 스레드에서 실행됩니다. `release`는 `NULL`이어도 됩니다.
- 라이브러리는 모든 입력(문자열, 배열, 아이콘 바이트)을 호출이 반환되기 전에 복사합니다.
- 콜백에 전달되는 핸들(`ntk_string*`)은 받는 쪽의 것입니다. 받는 쪽이 콜백 안에서든 나중에든, 어느 스레드에서든 `ntk_string_free`로 해제합니다.
- 요청 ID는 `uint64_t`이며 프로세스 안에서 재사용되지 않습니다.
- Direct Share 함수는 동기이며 포그라운드가 필요하지 않습니다.
- Android에서 `ntk_last_system_code()`와 모든 완료의 `system_code`는 항상 0입니다.

#### 빌드

**app/build.gradle.kts:**

```kotlin
android {
    defaultConfig {
        // libntk.so는 이 ABI에만 존재합니다. CMake도 제한하십시오. AGP는 CMake가 빌드하는
        // 모든 ABI에 대해 Prefab 패키지를 확인하며, 빠진 것이 있으면 CXX1210으로 실패합니다.
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake { abiFilters("arm64-v8a", "x86_64") }
        }
    }
    buildFeatures { prefab = true }
}

dependencies {
    implementation("io.github.kimjh4941:android-native-toolkit-capi:2.0.0")
    // 자신의 Kotlin이나 Java 코드에서 호출하는 경우 Kotlin API도 선언하십시오.
    // capi의 POM은 그것을 실행 시에만 의존합니다.
    implementation("io.github.kimjh4941:android-native-toolkit:2.0.0")
}
```

**CMakeLists.txt:**

```cmake
find_package(ntk REQUIRED CONFIG)

add_library(myapp SHARED myapp.c)
target_link_libraries(myapp PRIVATE ntk::ntk)
```

전체 설정은 index.ko.md의 [C ABI](index.ko.md#c-abi)를 참조하십시오.

androidx.startup을 비활성화한 경우나 기본 프로세스가 아닌 프로세스에서만 다음과 같이 합니다.

```c
#include <NativeToolkitC/Android.h>

/* env: 호출하는 스레드의 JNIEnv*. context: 임의의 Context(jobject). Activity를 전달하면
   현재 포그라운드 Activity로도 사용됩니다. */
static void initialize_native_toolkit(void* env, void* context)
{
    /* 기다리지 않으며, 여러 번 호출해도 안전합니다. */
    ntk_android_error init_error = ntk_android_init(env, context);
    if (init_error == NTK_ANDROID_ERROR_IN_PROGRESS || init_error == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* 나중에 다시 호출합니다. NTK_ANDROID_ERROR_CLASS_NOT_FOUND는 복구되지 않습니다. AAR의
           클래스가 없습니다(예: R8이 제거한 경우). */
    }
}
```

#### Sharesheet 열기

경로는 [FileProvider](#fileprovider) 디렉터리(files, cache, external files) 안의 전체 경로이며, 썸네일도 같은 규칙을 따릅니다. `ntk_share_image`의 MIME 타입이 `NULL`이면 `image/*`입니다.

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Share.h>

static void NTK_CALL on_share_done(void* user_data, ntk_share_error error, uint32_t system_code)
{
    /* 메인 스레드에서, 수락된 호출마다 정확히 한 번 호출됩니다. NONE: Sharesheet가 열렸습니다. */
    (void)user_data; (void)system_code;
    if (error == NTK_SHARE_ERROR_NOT_FOREGROUND) {
        /* 앱이 백그라운드에 있었습니다. 아무것도 열리지 않았습니다. */
    }
}

/* icon_png: PNG, JPEG 또는 WebP 바이트입니다. */
static void open_sharesheets(const char* thumbnail_path, const uint8_t* icon_png, size_t icon_png_size,
                             const char* image_path_1, const char* image_path_2,
                             const char* file_path_1, const char* file_path_2)
{
    /* 텍스트. 0인 필드는 기본값입니다. 제목·서브젝트·프리뷰 없이 "text/plain"입니다. */
    ntk_share_text_content content;
    memset(&content, 0, sizeof(content));
    content.struct_size = (uint32_t)sizeof(content);
    content.text = "Hello from native-toolkit";

    ntk_share_error error = ntk_share_text(&content, NULL, 0, &on_share_done, NULL, NULL);

    /* 서브젝트, 제목, 리치 프리뷰. */
    content.title = "Choose an app";
    content.subject = "Sample subject line";
    content.preview_title = "Introducing content previews";
    content.preview_thumbnail_path = thumbnail_path;
    error = ntk_share_text(&content, NULL, 0, &on_share_done, NULL, NULL);

    /* 커스텀 Chooser Action(API 34 이상에서 표시). ntk_share_text를 호출할 때마다, 액션이 없더라도
       이전 Sharesheet의 액션은 더 이상 동작하지 않습니다. */
    ntk_share_chooser_action actions[1];
    actions[0].id = "custom";
    actions[0].label = "Custom";
    actions[0].icon = icon_png;
    actions[0].icon_size = icon_png_size;
    memset(&content, 0, sizeof(content));
    content.struct_size = (uint32_t)sizeof(content);
    content.text = "Shared with a custom chooser action";
    error = ntk_share_text(&content, actions, 1, &on_share_done, NULL, NULL);

    /* 이미지와 파일. */
    error = ntk_share_image(image_path_1, "image/png", &on_share_done, NULL, NULL);

    const char* images[2];
    images[0] = image_path_1;
    images[1] = image_path_2;
    error = ntk_share_images(images, 2, &on_share_done, NULL, NULL);

    error = ntk_share_file(file_path_1, &on_share_done, NULL, NULL);

    const char* files[2];
    files[0] = file_path_1;
    files[1] = file_path_2;
    error = ntk_share_files(files, 2, &on_share_done, NULL, NULL);
}
```

#### 선택과 Chooser Action 이벤트

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Share.h>

static void NTK_CALL on_share_done(void* user_data, ntk_share_error error, uint32_t system_code)
{
    /* "Sharesheet 열기"와 같습니다. Sharesheet가 열렸으면 NONE입니다. */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_selection(void* user_data, uint64_t request_id, ntk_string* package_name)
{
    /* 메인 스레드. Android가 알려주지 않은 경우 package_name은 NULL입니다. 받는 쪽이 해제합니다. */
    (void)user_data; (void)request_id;
    if (package_name != NULL) {
        const char* name = ntk_string_data(package_name);   /* ntk_string_free 전까지 유효합니다 */
        size_t size = ntk_string_size(package_name);
        (void)name; (void)size;
        ntk_string_free(package_name);
    }
}

static void NTK_CALL on_chooser_action(void* user_data, ntk_string* action_id)
{
    /* 메인 스레드. action_id는 탭된 ntk_share_chooser_action의 id입니다. */
    const char* id = ntk_string_data(action_id);
    size_t size = ntk_string_size(action_id);
    (void)user_data; (void)id; (void)size;
    ntk_string_free(action_id);
}

/* 열기 전에 등록합니다. 리스너가 등록되지 않은 동안에는 어느 이벤트도 보관되지 않습니다. */
ntk_share_listener* selection_listener = NULL;
ntk_share_error error = ntk_share_add_selection_listener(&on_selection, NULL, NULL, &selection_listener);

ntk_share_listener* action_listener = NULL;
error = ntk_share_add_chooser_action_listener(&on_chooser_action, NULL, NULL, &action_listener);

/* Sharesheet를 엽니다. 선택은 이 요청 ID와 함께 on_selection에 도착합니다. */
ntk_share_text_content content;
memset(&content, 0, sizeof(content));
content.struct_size = (uint32_t)sizeof(content);
content.text = "Hello with a selection event from native-toolkit";

uint64_t request_id = 0;
error = ntk_share_text_for_selection(&content, &on_share_done, NULL, NULL, &request_id);

/* 선택 대기를 중단합니다. 기다리지 않으며, request_id가 대기 중인 요청이 아니면 아무것도 하지 않습니다.
   취소하는 것은 선택 대기이며, 열기가 아닙니다(열기에는 CANCELED가 없습니다). */
error = ntk_share_cancel_selection(request_id);

/* 리스너를 삭제해도 삭제되는 것은 리스너뿐입니다. 선택 대기와 현재 액션은 남습니다.
   메인 스레드에서 삭제하면 이후 아무것도 전달되지 않습니다. 다른 스레드에서 삭제하면 그 release가
   실행될 때까지 이벤트가 도착할 수 있습니다. 삭제 후 핸들은 무효입니다. */
ntk_share_listener_remove(selection_listener);
ntk_share_listener_remove(action_listener);
```

- Kotlin API와 마찬가지로 한 번에 하나의 선택만 기다립니다. `ntk_share_text_for_selection`으로 다른 Sharesheet를 열면 이전 Sharesheet의 대기는 끝납니다.
- Sharesheet를 요청하기 전에 실패한 요청(`NTK_SHARE_ERROR_NOT_FOREGROUND`, 또는 공백만 있는 텍스트에 대한 `NTK_SHARE_ERROR_EMPTY_CONTENT`)에서는 이전 요청의 대기가 남습니다. 요청한 뒤에 실패한 요청(`NTK_SHARE_ERROR_NO_SHARE_TARGET`, `NTK_SHARE_ERROR_UNKNOWN`)에서는 이전 대기가 이미 끝났습니다.
- `out_request_id`는 `NULL`이어도 되지만, 그 경우 선택을 요청과 대응시킬 수 없습니다.
- 앱의 Kotlin 코드가 `shareForSelection`으로 연 Sharesheet의 선택은 C로 전달되지 않습니다.

#### Direct Share Target 등록과 삭제

```c
#include <string.h>
#include <NativeToolkitC/Share.h>

/* icon_png: PNG, JPEG 또는 WebP 바이트입니다. */
static void update_direct_share_targets(const uint8_t* icon_png, size_t icon_png_size)
{
    ntk_share_direct_target target;
    memset(&target, 0, sizeof(target));
    target.struct_size = (uint32_t)sizeof(target);
    target.id = "sample_1";
    target.label = "Sample User";
    target.category = NULL;              /* "android.shortcut.conversation"입니다 */
    target.icon = icon_png;              /* NULL 또는 빈 값: NTK_SHARE_ERROR_INVALID_ICON */
    target.icon_size = icon_png_size;

    ntk_share_error error = ntk_share_register_direct_target(&target);

    const char* ids[1];
    ids[0] = "sample_1";
    error = ntk_share_remove_direct_targets(ids, 1);
}
```

앱은 [Direct Share Target](#direct-share-target)에서와 같이 `shortcuts.xml`에 share target을 선언해야 합니다.

#### 에러 값

`ntk_share_error`입니다. 0부터 5까지는 C ABI의 모든 기능에서 같은 의미입니다.

| 코드 | 이름 | 발생하는 경우 | 반환 방법 |
|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | 성공입니다. 열기에서는 Sharesheet가 열렸음을 뜻합니다 | 둘 다 |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | `NULL` 인수나 콜백, 잘못된 UTF-8, 너무 작은 `struct_size` | 반환값 |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | 초기화 전의 호출입니다. 인수 검사가 먼저 수행되며, `ntk_share_cancel_selection`은 `NONE`을 반환합니다 | 반환값 |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | 구조체 중 이 버전이 모르는 부분에 0이 아닌 값이 있습니다 | 반환값 |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | 그 밖의 모든 경우입니다. 자세한 내용은 logcat(태그 `ntk`)에 있습니다 | 둘 다 |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | 메모리 할당에 실패했습니다 | 둘 다 |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | 앱이 포그라운드에 있지 않습니다. 아무것도 열리지 않았습니다 | 완료 |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | 텍스트가 비어 있거나(반환값) 공백뿐입니다(완료) | 둘 다 |
| 8 | `NTK_SHARE_ERROR_NO_SHARE_TARGET` | 공유를 처리할 수 있는 Activity가 없습니다 | 완료 |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | 파일이 존재하지 않습니다 | 완료 |
| 10 | `NTK_SHARE_ERROR_ILLEGAL_FILE_ACCESS` | 파일이 FileProvider 디렉터리 밖에 있습니다 | 완료 |
| 11 | `NTK_SHARE_ERROR_INVALID_MIME_TYPE` | MIME 타입이 공백입니다 | 완료 |
| 12 | `NTK_SHARE_ERROR_DIRECT_SHARE_REGISTRATION_FAILED` | Android가 바로가기를 게시하지 않았습니다 | 반환값 |
| 13 | `NTK_SHARE_ERROR_EMPTY_ID_LIST` | ID 없이 호출한 `ntk_share_remove_direct_targets` | 반환값 |
| 14 | `NTK_SHARE_ERROR_EMPTY_FILE_LIST` | 경로 없이 호출한 `ntk_share_images` 또는 `ntk_share_files` | 반환값 |
| 15 | `NTK_SHARE_ERROR_INVALID_ICON` | Direct Share 아이콘이 `NULL`이거나 비어 있거나 읽을 수 있는 이미지가 아닙니다 | 반환값 |
| 16 | `NTK_SHARE_ERROR_INVALID_CHOOSER_ACTION` | 비어 있거나 중복된 액션 ID, `NULL`이거나 빈 아이콘(반환값), 읽을 수 있는 이미지가 아닌 아이콘(완료)입니다. 이전 Sharesheet의 액션은 계속 동작합니다 | 둘 다 |

`CANCELED`는 없습니다. 열기는 Sharesheet가 열리는 즉시 완료되며, 선택 대기의 취소는 그것과 별개입니다.

| Kotlin API | C ABI |
|---|---|
| `shareText` / `shareTextWithActions` | `ntk_share_text`(`ntk_share_text_content`와 `ntk_share_chooser_action`) |
| `shareImage` / `shareImages` / `shareFile` / `shareFiles` | `ntk_share_image` / `_images` / `_file` / `_files` |
| `registerDirectShareTarget` / `removeDirectShareTargets` | `ntk_share_register_direct_target`(`ntk_share_direct_target`) / `ntk_share_remove_direct_targets` |
| `shareForSelection` / `cancelShareSelection` | `ntk_share_text_for_selection` / `ntk_share_cancel_selection` |
| `selections.addListener` | `ntk_share_add_selection_listener` |
| `chooserActions.addListener` | `ntk_share_add_chooser_action_listener` |
| `EventHub.Registration.remove` | `ntk_share_listener_remove` |
| `shareWithCallback` / `cancelPendingCallback` | 없습니다. `ntk_share_text_for_selection`을 사용하십시오 |
| `ShareDomainError` | `ntk_share_error`의 7부터 16까지(같은 순서) |

---

## iOS

시스템 공유 시트(`UIActivityViewController`)입니다. 텍스트·URL·이미지·파일을 단독으로 또는 한 번의 공유에 섞어서 공유할 수 있으며, 제목(Subject), 링크 프리뷰의 제목, 제외할 액티비티 타입을 지정할 수 있습니다. iOS 라이브러리 2.0.0은 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱(`IosLibraryExample`)은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | 산출물 |
|---|---|---|---|
| Swift API | `IosShareManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `ios-native-toolkit-capi-2.0.0.xcframework` |

- 산출물: `dist/1.15.0/ios/`에 두 xcframework와 C 헤더(`include/NativeToolkitC/*.h`)가 있습니다.
- 최소 iOS: 18.0입니다. 라이브러리를 호출하는 Swift 코드는 Xcode 26.3 이상으로 빌드합니다.
- 지원 범위: 전송 전용입니다. 공유 수신(Share Extension)은 포함되지 않습니다.
- 1.x에서 마이그레이션하는 경우: [iOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#ios-라이브러리를-200으로-마이그레이션)을 참조하십시오. 공유와 관련해서는 `ShareError`의 케이스가 바뀌었고([에러 처리](#에러-처리-1) 참조), 완료 핸들러는 `@MainActor @Sendable`이 되었으며, `share`는 `presenter`를 받고([프레젠터와 결과](#프레젠터와-결과) 참조), 공유 시트가 다른 공유 시트 위에 표시되지 않게 되었습니다([같은 턴에서 두 번 공유](#같은-턴에서-두-번-공유) 참조). `ShareRepository`를 직접 구현한 앱은 이를 `Sendable`로 만들고, `present(content:)` 대신 `present(content:presenter:)`를 구현합니다.

아래 섹션은 샘플 앱의 Share 화면 순서를 따릅니다. 마지막의 [C ABI](#c-abi-1)에서는 같은 작업을 C에서 수행하는 방법을 설명합니다.

---

### IosShareManager

`IosShareManager.shared`는 공유의 진입점입니다. 매니저는 `Sendable`이므로 어느 스레드에서나 호출할 수 있습니다.

```swift
import IosLibrary

let shareManager = IosShareManager.shared
```

| 멤버 | 설명 |
|---|---|
| `share(content:presenter:) async throws -> ShareResult` | 공유 시트를 표시하고 어떻게 끝났는지를 반환합니다. `presenter`의 기본값은 `.firstActiveScene`입니다 |
| `share(content:presenter:completion:)` | 같은 작업이며, `Result<ShareResult, ShareError>`를 `completion`에 알립니다. `presenter`에는 기본값이 없습니다 |
| `share(content:completion:)` | 1.x의 콜백 형식으로, `(isSuccess, completed, activityType, errorMessage)`를 알립니다. 항상 `.firstActiveScene`을 사용합니다 |

모델 타입은 `IosLibrary` 모듈에 있습니다.

| 타입 | 내용 |
|---|---|
| `ShareContent` | `items`(`[ShareItem]`, 비어 있으면 안 됨), `subject`, `previewTitle`, `excludedActivityTypes`(원시 식별자). `items` 외에는 모두 기본값이 있습니다 |
| `ShareItem` | `.text(String)`, `.url(String)`, `.imageFile(path:)`, `.file(path:)` |
| `ShareResult` | `completed`(사용자가 시트를 닫은 경우 `false`)와 `activityType`(선택된 액티비티의 원시 식별자 또는 `nil`) |
| `ShareError` | [에러 처리](#에러-처리-1)를 참조하십시오 |
| `PresenterSelection` | 표시할 뷰 컨트롤러를 고르는 방법입니다. [프레젠터와 결과](#프레젠터와-결과)를 참조하십시오 |

<p align="center">
    <img src="images/ios/share/Example_IosShareManager.png" alt="Example_IosShareManager" width="400" />
</p>

---

### 설정

#### 라이브러리 추가

1. `ios-native-toolkit-2.0.0.xcframework`를 Xcode 프로젝트에 추가하고, 타깃의 Frameworks, Libraries, and Embedded Content에서 "Embed & Sign"으로 설정합니다.
2. 공유하는 파일에서 모듈을 임포트합니다.

```swift
import IosLibrary
```

공유에는 초기화가 필요하지 않습니다.

#### 스레드와 표시

- `share`는 어느 스레드에서나 호출할 수 있습니다. 각 콜백 형식의 완료 핸들러는 모든 경로(검증 실패 포함)에서 메인 스레드에서 정확히 한 번 실행되며, 호출 안에서 실행되는 일은 없습니다. `async` 형식은 시트가 끝나면 반환됩니다.
- 공유는 취소할 수 없습니다. 공유를 기다리는 `Task`를 취소해도 공유는 끝나지 않으며, 호출은 시트가 끝날 때 반환됩니다.
- 사용자가 시트를 닫는 것은 에러가 아닙니다. 결과는 `completed == false`가 됩니다.
- 시트는 `presenter`가 고른 뷰 컨트롤러에서 표시됩니다([프레젠터와 결과](#프레젠터와-결과) 참조). iPad에서는 그 뷰 컨트롤러의 뷰 중앙을 기준으로 하는 팝오버가 됩니다. 기준 위치를 지정하는 파라미터는 없습니다. 시트가 나타날 위치를 고르려면 `.viewController(_:)`로 뷰 컨트롤러를 전달하십시오.
- 공유 시트가 다른 공유 시트 위에 표시되는 일은 없습니다. [같은 턴에서 두 번 공유](#같은-턴에서-두-번-공유)를 참조하십시오.
- 앱이 직접 표시한 뷰 컨트롤러(예: 앱 자체의 `UIActivityViewController`)가 아직 표시되는 중이고 그 `present` 호출의 완료 핸들러가 실행되기 전에는 `share`를 호출하지 마십시오. UIKit이 라이브러리의 시트 표시를 거부하고도 시트를 붙잡아 둘 수 있으며, 그러면 공유가 끝나지 않습니다. 공유하기 전에 자신의 `present` 완료 핸들러를 기다리십시오.
- 시트가 표시된 동안 앱이 윈도우, 그 루트 뷰 컨트롤러 또는 씬을 교체하거나, 표시된 `UIActivityViewController`를 계속 붙잡아 두는 경우, 그리고 시스템이 시트의 씬을 연결 해제했지만 시트가 해제되지 않은 경우에는 결과가 보장되지 않습니다.

아래 예제는 샘플과 마찬가지로 `share(content:)`(기본 presenter를 사용하는 `async` 형식)를 사용합니다. SwiftUI `Button`의 액션은 동기이므로 각 호출은 `Task` 안에서 실행합니다.

---

### 텍스트 공유

#### 텍스트 공유

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.text("Shared from IosLibraryExample")])
        )
        // completed == false: 사용자가 시트를 닫았습니다
        print(result.completed, result.activityType ?? "nil")
    } catch {
        // 에러 처리 참조
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareText.png" alt="Example_IosShareManager_ShareText" width="400" />
</p>

---

### URL 공유

#### URL 공유

URL은 문자열로 전달하며, 양 끝의 공백을 제거한 뒤 라이브러리가 검증합니다. `http`와 `https`에는 호스트가 필요하고, `file`은 파일 URL이어야 합니다. 그 밖의 문자열은 빈 문자열을 포함하여 `ShareError.invalidURL`로 실패합니다.

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.url("https://www.apple.com")])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareURL.png" alt="Example_IosShareManager_ShareURL" width="400" />
</p>

#### 프리뷰 포함 URL 공유

`previewTitle`을 지정하면 링크를 가져오기를 기다리지 않고 공유 시트의 헤더에 바로 제목이 표시됩니다. 이 제목은 첫 번째 항목에 적용됩니다. 그 항목이 URL이면 프리뷰에 URL도 포함됩니다.

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(
                items: [.url("https://www.apple.com")],
                previewTitle: "Apple"
            )
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareURLWithPreview.png" alt="Example_IosShareManager_ShareURLWithPreview" width="400" />
</p>

---

### 이미지 공유

#### 이미지 공유

`.imageFile(path:)`에는 로컬 이미지 파일의 전체 경로를 전달합니다. 라이브러리는 이를 `UIImage`로 로드하며, 로드할 수 없으면 `ShareError.imageLoadFailed`로 실패합니다.

```swift
guard let imagePath = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png")?.path else {
    return
}

Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.imageFile(path: imagePath)])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareImage.png" alt="Example_IosShareManager_ShareImage" width="400" />
</p>

#### 여러 이미지 공유

`items`는 여러 요소를 받으므로 여러 이미지를 한 번에 공유할 수 있습니다. 샘플은 번들에 포함된 이미지를 임시 디렉터리의 파일 두 개로 복사하여 사용합니다.

```swift
let imagePaths: [String] = /* 로컬 이미지 파일의 전체 경로 */

Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareMultipleImages.png" alt="Example_IosShareManager_ShareMultipleImages" width="400" />
</p>

---

### 파일 공유

#### 파일 공유

`.file(path:)`에는 로컬 파일의 전체 경로를 전달합니다. 라이브러리는 파일이 존재하는지 확인하고(존재하지 않으면 `ShareError.fileNotFound`) 파일 URL로 공유합니다.

```swift
let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")

Task {
    do {
        try "Shared from IosLibraryExample.".write(to: fileURL, atomically: true, encoding: .utf8)
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.file(path: fileURL.path)])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareFile.png" alt="Example_IosShareManager_ShareFile" width="400" />
</p>

#### 여러 파일 공유

```swift
let fileURLs: [URL] = /* 로컬 파일 URL */

Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareMultipleFiles.png" alt="Example_IosShareManager_ShareMultipleFiles" width="400" />
</p>

---

### 결합 콘텐츠

#### 여러 항목 공유

텍스트, URL, 이미지, 파일 등 서로 다른 종류의 항목을 한 번의 공유에 섞을 수 있습니다.

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [
                .text("Check this out"),
                .url("https://www.apple.com")
            ])
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareMultiple.png" alt="Example_IosShareManager_ShareMultiple" width="400" />
</p>

#### 제목(Subject) 포함 공유

`subject`는 제목을 지원하는 액티비티(예: Mail의 제목란)에서 사용됩니다. `previewTitle`과 마찬가지로 첫 번째 항목에 붙습니다.

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(
                items: [.text("Body text")],
                subject: "Sample Subject"
            )
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareWithSubject.png" alt="Example_IosShareManager_ShareWithSubject" width="400" />
</p>

#### 액티비티 타입 제외

`excludedActivityTypes`에 원시 액티비티 타입 식별자를 전달하면 해당 액티비티가 시트에 표시되지 않습니다.

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(
                items: [.url("https://www.apple.com")],
                excludedActivityTypes: [
                    "com.apple.UIKit.activity.CopyToPasteboard",
                    "com.apple.UIKit.activity.PostToFacebook"
                ]
            )
        )
        print(result.completed, result.activityType ?? "nil")
    } catch {
        print(error.localizedDescription)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareExcludingActivities.png" alt="Example_IosShareManager_ShareExcludingActivities" width="400" />
</p>

---

### 에러 처리

`async` 형식은 `ShareError`를 던지고, `share(content:presenter:completion:)`는 이를 `.failure`로 알립니다. 사용자가 시트를 닫는 것은 에러가 아닙니다(`completed == false`). 모든 케이스는 안정적이며, 임의의 시스템 `Error`를 담는 케이스는 없습니다.

| 에러 | 발생하는 경우 | 설명(`localizedDescription`) |
|---|---|---|
| `noValidItems` | `items`가 비어 있습니다 | `No shareable items were provided.` |
| `invalidURL(String)` | `.url` 항목이 유효한 `http`, `https`, `file` URL이 아닙니다 | `Invalid URL: <value>.` |
| `imageLoadFailed(path:)` | `.imageFile` 항목의 이미지를 로드할 수 없습니다 | `Failed to load image at path: <path>.` |
| `fileNotFound(path:)` | `.file` 항목의 파일이 존재하지 않습니다 | `File not found at path: <path>.` |
| `noRootViewController` | `.firstActiveScene`이 표시할 뷰 컨트롤러를 찾지 못했습니다 | `No root view controller available to present the share sheet.` |
| `notForeground` | `.foreground` 또는 `.viewController(_:)`가 포그라운드의 뷰 컨트롤러를 찾지 못했습니다 | `The app has no view controller in the foreground to present the share sheet.` |
| `presentationFailed` | 시트가 표시되지 않았습니다. 표시할 뷰 컨트롤러가 안정되지 않았거나, UIKit이 표시를 거부했거나, 표시가 끝나기 전에 시트가 해제되었거나, 포그라운드가 공유 시트인 경우입니다([같은 턴에서 두 번 공유](#같은-턴에서-두-번-공유) 참조) | `Failed to present the share sheet.` |
| `dismissedBySystem` | 시트가 결과를 알리지 않고 사라졌습니다. 라이브러리 밖에서 닫혔거나, 씬이 연결 해제되어 시트가 해제된 경우입니다 | `The share sheet was dismissed without a result.` |
| `activityFailed(FailureDetail)` | 선택된 액티비티가 에러를 보고했습니다. `FailureDetail`은 그 `NSError`의 `domain`과 `code`를 담습니다 | `The share activity failed.` |

처음 네 가지에서는 시트가 표시되지 않습니다. 설명은 고정된 영어 문장이며, `invalidURL`, `imageLoadFailed`, `fileNotFound`의 설명에는 전달된 URL 또는 경로가 포함됩니다.

1.x와 달라진 점: `presentationFailed`는 더 이상 `Error`를 담지 않고, `unknown(Error)`는 없어졌으며, `notForeground`, `dismissedBySystem`, `activityFailed`가 새로 추가되었습니다. 1.x 케이스에 맞춰 작성한 `switch`는 더 이상 컴파일되지 않습니다. 케이스가 추가될 수 있으므로 `@unknown default` 분기를 작성하십시오.

샘플의 Error 섹션은 빈 목록, 잘못된 URL, 존재하지 않는 파일, 존재하지 않는 이미지를 공유합니다.

```swift
Task {
    do {
        _ = try await IosShareManager.shared.share(
            content: ShareContent(items: [.url("not a valid url")])
        )
    } catch let error as ShareError {
        switch error {
        case .noValidItems, .invalidURL, .imageLoadFailed, .fileNotFound:
            // 콘텐츠를 공유할 수 없습니다. 시트는 표시되지 않았습니다
            break
        case .noRootViewController, .notForeground:
            // 표시할 뷰 컨트롤러가 없습니다
            break
        case .presentationFailed:
            // 시트가 표시되지 않았습니다
            break
        case .dismissedBySystem:
            // 시트가 결과 없이 사라졌습니다
            break
        case .activityFailed(let detail):
            print(detail.domain, detail.code)
        @unknown default:
            break
        }
    } catch {
        // share(content:presenter:)는 ShareError만 던집니다
    }
}
```

`share(content:completion:)`는 실패를 `isSuccess == false`, `completed == false`, `activityType == nil`과, `errorMessage`로서 위의 설명으로 알립니다. 1.x와 달리 시트가 라이브러리 밖에서 닫힌 경우에도 완료 핸들러가 한 번 호출됩니다(`"The share sheet was dismissed without a result."`).

```swift
IosShareManager.shared.share(
    content: ShareContent(items: [])
) { isSuccess, completed, activityType, errorMessage in
    // isSuccess == false, errorMessage == "No shareable items were provided."
}
```

---

### 프레젠터와 결과

`PresenterSelection`은 시트를 어느 뷰 컨트롤러에서 표시할지 결정합니다.

| 값 | 뷰 컨트롤러 | 표시하기 전 |
|---|---|---|
| `.firstActiveScene`(`async` 형식의 기본값이며, `share(content:completion:)`는 항상 이것을 사용) | 첫 번째 `foregroundActive` 윈도우 씬의 키 윈도우에서 가장 위에 표시된 뷰 컨트롤러 | 기다리지 않고 한 번만 찾습니다. 찾지 못하면 `noRootViewController`로, 그 뷰 컨트롤러가 표시되거나 닫히는 중이거나 무언가를 표시하고 있으면 `presentationFailed`로 실패합니다 |
| `.foreground` | `foregroundActive` 또는 `foregroundInactive` 윈도우 씬의 키 윈도우에서, 닫히는 중이 아닌 가장 위의 뷰 컨트롤러 | 찾지 못하면 `notForeground`로 실패합니다. 그 뷰 컨트롤러가 전환 중이면 전환이 끝나기를 한 번 기다린 뒤 다시 확인하고, 여전히 안정되지 않았으면 `presentationFailed`로 실패합니다 |
| `.viewController(_:)` | 클로저가 반환하는 뷰 컨트롤러. 클로저는 시트를 표시하기 직전에 메인 스레드에서 한 번 호출됩니다 | 클로저가 `nil`을 반환하면 `notForeground`로 실패합니다. 그렇지 않으면 `.foreground`와 같이 한 번만 기다립니다 |

`foregroundInactive`는 앱이 보이지만 활성 상태가 아닌 순간을 가리킵니다. 실행 직후, 그리고 제어 센터나 알림 센터가 앱 위로 내려와 있는 동안입니다. iPad에서 앱의 윈도우 두 개를 나란히 표시하면 둘 다 활성 상태일 수 있으므로, `.firstActiveScene`과 `.foreground`가 사용자가 보고 있지 않은 윈도우를 고를 수 있습니다. 그런 경우에는 `.viewController(_:)`로 뷰 컨트롤러를 전달하십시오.

```swift
// 뷰 컨트롤러 안에서: 이 뷰 컨트롤러가 살아 있는 동안 여기에서 표시합니다.
let presenter: PresenterSelection = .viewController { [weak self] in self }
```

클로저는 시트가 표시될 때까지 보관되므로 뷰 컨트롤러는 약한 참조로 캡처하십시오.

#### 포그라운드에서 공유

```swift
Task {
    do {
        let result = try await IosShareManager.shared.share(
            content: ShareContent(items: [.text("Shared through the Swift API")]),
            presenter: .foreground
        )
        print(result.completed, result.activityType ?? "nil")
    } catch let error as ShareError {
        // 앱이 백그라운드에 있으면 notForeground
        print(error)
    } catch {
        // share(content:presenter:)는 ShareError만 던집니다
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareRequestText.png" alt="Example_IosShareManager_ShareRequestText" width="400" />
</p>

#### 결과 콜백

`share(content:presenter:completion:)`는 같은 결과를 메인 스레드에서 완료 핸들러로 알립니다. 샘플은 탭하고 3초 뒤에 라이브러리 밖에서 시트를 닫습니다. 그러면 완료 핸들러가 `.dismissedBySystem`으로 한 번 호출됩니다.

```swift
IosShareManager.shared.share(
    content: ShareContent(items: [.text("Dismissed from outside after 3 seconds")]),
    presenter: .foreground
) { result in
    switch result {
    case .success(let share):
        print(share.completed, share.activityType ?? "nil")
    case .failure(.dismissedBySystem):
        // 시트가 결과를 알리지 않고 사라졌습니다
        break
    case .failure(let error):
        print(error)
    }
}

DispatchQueue.main.asyncAfter(deadline: .now() + 3) {
    let top = IosDialogManager.shared.foregroundViewController()
    top?.presentingViewController?.dismiss(animated: true)
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareThenDismissFromOutside.png" alt="Example_IosShareManager_ShareThenDismissFromOutside" width="400" />
</p>

#### 같은 턴에서 두 번 공유

공유 시트가 다른 공유 시트 위에 표시되는 일은 없습니다. 공유가 겹치면 다음과 같이 됩니다.

- 메인 큐의 같은 턴에서 두 공유를 요청한 경우: 시트 하나가 표시되고, 다른 공유는 그 시트의 표시가 끝날 때까지(최대 10초) 기다린 뒤 `presentationFailed`로 끝납니다. 둘 중 어느 쪽이 표시될지는 정해져 있지 않으며, 항상 첫 번째 호출인 것은 아닙니다. 완료 핸들러는 각각 정확히 한 번 호출됩니다(1.x에서는 둘 중 하나의 완료 핸들러가 호출되지 않았습니다).
- 포그라운드가 공유 시트(라이브러리의 것이든 앱 자체의 것이든)일 때 요청한 공유는 `presentationFailed`로 끝납니다.
- `.firstActiveScene`은 기다리지 않습니다. 같은 윈도우에서 라이브러리의 공유 시트가 아직 나타나는 중일 때 요청한 공유는 즉시 `presentationFailed`로 끝납니다.
- 라이브러리의 공유 시트가 표시를 마치는 데 10초보다 오래 걸리면(예: 그 사이에 앱이 백그라운드로 이동한 경우), 그 시트를 기다리는 공유는 `presentationFailed`로 끝나며, 그 윈도우에서 라이브러리의 이후 표시(공유, 그리고 `presenter` API로 표시하는 다이얼로그)는 그 시트가 표시를 마치거나 해제될 때까지 즉시 `presentationFailed`로 끝납니다. [스레드와 표시](#스레드와-표시)에서 피하도록 설명한, UIKit이 거부한 시트를 붙잡아 두는 경우 이후에도 마찬가지입니다.

```swift
for number in 1...2 {
    IosShareManager.shared.share(
        content: ShareContent(items: [.text("Share \(number) of two in one turn")]),
        presenter: .foreground
    ) { result in
        // 둘 중 하나는 .failure(.presentationFailed)로 끝납니다
        print(number, result)
    }
}
```

<p align="center">
    <img src="images/ios/share/Example_IosShareManager_ShareTwiceInOneTurn.png" alt="Example_IosShareManager_ShareTwiceInOneTurn" width="400" />
</p>

---

### C ABI

- C에서, 그리고 프레임워크의 C 함수를 호출할 수 있는 언어에서 같은 공유를 사용하기 위한 API입니다. Swift 코드는 대신 `IosShareManager`를 호출합니다.
- `ios-native-toolkit-capi-2.0.0.xcframework`(프레임워크 `IosLibraryCApi`)에는 C ABI와 그 헤더 `NativeToolkitC/*.h`가 포함됩니다. C ABI는 Swift API를 호출하므로, 앱에는 같은 릴리스의 두 xcframework를 모두 포함합니다. 요구 사항과 추가 절차는 매뉴얼 홈의 [지원 플랫폼: iOS](index.ko.md#지원-플랫폼-ios실기기-arm64--simulator-arm64-x86_64)에, 모든 기능에 공통인 규칙은 [C ABI](index.ko.md#c-abi-1)에 있습니다.
- Android의 `Share.h`에는 콘텐츠 종류마다 함수가 있습니다. iOS에는 Swift API와 마찬가지로 여러 종류가 섞인 항목 배열을 받아 결과를 핸들로 반환하는 함수 `ntk_share_content_async` 하나가 있습니다.
- 모든 함수는 어느 스레드에서나 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 콜백과 수락된 호출의 `release`는 메인 큐에서 실행되며, 메인 스레드에서 호출한 경우 함수 안에서 실행되는 일은 없습니다. 다른 스레드에서 호출하면 함수가 반환되기 전에 콜백이 도착할 수 있습니다. 콜백과 요청은 `user_data`로 대응시키십시오. 콜백 안에서 블로킹하지 말고, 콜백 밖으로 예외가 나가지 않게 하십시오.
- `ntk_share_content_async`의 `NTK_SHARE_ERROR_NONE`은 요청이 수락되었음을 뜻합니다. 그 후 콜백이 한 번 호출되고, 이어서 `release`가 호출됩니다. 그 밖의 값은 거부를 뜻합니다. 콜백은 호출되지 않으며, `release`는 호출한 스레드에서 이미 실행되었으므로 `user_data`를 직접 해제하지 마십시오. `NULL` 콜백은 거부됩니다. `release`는 `NULL`이어도 됩니다.
- 라이브러리는 요청(문자열, 항목, 제외할 타입)을 호출이 반환되기 전에 복사합니다. 문자열은 NUL로 끝나는 UTF-8이며, 잘못된 UTF-8은 `NTK_SHARE_ERROR_INVALID_PARAMETER`로 거부됩니다.
- 0으로 채우고 `struct_size`를 설정한 구조체는 모든 필드가 기본값입니다. `ntk_share_request`에서는 제목 없음, 프리뷰 제목 없음, 제외 없음(이때 `excluded_activity_types`는 `NULL`이어도 됩니다)이며 항목도 없으므로, 호출은 `NTK_SHARE_ERROR_EMPTY_CONTENT`로 거부됩니다. `items`와 `item_count`를 설정하십시오. `ntk_share_item`에서는 `value`가 `NULL`인 `NTK_SHARE_ITEM_TEXT`가 되며, 이는 `NTK_SHARE_ERROR_INVALID_PARAMETER`로 거부됩니다. 모든 항목에 `value`가 필요합니다. 예약 필드는 0이어야 합니다. 항목 배열의 모든 요소는 같은 `struct_size`를 가집니다.
- 공유에는 포그라운드가 필요합니다. C ABI는 Swift의 `.foreground`와 마찬가지로 포그라운드의 뷰 컨트롤러에서 표시합니다. 백그라운드에서는 콜백에 `NTK_SHARE_ERROR_NOT_FOREGROUND`가 전달됩니다. C ABI는 뷰 컨트롤러를 고를 수 없습니다. 앱의 윈도우 여러 개를 나란히 표시하는 iPad에서는 어느 윈도우에 시트가 표시될지 정해져 있지 않습니다. iPad에서 시트는 표시하는 뷰의 중앙을 기준으로 하는 팝오버가 됩니다.
- 공유는 취소할 수 없습니다. 취소 함수도 `CANCELED` 값도 없습니다. 콜백과 `release`(그리고 그와 함께 `user_data`)는 시트가 끝날 때까지 보관됩니다. 시트가 표시된 동안 호스트가 윈도우나 루트 뷰 컨트롤러를 교체하거나, 시스템이 씬을 연결 해제했는데 시트가 남아 있는 경우에는 이들이 호출되지 않을 수 있으며, `user_data`는 누수됩니다.
- 결과 핸들(`ntk_share_result*`)은 받는 쪽의 것입니다. 받는 쪽이 콜백 안에서든 나중에든, 어느 스레드에서든 `ntk_share_result_free`로 해제합니다. `ntk_share_result_activity_type`이 반환하는 문자열은 핸들을 해제할 때까지 유효합니다. `ntk_share_result_free(NULL)`은 아무것도 하지 않습니다.
- iOS에서 `ntk_last_system_code()`와 콜백의 `system_code`는 항상 0입니다.

#### 빌드

1. `ios-native-toolkit-2.0.0.xcframework`와 `ios-native-toolkit-capi-2.0.0.xcframework`를 앱 타깃에 추가하고 둘 다 "Embed & Sign"으로 설정합니다.
2. 프레임워크에서 헤더를 `#include <IosLibraryCApi/NativeToolkitC/Share.h>`로 포함하거나, `dist/1.15.0/ios/include`를 Header Search Paths에 추가하고 `#include <NativeToolkitC/Share.h>`라고 작성합니다. `Share.h`는 `Common.h`를 직접 포함합니다.

#### 콘텐츠 공유

```c
static void NTK_CALL on_share_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                     ntk_share_result* result)
{
    /* 메인 스레드에서, 수락된 호출마다 정확히 한 번 호출됩니다. error가 NONE이 아니면 result는 NULL입니다. */
    (void)user_data; (void)system_code;   /* iOS에서 system_code는 항상 0입니다 */
    if (error == NTK_SHARE_ERROR_NONE) {
        if (ntk_share_result_completed(result)) {
            size_t size = 0;
            const char* activity = ntk_share_result_activity_type(result, &size);   /* 알 수 없으면 NULL입니다 */
            (void)activity;
        } else {
            /* 사용자가 시트를 닫았습니다. 에러가 아닙니다. */
        }
        ntk_share_result_free(result);   /* 여기서든 나중에든, 어느 스레드에서든 됩니다 */
        return;
    }
    switch (error) {
    case NTK_SHARE_ERROR_NOT_FOREGROUND:    /* 앱이 백그라운드에 있었습니다. 아무것도 표시되지 않았습니다 */
    case NTK_SHARE_ERROR_SHOW_FAILED:       /* 시트가 표시되지 않았습니다 */
        break;
    case NTK_SHARE_ERROR_INVALID_URI:
    case NTK_SHARE_ERROR_FILE_NOT_FOUND:
    case NTK_SHARE_ERROR_IMAGE_LOAD_FAILED: /* 공유할 수 없는 항목이 있습니다. 아무것도 표시되지 않았습니다 */
        break;
    case NTK_SHARE_ERROR_CANCELED_BY_SYSTEM: /* 시트가 결과 없이 사라졌습니다 */
    case NTK_SHARE_ERROR_ACTIVITY_FAILED:    /* 선택된 액티비티가 에러를 보고했습니다 */
        break;
    default:
        break;
    }
}

static void NTK_CALL on_share_release(void* user_data)
{
    /* 한 번 호출됩니다. 메인 스레드에서 콜백 뒤에, 또는 호출이 거부된 경우 호출한 스레드에서
       호출됩니다. user_data는 여기서 해제합니다. */
    (void)user_data;
}

/* 텍스트와 URL을 한 번의 공유로. 제목, 프리뷰 제목, 제외할 액티비티를 지정합니다. */
static ntk_share_error share_text_and_url(void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_TEXT;
    items[0].value = "Check this out";
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_URL;
    items[1].value = "https://www.apple.com";

    const char* excluded[1];
    excluded[0] = "com.apple.UIKit.activity.PostToFacebook";

    /* 0인 필드는 기본값입니다. 제목 없음, 프리뷰 제목 없음, 제외 없음입니다. */
    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;
    request.subject = "Sample Subject";      /* Swift와 마찬가지로 첫 번째 항목에 붙습니다 */
    request.preview_title = "Apple";
    request.excluded_activity_types = excluded;
    request.excluded_activity_type_count = 1;

    /* 라이브러리는 반환하기 전에 요청을 복사합니다. items가 범위를 벗어나도 됩니다. */
    return ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
}

/* 이미지와 파일을 전체 경로로. */
static ntk_share_error share_image_and_file(const char* image_path, const char* file_path, void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_IMAGE_FILE;
    items[0].value = image_path;
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_FILE;
    items[1].value = file_path;

    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;

    ntk_share_error error = ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 거부되었습니다. 콜백은 호출되지 않으며, on_share_release는 이미 실행되었습니다. */
    }
    return error;
}
```

- 항목의 `value`는 텍스트, URL 또는 전체 경로입니다. 빈 문자열은 호출 시점에 거부되지 않습니다. 비어 있거나 공백뿐인 텍스트는 Swift API와 마찬가지로 그대로 공유됩니다(빈 텍스트가 `NTK_SHARE_ERROR_EMPTY_CONTENT`가 되는 Android와는 다릅니다). URL이나 경로는 라이브러리가 검증하며, 빈 것을 포함하여 Swift API와 마찬가지로 `NTK_SHARE_ERROR_INVALID_URI`, `NTK_SHARE_ERROR_FILE_NOT_FOUND` 또는 `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED`를 콜백으로 알립니다.
- `item_count`가 0이면 `NTK_SHARE_ERROR_EMPTY_CONTENT`를 반환합니다. 범위를 벗어난 항목 `kind`, `NULL`인 `value`, 개수가 0이 아닌데 `NULL`인 배열, `NULL`인 제외 타입은 `NTK_SHARE_ERROR_INVALID_PARAMETER`를 반환합니다.

#### 한 번에 하나의 공유 시트

[같은 턴에서 두 번 공유](#같은-턴에서-두-번-공유)의 규칙은 C에도 적용됩니다.

- 메인 큐의 같은 턴에서 `ntk_share_content_async`를 두 번 호출하면, 한쪽이 시트를 표시하고 다른 쪽은 그 시트의 표시가 끝날 때까지(최대 10초) 기다린 뒤 콜백에 `NTK_SHARE_ERROR_SHOW_FAILED`가 전달됩니다. 어느 쪽이 표시될지는 정해져 있지 않으며, 여러 공유의 콜백 순서도 보장되지 않습니다. 수락된 각 호출에는 콜백과 `release`가 한 번씩 전달됩니다.
- 포그라운드가 공유 시트일 때의 호출에는 `NTK_SHARE_ERROR_SHOW_FAILED`가 전달됩니다.
- 호스트가 직접 표시한 뷰 컨트롤러(예: 호스트 자체의 `UIActivityViewController`)가 아직 표시되는 중이고 그 `present` 호출의 완료 핸들러가 실행되기 전에는 `ntk_share_content_async`를 호출하지 마십시오. UIKit이 라이브러리의 시트 표시를 거부하고도 시트를 붙잡아 둘 수 있으며, 그러면 콜백과 `release`가 호출되지 않을 수 있습니다. 호스트의 `present` 완료 핸들러 이후에 호출하십시오.
- 공유 시트가 표시를 마치는 데 10초보다 오래 걸리면, 기다리던 호출에는 `NTK_SHARE_ERROR_SHOW_FAILED`가 전달되고, 그 윈도우의 이후 공유에도 그 시트가 표시를 마치거나 해제될 때까지 `NTK_SHARE_ERROR_SHOW_FAILED`가 전달됩니다.

#### 에러 값

`ntk_share_error`입니다. 0부터 5까지는 C ABI의 모든 기능에서 같은 의미입니다. 빠진 번호(8, 10부터 16까지)는 iOS가 사용하지 않는 Android `Share.h`의 값입니다.

| 코드 | 이름 | 발생하는 경우 | 반환 방법 |
|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | 수락되었습니다(반환값). 시트가 결과와 함께 끝났습니다(콜백) | 둘 다 |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | `NULL` 요청이나 콜백, 잘못된 UTF-8, 너무 작거나 4096을 넘는 `struct_size`, 0이 아닌 예약 필드, 크기가 서로 다른 항목, 범위를 벗어난 항목 `kind`, `NULL` 값 | 반환값 |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | iOS에서는 반환되지 않습니다 | - |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | 구조체 중 이 버전이 모르는 부분에 0이 아닌 값이 있습니다 | 반환값 |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | C ABI가 모르는 `ShareError` 케이스입니다. 두 xcframework가 같은 릴리스인 동안에는 반환되지 않습니다 | 콜백 |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | iOS에서는 반환되지 않습니다 | - |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | 앱에 포그라운드의 뷰 컨트롤러가 없습니다. 아무것도 표시되지 않았습니다 | 콜백 |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | `item_count`가 0입니다 | 반환값 |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | `NTK_SHARE_ITEM_FILE` 항목의 파일이 존재하지 않습니다 | 콜백 |
| 17 | `NTK_SHARE_ERROR_INVALID_URI` | `NTK_SHARE_ITEM_URL` 항목이 유효한 `http`, `https`, `file` URL이 아닙니다 | 콜백 |
| 18 | `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` | `NTK_SHARE_ITEM_IMAGE_FILE` 항목의 이미지를 로드할 수 없습니다 | 콜백 |
| 19 | `NTK_SHARE_ERROR_SHOW_FAILED` | 시트가 표시되지 않았습니다. 포그라운드의 뷰 컨트롤러가 안정되지 않았거나, UIKit이 거부했거나, 포그라운드가 공유 시트인 경우입니다 | 콜백 |
| 20 | `NTK_SHARE_ERROR_CANCELED_BY_SYSTEM` | 시트가 결과 없이 사라졌습니다. 라이브러리 밖에서 닫혔거나, 씬이 연결 해제되어 시트가 해제된 경우입니다 | 콜백 |
| 21 | `NTK_SHARE_ERROR_ACTIVITY_FAILED` | 선택된 액티비티가 에러를 보고했습니다. 그 domain과 code는 C에 전달되지 않습니다 | 콜백 |

`CANCELED`는 없습니다. 공유는 취소할 수 없으며, 사용자가 시트를 닫은 경우는 `NTK_SHARE_ERROR_NONE`이고 `ntk_share_result_completed`가 0을 반환합니다.

| Swift API | C ABI |
|---|---|
| `share(content:presenter:completion:)`(`.foreground`) | `ntk_share_content_async`(`ntk_share_request`) |
| `ShareItem`의 `.text` / `.url` / `.imageFile(path:)` / `.file(path:)` | `ntk_share_item`(`NTK_SHARE_ITEM_TEXT` / `_URL` / `_IMAGE_FILE` / `_FILE`) |
| `ShareContent.subject` / `previewTitle` / `excludedActivityTypes` | `subject` / `preview_title` / `excluded_activity_types`와 `excluded_activity_type_count` |
| `ShareResult.completed` / `activityType` | `ntk_share_result_completed` / `ntk_share_result_activity_type`, 그 뒤 `ntk_share_result_free` |
| `ShareError` | `ntk_share_error`: `noRootViewController`와 `notForeground`는 6, `noValidItems`는 7, `fileNotFound`는 9, `invalidURL`은 17, `imageLoadFailed`는 18, `presentationFailed`는 19, `dismissedBySystem`은 20, `activityFailed`는 21 |
| `PresenterSelection` | 없습니다. C ABI는 항상 포그라운드에서 표시합니다 |

---

## macOS

macOS에는 두 가지 공유 방법이 있습니다. 사용자가 서비스를 고르는 **피커**(`NSSharingServicePicker`)와, 피커 없이 하나의 서비스를 실행하는 **이름으로 지정한 서비스**(`NSSharingService`)입니다. 후자는 예를 들어 수신자와 제목을 채운 Mail을 실행합니다. 텍스트·URL·이미지·파일을 단독으로 또는 한 번의 공유에 섞어서 공유할 수 있습니다. macOS 라이브러리 2.0.0은 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱(`MacLibraryExample`)은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | 산출물 |
|---|---|---|---|
| Swift API | `MacShareManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_share_*` | `<NativeToolkitC/Share.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`. `mac-native-toolkit-2.0.0.xcframework`와 함께 임베드합니다 |

- 산출물: `dist/1.15.0/mac/`에 두 xcframework와 C 헤더(`include/NativeToolkitC/*.h`)가 있습니다.
- 최소 macOS: 15.0입니다. 라이브러리를 호출하는 Swift 코드는 Xcode 26.3 이상으로 빌드합니다.
- 지원 범위: 전송 전용입니다. 공유 수신(Share Extension)은 포함되지 않습니다.
- 1.x에서 마이그레이션하는 경우: [macOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#macos-라이브러리를-200으로-마이그레이션)을 참조하십시오. 공유와 관련된 변경은 다음과 같습니다.
  - 콜백 형식의 완료 핸들러는 `@MainActor @Sendable`이며 메인 스레드에서 실행됩니다.
  - `ShareError`의 케이스가 바뀌었습니다. `presentationFailed`는 `Error` 대신 `FailureDetail`을 담고, `unknown(Error)`는 없어졌으며, `invalidItem`, `notForeground`, `noPresenter`가 추가되었습니다([에러 처리](#에러-처리-2) 참조).
  - 피커는 라이브러리의 다이얼로그 및 패널과 같은 하나의 큐에서 기다리며([다이얼로그 뒤의 공유](#다이얼로그-뒤의-공유) 참조), 공유는 서비스의 결과를 시간 제한 없이 기다립니다([스레드와 표시](#스레드와-표시-1) 참조).
  - `ShareRepository`를 직접 구현한 앱의 경우, 이 프로토콜은 이제 `Sendable`을 요구합니다.
  - 2.0.0에서 추가된 것: `share(content:presenter:anchor:completion:)`과 그 `async` 형식, `shareViaService(content:serviceName:presenter:completion:)`과 그 `async` 형식, 그리고 타입 `PresenterSelection`과 `ShareAnchor`입니다. `shareViaService(content:serviceName:)`(`async`)와 `share(content:serviceName:completion:)`은 사용 중단(deprecated)되었습니다.

아래 섹션은 샘플 앱의 Share 화면 순서를 따릅니다. 마지막의 [C ABI](#c-abi-2)에서는 같은 작업을 C에서 수행하는 방법을 설명합니다.

---

### MacShareManager

`MacShareManager.shared`는 공유의 진입점입니다. 매니저는 `Sendable`이므로 어느 스레드에서나 호출할 수 있습니다.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ShareSampleView")

let shareManager = MacShareManager.shared
```

| 멤버 | 설명 |
|---|---|
| `share(content:presenter:anchor:completion:)` | 피커를 표시하고 `Result<ShareResult, ShareError>`를 `completion`에 알립니다. `presenter`의 기본값은 `.keyOrMainWindow`, `anchor`의 기본값은 `.presenter`입니다 |
| `share(content:presenter:anchor:) async throws(ShareError) -> ShareResult` | 같은 작업을 `async` 호출로 합니다. 이 형식을 고르려면 `presenter:` 또는 `anchor:`를 전달하십시오(아래 참조) |
| `shareViaService(content:serviceName:presenter:completion:)` | 이름으로 지정한 서비스를 피커와 같은 규칙으로 실행합니다. 같은 큐에서 기다리고, `presenter`를 검사하며, 한 번에 하나만 공유합니다. `presenter`에는 기본값이 없습니다 |
| `shareViaService(content:serviceName:presenter:) async throws(ShareError) -> ShareResult` | 같은 작업을 `async` 호출로 합니다 |
| `canPerform(content:serviceName:) async throws -> Bool` | 이름으로 지정한 서비스가 존재하고 그 콘텐츠를 공유할 수 있는지 반환합니다. 아무것도 표시하지 않습니다 |
| `share(content:) async throws -> ShareResult` | 1.x의 `async` 형식입니다. 키 윈도우 또는 메인 윈도우의 콘텐츠 뷰에 피커를 표시합니다. 윈도우가 없으면 `ShareError.noAnchorView`입니다 |
| `share(content:completion:)` | 1.x의 콜백 형식으로, `(isSuccess, completed, serviceName, errorMessage)`를 알립니다. 피커는 `share(content:)`와 같습니다 |
| `shareViaService(content:serviceName:) async throws`(사용 중단) | 1.x의 이름으로 지정한 서비스입니다. 즉시 실행되며, 큐에서 기다리지 않고 윈도우도 검사하지 않습니다. 다른 공유가 표시되거나 실행되는 동안에는 `ShareError.alreadyInProgress`로 실패합니다(아직 큐에서 기다리는 공유는 해당하지 않습니다) |
| `share(content:serviceName:completion:)`(사용 중단) | 같은 작업을 1.x의 콜백으로 합니다 |

`content`만 전달한 `share(content:)`는 1.x의 `async` 형식을 호출하며, 이 형식은 `any Error`를 던집니다(항상 `ShareError`입니다). 샘플의 피커 버튼은 이 형식을 사용합니다. `presenter:`나 `anchor:`를 전달하는 호출은 `ShareError`만 던지는 2.0.0 형식을 호출합니다. 새 코드에서는 타입이 지정된 `ShareError`를 받을 수 있도록 `share(content:presenter:anchor:)`(또는 그 완료 핸들러 형식)를 호출하십시오. `share(content:)`는 1.x용으로 작성한 코드를 위해 남아 있습니다.

모델 타입은 `MacLibrary` 모듈에 있습니다.

| 타입 | 내용 |
|---|---|
| `ShareContent` | `items`(`[ShareItem]`, 비어 있으면 안 됨), `recipients`와 `subject`(이름으로 지정한 서비스가 사용하며, 피커는 사용하지 않음), `excludedServiceTitles`(피커만 사용). `items` 외에는 모두 기본값이 있습니다 |
| `ShareItem` | `.text(String)`, `.url(String)`, `.imageFile(path:)`, `.file(path:)` |
| `ShareResult` | `completed`(사용자가 피커를 닫거나 서비스를 취소한 경우 `false`)와 `serviceName`(선택된 서비스의 표시 제목 `NSSharingService.title` 또는 `nil`) |
| `ShareError` | [에러 처리](#에러-처리-2)를 참조하십시오 |
| `PresenterSelection` | 피커를 표시할 윈도우를 고르는 방법입니다. [윈도우 선택](#윈도우-선택)을 참조하십시오 |
| `ShareAnchor` | 피커가 나타나는 위치입니다. `.presenter`(선택된 윈도우의 콘텐츠 뷰, 기본값) 또는 `.view(_:rect:)`입니다. [뷰를 앵커로 공유](#뷰를-앵커로-공유)를 참조하십시오 |

<p align="center">
    <img src="images/mac/share/Example_MacShareManager.png" alt="Example_MacShareManager" width="800" />
</p>

---

### 설정

#### 라이브러리 추가

1. `mac-native-toolkit-2.0.0.xcframework`를 Xcode 프로젝트에 추가하고, 타깃의 Frameworks, Libraries, and Embedded Content에서 "Embed & Sign"으로 설정합니다([지원 플랫폼: macOS](index.ko.md#지원-플랫폼-macos-arm64-x86_64) 참조).
2. 공유하는 파일에서 모듈을 임포트합니다.

```swift
import MacLibrary
```

공유에는 초기화가 필요하지 않습니다.

#### 스레드와 표시

- 모든 메서드는 어느 스레드에서나 호출할 수 있습니다. 각 콜백 형식의 완료 핸들러는 모든 경로(검증 실패 포함)에서 메인 스레드에서 정확히 한 번 실행되며, 호출 안에서 실행되는 일은 없습니다. `async` 형식은 공유가 끝나면 반환합니다.
- 사용자가 피커를 닫거나 선택한 서비스를 취소하는 것은 에러가 아닙니다. 결과의 `completed`가 `false`가 됩니다.
- 공유는 취소할 수 없습니다. 공유를 기다리는 `Task`를 취소해도 공유는 끝나지 않습니다.
- 피커는 버튼 클릭 같은 사용자 동작에 대한 응답으로 표시하십시오. 라이브러리는 클릭 후 메인 큐에서 피커를 시작하며, 샘플의 버튼도 이렇게 표시합니다.
- 진행 중인 공유는 한 번에 하나입니다. 다른 공유가 기다리고 있거나, 표시되어 있거나, 그 서비스가 아직 결과를 알리지 않은 동안에 요청한 공유는 `ShareError.alreadyInProgress`로 한 번 완료됩니다. [동시에 두 번 공유](#동시에-두-번-공유)를 참조하십시오.
- 피커는 라이브러리의 다이얼로그 및 패널과 같은 하나의 큐에서 기다립니다. [다이얼로그 뒤의 공유](#다이얼로그-뒤의-공유)를 참조하십시오.
- 앱 자체의 모달 윈도우(앱의 `NSAlert`나 패널)가 열려 있는 동안에는 피커가 표시되지 않습니다. 2.0.0 형식은 `ShareError.noPresenter`로, 1.x 형식은 `ShareError.noAnchorView`로 실패합니다. 앱의 모달 윈도우가 닫힌 뒤에 공유하십시오.
- 공유는 사용자가 피커를 닫거나, 선택한 서비스가 결과를 알리면 끝납니다. 라이브러리는 그 결과를 시간 제한 없이 기다립니다. 계약 범위 밖이며 알려진 약점은 다음과 같습니다.
  - 결과를 알리지 않는 서비스가 있으면 그 공유가 계속 진행 중으로 남고, 이후의 모든 공유가 `alreadyInProgress`로 실패합니다. 다이얼로그와 패널은 막히지 않습니다. 피커는 닫힐 때 큐의 차례를 돌려주기 때문입니다. macOS 26에서는 그런 서비스가 발견되지 않았습니다(Mail과 Copy를 확인했습니다). 공유가 끝나지 않으면 사용자에게 서비스의 윈도우를 닫도록 안내하십시오.
  - 결과를 알린 서비스가 나중의 공유의 서비스가 실행되는 동안 두 번째로 알리는 경우, 그 두 번째 알림은 나중의 공유의 결과와 구별할 수 없습니다.
- 파일과 이미지는 경로로 전달합니다. 샌드박스 앱에서는 앱이 그 경로를 읽을 수 있어야 합니다(예: 앱의 컨테이너 안의 파일, 또는 프로세스가 살아 있는 동안 사용자가 열기 패널에서 고른 파일).

아래 예제는 샘플과 마찬가지로 `async` 형식을 사용합니다. SwiftUI `Button`의 액션은 동기이므로 각 호출은 `Task` 안에서 실행합니다.

---

### 피커 - 기본

#### 텍스트 공유

```swift
Task {
    do {
        let result = try await MacShareManager.shared.share(
            content: ShareContent(items: [.text("Shared from MacLibraryExample")])
        )
        // completed == false: 사용자가 피커를 닫았거나 서비스를 취소함
        logger.debug("completed: \(result.completed, privacy: .public), service: \(result.serviceName ?? "nil", privacy: .public)")
    } catch let error as ShareError {
        // 에러 처리 참조
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    } catch {
        // share(content:)는 ShareError만 던집니다
    }
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareText.png" alt="Example_MacShareManager_ShareText" width="800" />
</p>

#### URL 공유

URL은 문자열로 전달하며, 라이브러리가 양 끝의 공백을 제거한 뒤 검사합니다. `http`와 `https`는 호스트가 필요하고, `file`은 파일 URL이어야 합니다. 그 밖의 문자열은 빈 문자열을 포함해 `ShareError.invalidURL`로 실패합니다.

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.url("https://www.apple.com")])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareURL.png" alt="Example_MacShareManager_ShareURL" width="800" />
</p>

#### 이미지 공유

`.imageFile(path:)`는 로컬 이미지 파일의 전체 경로를 받습니다. 라이브러리는 이를 `NSImage`로 불러오며, 불러오지 못하면 `ShareError.imageLoadFailed`로 실패합니다. 에셋 카탈로그의 이미지에는 경로가 없으므로, 샘플은 `test-image` 에셋을 임시 PNG 파일로 렌더링합니다.

```swift
guard let image = NSImage(named: "test-image"),
      let tiffData = image.tiffRepresentation,
      let bitmap = NSBitmapImageRep(data: tiffData),
      let pngData = bitmap.representation(using: .png, properties: [:])
else { return }

let imageURL = FileManager.default.temporaryDirectory
    .appendingPathComponent("share-sample-image-\(UUID().uuidString).png")

Task {
    try pngData.write(to: imageURL)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.imageFile(path: imageURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareImage.png" alt="Example_MacShareManager_ShareImage" width="800" />
</p>

#### 파일 공유

`.file(path:)`는 로컬 파일의 전체 경로를 받습니다. 라이브러리는 파일이 존재하는지 확인하고(없으면 `ShareError.fileNotFound`) 파일 URL로 공유합니다.

```swift
let fileURL = FileManager.default.temporaryDirectory.appendingPathComponent("share-sample.txt")

Task {
    try "Shared from MacLibraryExample.".write(to: fileURL, atomically: true, encoding: .utf8)
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [.file(path: fileURL.path)])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareFile.png" alt="Example_MacShareManager_ShareFile" width="800" />
</p>

---

### 피커 - 여러 항목

#### 여러 이미지 공유

`items`에는 여러 항목을 넣을 수 있으므로 여러 이미지를 한 번에 공유할 수 있습니다. 샘플은 하나의 이미지 에셋을 두 개의 임시 파일로 렌더링합니다.

```swift
let imagePaths: [String] = /* full paths of local image files */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: imagePaths.map { .imageFile(path: $0) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareMultipleImages.png" alt="Example_MacShareManager_ShareMultipleImages" width="800" />
</p>

#### 여러 파일 공유

```swift
let fileURLs: [URL] = /* local file URLs */

Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: fileURLs.map { .file(path: $0.path) })
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareMultipleFiles.png" alt="Example_MacShareManager_ShareMultipleFiles" width="800" />
</p>

#### 텍스트와 URL 공유

종류가 다른 항목(텍스트, URL, 이미지, 파일)을 한 번의 공유에 섞을 수 있습니다.

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(items: [
            .text("Check this out"),
            .url("https://www.apple.com")
        ])
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareTextAndURL.png" alt="Example_MacShareManager_ShareTextAndURL" width="800" />
</p>

---

### 피커 - 필터

#### 특정 서비스 제외하고 공유

`excludedServiceTitles`는 표시 제목(`NSSharingService.title`)으로 서비스를 피커에서 숨깁니다. 이는 최선의 노력(best-effort)입니다. 피커가 노출하는 서비스에는 안정적인 식별자가 없고 제목은 현지화될 수 있으므로, 모든 환경에서 제목이 일치한다고는 할 수 없습니다. 정확한 제어가 필요한 경우에는 대신 이름으로 지정한 서비스를 실행하십시오([개별 서비스 직접 실행](#개별-서비스-직접-실행) 참조).

라이브러리 밖에서 만든 서비스의 제목이 U+0000을 포함하는 경우는 지원하지 않습니다. 제외가 그 제목과 일치하는지는 검증되지 않았습니다(그런 서비스는 알려져 있지 않습니다).

```swift
Task {
    let result = try await MacShareManager.shared.share(
        content: ShareContent(
            items: [.url("https://www.apple.com")],
            excludedServiceTitles: ["Add to Reading List"]
        )
    )
    logger.debug("completed: \(result.completed, privacy: .public)")
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareExcludingServices.png" alt="Example_MacShareManager_ShareExcludingServices" width="800" />
</p>

---

### 개별 서비스 직접 실행

#### Mail 직접 실행으로 공유

`shareViaService(content:serviceName:presenter:)`는 피커 없이 하나의 서비스를 실행합니다. `serviceName`은 `"com.apple.share.Mail.compose"` 같은 `NSSharingService.Name`의 원시 값입니다. `recipients`와 `subject`는 서비스에 전달됩니다. 피커는 이들을 사용하지 않으며, 이름으로 지정한 서비스는 `excludedServiceTitles`를 사용하지 않습니다.

요청은 피커의 규칙을 따릅니다. 라이브러리의 큐에서 기다리고, 서비스가 시작되기 전에 `presenter`를 검사하며(`.applicationModal`은 `noPresenter`로, `.foreground`는 앱이 백그라운드에 있으면 `notForeground`로 실패합니다), 다른 공유가 완료되지 않은 동안에는 `alreadyInProgress`로 완료됩니다. 알 수 없는 이름이거나 그 콘텐츠를 공유할 수 없는 서비스이면 `ShareError.serviceUnavailable`로 실패합니다. 서비스는 시작될 때 큐의 차례를 돌려주므로, 서비스가 실행되는 동안에도 다이얼로그를 열 수 있습니다.

```swift
Task {
    do {
        let result = try await MacShareManager.shared.shareViaService(
            content: ShareContent(
                items: [.text("Body text")],
                recipients: ["test@example.com"],
                subject: "Sample Subject"
            ),
            serviceName: "com.apple.share.Mail.compose",
            presenter: .keyOrMainWindow
        )
        logger.debug("completed: \(result.completed, privacy: .public)")
    } catch {
        // 2.0.0 형식은 ShareError만 던집니다. 코드를 로그에 남깁니다. 일부 케이스의 값에는 URL, 경로, 이름이 들어 있습니다.
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

<p align="center">
    <img src="images/mac/share/Example_MacShareManager_ShareViaMail.png" alt="Example_MacShareManager_ShareViaMail" width="800" />
</p>

사용 중단된 `shareViaService(content:serviceName:)`와 `share(content:serviceName:completion:)`은 1.x와 마찬가지로 서비스를 즉시 실행합니다. 큐에서 기다리지 않으며 윈도우도 검사하지 않습니다. 다른 공유가 표시되거나 실행되는 동안에는 `alreadyInProgress`로 실패하며, 아직 큐에서 기다리는 공유는 이들을 막지 않습니다. `.keyOrMainWindow`(피커가 사용하는 윈도우) 또는 `.foreground`를 사용하는 위의 형식으로 옮기십시오.

#### 서비스 실행 가능 여부 확인

`canPerform(content:serviceName:)`은 이름으로 지정한 서비스가 존재하고 그 콘텐츠를 공유할 수 있는지 알려 줍니다. 예를 들어 사용자가 클릭하기 전에 버튼을 활성화할 때 사용합니다. 아무것도 표시하지 않으며 큐에도 들어가지 않습니다. 콘텐츠를 변환할 수 없으면 항목 에러(`invalidURL`, `imageLoadFailed`, `fileNotFound`)를 던지고, 알 수 없는 이름에는 `false`를 반환합니다.

```swift
Task {
    let canPerform = try await MacShareManager.shared.canPerform(
        content: ShareContent(items: [.text("Body text")]),
        serviceName: "com.apple.share.Mail.compose"
    )
    logger.debug("canPerform: \(canPerform, privacy: .public)")
}
```

---

### 에러 처리

2.0.0 형식은 `ShareError`를 던지며, `Result`를 받는 콜백 형식은 이를 `.failure`로 알립니다. 사용자가 피커를 닫는 것은 에러가 아닙니다(`completed == false`). 모든 케이스에는 안정적인 `errorCode`가 있으며, 임의의 시스템 `Error`를 담는 케이스는 없습니다.

| 에러 | `errorCode` | 발생 조건 | `errorMessage` |
|---|---|---|---|
| `noValidItems` | 1401 | `items`가 비어 있음 | `No shareable items were provided.` |
| `invalidURL(String)` | 1402 | `.url` 항목이 유효한 `http`, `https`, `file` URL이 아님 | `Invalid URL: <value>.` |
| `imageLoadFailed(path:)` | 1403 | `.imageFile` 항목의 이미지를 불러올 수 없음 | `Failed to load image at path: <path>.` |
| `fileNotFound(path:)` | 1404 | `.file` 항목의 파일이 존재하지 않음 | `File not found at path: <path>.` |
| `noAnchorView` | 1405 | 1.x 형식이 키 윈도우나 메인 윈도우를 찾지 못했거나, 앱의 모달 윈도우가 열려 있었음. 또는 `ShareAnchor.view(_:rect:)`의 클로저가 `nil`을 반환함 | `No key window available to anchor the sharing picker.` |
| `serviceUnavailable(name:)` | 1406 | 이름으로 지정한 서비스를 알 수 없거나 그 항목을 공유할 수 없음 | `Sharing service unavailable: <name>.` |
| `presentationFailed(FailureDetail)` | 1407 | 서비스가 에러를 알림. `FailureDetail`에 그 `domain`과 `code`가 들어 있음 | `Failed to share: <domain> <code>.` |
| `alreadyInProgress` | 1408 | 다른 공유가 수락되었고 아직 완료되지 않음 | `A share operation is already in progress.` |
| `invalidItem` | 1409 | C ABI가 읽을 수 없었던 항목. Swift API는 알리지 않음 | `An item cannot be shared.` |
| `notForeground` | 1410 | `presenter`가 `.foreground`이고 앱이 포그라운드에 있지 않음 | `The app is not in the foreground.` |
| `noPresenter` | 1411 | 2.0.0 형식이 윈도우를 찾지 못했거나, 앱의 모달 윈도우가 열려 있었거나, `presenter`가 `.applicationModal`이었음 | `No window to anchor the sharing picker.` |

`errorDescription`(따라서 `localizedDescription`)도 같은 문장입니다. 문장은 로그용의 고정된 영어 문장입니다. `invalidURL`, `imageLoadFailed`, `fileNotFound`, `serviceUnavailable`의 문장에는 전달한 값이 들어가므로, 그 값이 비공개인 곳에서는 로그에 남기지 마십시오.

1.x에서 바뀐 점: `presentationFailed`는 `Error` 대신 `FailureDetail`을 담고, `unknown(Error)`(1499)는 없어졌으며, `invalidItem`, `notForeground`, `noPresenter`가 추가되었습니다. 1.x의 케이스에 맞춰 작성한 `switch`는 더 이상 컴파일되지 않습니다. 라이브러리는 library evolution을 사용해 빌드되므로, 라이브러리의 열거형에 대한 `switch`는 모든 케이스를 나열하더라도 `@unknown default` 분기가 필요합니다.

샘플의 Error 섹션은 빈 목록, 잘못된 URL, 없는 파일, 없는 이미지를 공유하고, 알 수 없는 서비스를 실행합니다.

```swift
Task {
    do {
        _ = try await MacShareManager.shared.share(
            content: ShareContent(items: [.file(path: "/nonexistent/share-missing.txt")])
        )
    } catch let error as ShareError {
        switch error {
        case .noValidItems, .invalidURL, .imageLoadFailed, .fileNotFound, .invalidItem:
            // 콘텐츠를 공유할 수 없으므로 아무것도 표시되지 않음
            break
        case .noAnchorView, .noPresenter, .notForeground:
            // 피커를 표시할 윈도우가 없음
            break
        case .alreadyInProgress:
            // 다른 공유가 아직 완료되지 않음
            break
        case .serviceUnavailable:
            // 알 수 없거나 항목을 공유할 수 없는 이름 지정 서비스
            break
        case .presentationFailed(let detail):
            logger.error("domain: \(detail.domain, privacy: .public), code: \(detail.code, privacy: .public)")
        @unknown default:
            break
        }
    } catch {
        // share(content:)는 ShareError만 던집니다
    }
}

Task {
    do {
        _ = try await MacShareManager.shared.shareViaService(
            content: ShareContent(items: [.text("Body text")]),
            serviceName: "invalid.service",
            presenter: .keyOrMainWindow
        )
    } catch {
        // ShareError.serviceUnavailable(name: "invalid.service"), errorCode 1406
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`share(content:completion:)`은 실패를 `isSuccess == false`, `completed == false`, `serviceName == nil`과 함께 위의 메시지를 `errorMessage`로 알립니다.

```swift
MacShareManager.shared.share(
    content: ShareContent(items: [])
) { isSuccess, completed, serviceName, errorMessage in
    // isSuccess == false, errorMessage == "No shareable items were provided."
}
```

---

### 프레젠터와 앵커

샘플의 2.0.0 API 섹션은 `share(content:presenter:anchor:completion:)`을 사용합니다.

#### 윈도우 선택

`PresenterSelection`은 피커를 어느 윈도우에 표시할지, 그리고 먼저 무엇을 검사할지를 정합니다.

| 값 | 윈도우 | 찾지 못한 경우 |
|---|---|---|
| `.keyOrMainWindow`(`share`의 기본값) | 키 윈도우, 없으면 메인 윈도우 | `noPresenter` |
| `.foreground` | 같은 윈도우이며, 앱이 활성 상태이고 윈도우가 보이며 최소화되지 않고 활성 Space에 있어야 함 | `notForeground` |
| `.window(_:)` | 클로저가 반환하는 윈도우. 클로저는 메인 스레드에서 한 번 호출됨 | `noPresenter` |
| `.applicationModal`(다이얼로그의 기본값) | 공유에서는 받지 않음. 피커는 윈도우가 필요한 팝오버이기 때문 | 아무것도 표시하기 전에 항상 `noPresenter` |

윈도우는 콘텐츠 뷰가 있고, 패널도 아니며 열려 있는 모달 세션의 윈도우도 아닐 때 대상이 됩니다. 앱에 윈도우가 여러 개 있으면 사용자가 작업 중인 윈도우를 전달하십시오.

```swift
// NSWindowController나 자신의 윈도우를 아는 뷰에서: 약하게 캡처합니다.
let presenter: PresenterSelection = .window { [weak window] in window }
```

#### 뷰를 앵커로 공유

`ShareAnchor.view(_:rect:)`는 피커를 앱의 뷰(예: 공유를 시작한 버튼)에 붙이며, 위치는 그 뷰의 좌표계에서 `rect`입니다(`nil`이면 뷰의 bounds). 클로저는 피커가 표시되기 직전에 메인 스레드에서 한 번 호출됩니다. 뷰는 약하게(weak) 캡처하십시오. 클로저가 `nil`을 반환하면 공유는 `noAnchorView`로 실패합니다. 뷰를 앵커로 지정하면 `presenter`가 검사하는 윈도우는 그 뷰의 윈도우가 됩니다. 샘플은 표시용 뷰의 오른쪽 절반에 피커를 붙입니다.

```swift
let bounds = holder.view?.bounds ?? .zero
let rect = CGRect(x: bounds.midX, y: bounds.minY, width: bounds.width / 2, height: bounds.height)

MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                             anchor: .view({ [holder] in holder.view }, rect: rect)) { result in
    switch result {
    case .success(let share):
        logger.debug("completed: \(share.completed, privacy: .public)")
    case .failure(let error):
        logger.error("errorCode: \(error.errorCode, privacy: .public)")
    }
}
```

`holder`는 표시용 뷰의 `NSView`에 대한 약한 참조를 보관하는 샘플의 작은 `@MainActor` 클래스입니다.

#### 동시에 두 번 공유

요청은 요청한 순서대로 메인 큐에서 수락됩니다. 한 번의 동작으로 요청한 두 공유 중 먼저 수락된 쪽이 표시되고, 다른 쪽은 수락될 때 결정되어 `alreadyInProgress`(1408)로 한 번 완료되며 시스템에는 도달하지 않습니다. 두 완료 핸들러의 순서는 보장되지 않습니다. 샘플은 두 요청을 서로 다른 뷰에 앵커로 붙이므로, 피커가 어느 요청의 것인지 알 수 있습니다.

```swift
for (request, holder) in [(1, leftAnchor), (2, rightAnchor)] {
    MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")]),
                                 anchor: .view({ [holder] in holder.view }, rect: nil)) { result in
        // 둘 중 하나는 .failure(.alreadyInProgress)로 완료됩니다
        logger.debug("request: \(request, privacy: .public)")
    }
}
```

#### 다이얼로그 뒤의 공유

피커는 라이브러리의 다이얼로그 및 패널과 같은 하나의 큐에서 기다립니다([다이얼로그 기능](dialog.ko.md) 참조).

- 라이브러리의 다이얼로그나 패널이 열려 있는(또는 기다리는) 동안에 요청한 공유는 그것이 닫힌 뒤에 표시됩니다.
- 피커가 표시되어 있는 동안에 요청한 다이얼로그는 피커가 닫힌 뒤에 열립니다. 사용자가 서비스를 고른 경우에는 그 즉시입니다. 서비스가 실행되는 동안에도 다이얼로그를 열 수 있습니다.

샘플은 한 번의 동작으로 알림 다이얼로그와 공유를 요청합니다. 알림 다이얼로그의 OK를 누른 뒤에 피커가 나타납니다.

```swift
let alert = DialogRequest.alert(title: "The share waits for this dialog", message: nil, style: .informational,
                                buttons: [DialogButton(title: "OK", isDefault: true)],
                                suppression: nil, icon: nil, onHelp: nil)
MacDialogManager.shared.show(alert) { result in
    // 알림 다이얼로그의 응답
}
MacShareManager.shared.share(content: ShareContent(items: [.text("Shared from MacLibraryExample")])) { result in
    // 알림 다이얼로그가 닫힌 뒤에 열린 피커 다음에 옵니다
}
```

---

### C ABI

- C에서, 그리고 프레임워크의 C 함수를 호출할 수 있는 언어(C#, Rust, Dart 등)에서 같은 공유를 사용하기 위한 API입니다. Swift 코드는 대신 `MacShareManager`를 호출합니다.
- `mac-native-toolkit-capi-2.0.0.xcframework`(프레임워크 `MacLibraryCApi`)에는 C ABI와 그 헤더 `NativeToolkitC/*.h`가 포함됩니다. C ABI는 Swift API를 호출하므로, 앱에는 같은 릴리스의 두 xcframework를 모두 임베드합니다. 요구 사항과 추가 절차는 매뉴얼 홈의 [지원 플랫폼: macOS](index.ko.md#지원-플랫폼-macos-arm64-x86_64)에, 모든 기능에 공통인 규칙은 [C ABI](index.ko.md#c-abi-2)에 있습니다.
- 함수는 두 개입니다. `ntk_share_content_async`는 여러 종류가 섞인 항목 배열에 대해 피커를 표시하며, 제외할 서비스 제목을 지정할 수 있습니다. `ntk_share_with_service_async`는 이름으로 지정한 서비스를 수신자와 제목과 함께 실행합니다. 둘 다 결과를 핸들로 반환합니다.
- 모든 함수는 어느 스레드에서나 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 콜백과 수락된 호출의 `release`는 메인 스레드에서 실행되며, 메인 스레드에서 호출한 경우 함수 안에서 실행되는 일은 없습니다. 다른 스레드에서 호출하면 함수가 반환되기 전에 콜백이 도착할 수 있습니다. 콜백과 요청은 `user_data`로 대응시키십시오. 콜백 안에서 블로킹하지 말고, 콜백 밖으로 예외가 나가지 않게 하십시오.
- 공유 함수의 `NTK_SHARE_ERROR_NONE`은 요청이 수락되었음을 뜻합니다. 그 후 콜백이 한 번 호출되고, 이어서 `release`가 호출됩니다. 그 밖의 값은 거부를 뜻합니다. 콜백은 호출되지 않으며, `release`는 호출한 스레드에서 이미 실행되었으므로 `user_data`를 직접 해제하지 마십시오. `NULL` 콜백은 거부됩니다. `release`는 `NULL`이어도 됩니다.
- 라이브러리는 요청(문자열과 항목)을 호출이 반환되기 전에 복사합니다. 문자열은 NUL로 끝나는 UTF-8이며, 잘못된 UTF-8은 `NTK_SHARE_ERROR_INVALID_PARAMETER`로 거부됩니다.
- 0으로 채우고 `struct_size`를 설정한 구조체는 모든 필드가 기본값입니다. 제외 없음, 수신자 없음, 제목 없음(이때 배열은 `NULL`이어도 됩니다)이며 항목도 없으므로, 호출은 `NTK_SHARE_ERROR_EMPTY_CONTENT`로 거부됩니다. `items`와 `item_count`를 설정하십시오. 0으로 채운 `ntk_share_item`은 `value`가 `NULL`인 `NTK_SHARE_ITEM_TEXT`가 되며, 이는 `NTK_SHARE_ERROR_INVALID_PARAMETER`로 거부됩니다. 모든 항목에 `value`가 필요합니다. 예약 필드는 0이어야 하며, 항목 배열의 모든 요소는 같은 `struct_size`를 가집니다.
- 공유에는 포그라운드가 필요합니다. C ABI는 Swift API의 `.foreground`와 같은 윈도우(활성 앱의 키 윈도우 또는 메인 윈도우로, 보이며 최소화되지 않고 활성 Space에 있는 것)를 사용하며, 그 윈도우의 콘텐츠 뷰에 피커를 붙입니다. 백그라운드에서, 또는 윈도우가 없는 앱(메뉴 막대 앱)에서는 콜백에 `NTK_SHARE_ERROR_NOT_FOREGROUND`가 전달됩니다. C ABI는 윈도우도 앵커 뷰도 고를 수 없습니다.
- 공유는 취소할 수 없습니다. 취소 함수도 `CANCELED` 값도 없습니다. 콜백과 `release`(그리고 그와 함께 `user_data`)는 공유가 끝날 때까지, 즉 사용자가 피커를 닫거나 선택한 서비스가 결과를 알릴 때까지 보관됩니다. 결과를 알리지 않는 서비스는 계약 범위 밖입니다. 그 경우 콜백은 오지 않으며, 이후의 공유는 `NTK_SHARE_ERROR_SHOW_FAILED`를 받습니다.
- 결과 핸들(`ntk_share_result*`)은 받는 쪽의 것입니다. 받는 쪽이 콜백 안에서든 나중에든, 어느 스레드에서든 `ntk_share_result_free`로 해제합니다. `ntk_share_result_service_name`이 반환하는 문자열은 핸들을 해제할 때까지 유효합니다. `ntk_share_result_free(NULL)`은 아무것도 하지 않습니다.
- macOS에서 `ntk_last_system_code()`와 콜백의 `system_code`는 항상 0입니다.

#### 빌드

1. `mac-native-toolkit-2.0.0.xcframework`와 `mac-native-toolkit-capi-2.0.0.xcframework`를 앱 타깃에 추가하고 둘 다 "Embed & Sign"으로 설정합니다.
2. 프레임워크에서 헤더를 `#include <MacLibraryCApi/NativeToolkitC/Share.h>`로 포함하거나, `dist/1.15.0/mac/include`를 Header Search Paths에 추가하고 `#include <NativeToolkitC/Share.h>`라고 작성합니다. `Share.h`는 `Common.h`를 직접 포함합니다.

#### 피커로 공유

```c
static void NTK_CALL on_share_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                     ntk_share_result* result)
{
    /* 메인 스레드에서, 수락된 호출마다 정확히 한 번. error가 NONE이 아니면 result는 NULL입니다. */
    (void)user_data; (void)system_code;   /* macOS에서 system_code는 항상 0 */
    if (error == NTK_SHARE_ERROR_NONE) {
        if (ntk_share_result_completed(result)) {
            size_t size = 0;
            const char* service = ntk_share_result_service_name(result, &size);   /* "Mail" 등. 없으면 NULL */
            (void)service;
        } else {
            /* 사용자가 피커를 닫았거나 서비스를 취소했습니다. 에러가 아닙니다. */
        }
        ntk_share_result_free(result);   /* 여기서 또는 나중에, 어느 스레드에서든 */
        return;
    }
    switch (error) {
    case NTK_SHARE_ERROR_NOT_FOREGROUND:    /* 포그라운드에 윈도우가 없으므로 아무것도 표시되지 않음 */
    case NTK_SHARE_ERROR_SHOW_FAILED:       /* 다른 공유가 진행 중이거나, 모달 윈도우가 열려 있거나, 앵커가 없음 */
        break;
    case NTK_SHARE_ERROR_INVALID_URI:
    case NTK_SHARE_ERROR_FILE_NOT_FOUND:
    case NTK_SHARE_ERROR_IMAGE_LOAD_FAILED: /* 항목을 공유할 수 없으므로 아무것도 표시되지 않음 */
        break;
    case NTK_SHARE_ERROR_NO_SHARE_TARGET:   /* 이름 지정 서비스를 알 수 없거나 항목을 공유할 수 없음 */
    case NTK_SHARE_ERROR_ACTIVITY_FAILED:   /* 서비스가 에러를 보고함 */
        break;
    default:
        break;
    }
}

static void NTK_CALL on_share_release(void* user_data)
{
    /* 한 번: 메인 스레드에서 콜백 뒤에, 또는 호출이 거부되면 호출한 스레드에서.
       여기서 user_data를 해제합니다. */
    (void)user_data;
}

/* 텍스트와 URL을 한 번에 공유하며, "Add to Reading List" 서비스는 제외합니다. */
static ntk_share_error share_text_and_url(void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_TEXT;
    items[0].value = "Check this out";
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_URL;
    items[1].value = "https://www.apple.com";

    const char* excluded[1];
    excluded[0] = "Add to Reading List";   /* 표시 제목. 최선의 노력으로 대응시킵니다 */

    /* 0으로 채운 필드가 기본값입니다: 제외 없음. */
    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;
    request.excluded_service_titles = excluded;
    request.excluded_service_title_count = 1;

    /* 라이브러리는 반환하기 전에 요청을 복사하므로 items가 범위를 벗어나도 됩니다. */
    return ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
}

/* 이미지와 파일, 전체 경로로 지정합니다. */
static ntk_share_error share_image_and_file(const char* image_path, const char* file_path, void* user_data)
{
    ntk_share_item items[2];
    memset(items, 0, sizeof(items));
    items[0].struct_size = (uint32_t)sizeof(items[0]);
    items[0].kind = NTK_SHARE_ITEM_IMAGE_FILE;
    items[0].value = image_path;
    items[1].struct_size = (uint32_t)sizeof(items[1]);
    items[1].kind = NTK_SHARE_ITEM_FILE;
    items[1].value = file_path;

    ntk_share_request request;
    memset(&request, 0, sizeof(request));
    request.struct_size = (uint32_t)sizeof(request);
    request.items = items;
    request.item_count = 2;

    ntk_share_error error = ntk_share_content_async(&request, &on_share_result, user_data, &on_share_release);
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 거부됨: 콜백은 없으며, on_share_release는 이미 실행되었습니다. */
    }
    return error;
}
```

- 항목의 `value`는 텍스트, URL 또는 전체 경로입니다. 빈 문자열은 호출 시점에 거부되지 않습니다. 라이브러리는 URL이나 경로를 빈 것까지 포함해 검사하며, Swift API와 마찬가지로 `NTK_SHARE_ERROR_INVALID_URI`, `NTK_SHARE_ERROR_FILE_NOT_FOUND`, `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED`를 콜백으로 알립니다.
- `item_count`가 0이면 항목을 읽기 전에 `NTK_SHARE_ERROR_EMPTY_CONTENT`를 반환합니다. 범위를 벗어난 항목 `kind`, `NULL`인 `value`, 개수가 0이 아닌데 `NULL`인 배열, `NULL`인 제외 제목은 `NTK_SHARE_ERROR_INVALID_PARAMETER`를 반환합니다.
- 라이브러리 밖에서 만든 서비스의 제목이 U+0000을 포함하는 경우는 제외에서 지원하지 않습니다([특정 서비스 제외하고 공유](#특정-서비스-제외하고-공유) 참조).

#### 이름으로 지정한 서비스로 공유

`service_name`은 `NSSharingService.Name`의 원시 값입니다. `NULL`과 `""`는 `NTK_SHARE_ERROR_INVALID_PARAMETER`를 반환합니다(`callback` 인수를 검사한 다음, `request`를 검사하기 전에 검사합니다). 알 수 없는 이름이거나 그 항목을 공유할 수 없는 서비스이면 `NTK_SHARE_ERROR_NO_SHARE_TARGET`으로 완료됩니다. 피커의 규칙(포그라운드, 한 번에 하나의 공유, 다이얼로그와 같은 큐)이 적용됩니다.

```c
static void NTK_CALL on_mail_result(void* user_data, ntk_share_error error, uint32_t system_code,
                                    ntk_share_result* result)
{
    (void)user_data; (void)system_code;
    if (error != NTK_SHARE_ERROR_NONE) {
        /* 알 수 없는 서비스이면 NO_SHARE_TARGET, 그 밖에 NOT_FOREGROUND, SHOW_FAILED... */
        return;
    }
    int32_t completed = ntk_share_result_completed(result);              /* 0: Mail에서 취소됨 */
    const char* service = ntk_share_result_service_name(result, NULL);   /* out_size는 NULL이어도 됨 */
    (void)completed; (void)service;
    ntk_share_result_free(result);
}

ntk_share_item item;
memset(&item, 0, sizeof(item));
item.struct_size = (uint32_t)sizeof(item);
item.kind = NTK_SHARE_ITEM_TEXT;
item.value = "Body text";

const char* recipients[1] = { "test@example.com" };

ntk_share_service_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.items = &item;
request.item_count = 1;
request.recipients = recipients;           /* recipient_count가 0이면 NULL이어도 됨 */
request.recipient_count = 1;
request.subject = "Sample Subject";        /* NULL: 제목 없음 */

/* 해제할 것이 없으면 user_data와 release는 NULL이어도 됩니다. */
ntk_share_error error = ntk_share_with_service_async("com.apple.share.Mail.compose", &request,
                                                     &on_mail_result, NULL, NULL);
if (error != NTK_SHARE_ERROR_NONE) {
    /* 거부됨: 콜백 없음. */
}
```

#### 한 번에 하나의 공유

[동시에 두 번 공유](#동시에-두-번-공유)와 [다이얼로그 뒤의 공유](#다이얼로그-뒤의-공유)의 규칙이 C에도 적용됩니다.

- 다른 공유(피커 또는 이름으로 지정한 서비스)가 수락되고 아직 완료되지 않은 동안에는, 공유 호출이 `NTK_SHARE_ERROR_NONE`을 반환하고 그 콜백은 수락 직후에 `NTK_SHARE_ERROR_SHOW_FAILED`를 받습니다. 그 공유는 시스템에 도달하지 않습니다. 여러 공유의 콜백 순서는 보장되지 않습니다.
- 라이브러리의 다이얼로그나 패널이 열려 있는 동안에 수락된 공유는 그것이 닫힌 뒤에 표시되고, 피커가 표시되어 있는 동안에 수락된 다이얼로그는 피커가 닫힌 뒤에 열립니다.
- 호스트 자체의 모달 윈도우가 열려 있는 동안에 수락된 공유는 피커 없이 `NTK_SHARE_ERROR_SHOW_FAILED`를 받습니다.

#### 에러 값

`ntk_share_error`입니다. 0부터 5까지는 C ABI의 모든 기능에서 같은 의미입니다. macOS가 반환하지 않는 번호도 선언되어 있는 것은 값이 모든 OS에서 같기 때문입니다.

| 코드 | 이름 | 발생 조건 | 반환 경로 | Swift API |
|---|---|---|---|---|
| 0 | `NTK_SHARE_ERROR_NONE` | 수락됨(반환값), 공유가 결과와 함께 끝남(콜백) | 둘 다 | - |
| 1 | `NTK_SHARE_ERROR_INVALID_PARAMETER` | `NULL`인 요청이나 콜백, `NULL`이거나 빈 `service_name`, 잘못된 UTF-8, 2.0.0의 크기보다 작거나 4096보다 큰 `struct_size`, 0이 아닌 예약 필드, 크기가 다른 항목, 범위를 벗어난 항목 `kind`, `NULL`인 값, 개수가 0이 아닌데 `NULL`인 배열 | 반환값 | `invalidItem` |
| 2 | `NTK_SHARE_ERROR_NOT_INITIALIZED` | macOS에서는 반환하지 않음 | - | - |
| 3 | `NTK_SHARE_ERROR_NOT_SUPPORTED` | 이 버전이 모르는 구조체 부분에 0이 아닌 값이 있음 | 반환값 | - |
| 4 | `NTK_SHARE_ERROR_UNKNOWN` | C ABI가 모르는 `ShareError` 케이스. 두 xcframework가 같은 릴리스인 동안에는 반환하지 않음 | 콜백 | - |
| 5 | `NTK_SHARE_ERROR_OUT_OF_MEMORY` | macOS에서는 반환하지 않음 | - | - |
| 6 | `NTK_SHARE_ERROR_NOT_FOREGROUND` | 포그라운드에 윈도우가 없음. 아무것도 표시되지 않음 | 콜백 | `notForeground` |
| 7 | `NTK_SHARE_ERROR_EMPTY_CONTENT` | `item_count`가 0 | 반환값 | `noValidItems` |
| 8 | `NTK_SHARE_ERROR_NO_SHARE_TARGET` | 이름으로 지정한 서비스를 알 수 없거나 그 항목을 공유할 수 없음 | 콜백 | `serviceUnavailable` |
| 9 | `NTK_SHARE_ERROR_FILE_NOT_FOUND` | `NTK_SHARE_ITEM_FILE` 항목의 파일이 존재하지 않음 | 콜백 | `fileNotFound` |
| 17 | `NTK_SHARE_ERROR_INVALID_URI` | `NTK_SHARE_ITEM_URL` 항목이 유효한 `http`, `https`, `file` URL이 아님 | 콜백 | `invalidURL` |
| 18 | `NTK_SHARE_ERROR_IMAGE_LOAD_FAILED` | `NTK_SHARE_ITEM_IMAGE_FILE` 항목의 이미지를 불러올 수 없음 | 콜백 | `imageLoadFailed` |
| 19 | `NTK_SHARE_ERROR_SHOW_FAILED` | 다른 공유가 수락되었고 아직 완료되지 않았거나, 호스트의 모달 윈도우가 열려 있거나, 피커를 붙일 뷰가 없었음 | 콜백 | `alreadyInProgress`, `noPresenter`, `noAnchorView` |
| 21 | `NTK_SHARE_ERROR_ACTIVITY_FAILED` | 서비스가 에러를 알림. 그 도메인과 코드는 C에 전달되지 않음 | 콜백 | `presentationFailed` |

macOS는 10부터 16(Android의 `Share.h`의 값)과 20(`NTK_SHARE_ERROR_CANCELED_BY_SYSTEM`. 서비스가 해제되는 것을 공유의 끝으로 보지 않습니다)을 반환하지 않습니다. `CANCELED`는 없습니다. 공유는 취소할 수 없으며, 사용자가 피커를 닫은 경우는 `NTK_SHARE_ERROR_NONE`이고 `ntk_share_result_completed`가 0을 반환합니다.

| Swift API | C ABI |
|---|---|
| `.foreground`와 `.presenter`를 지정한 `share(content:presenter:anchor:completion:)` | `ntk_share_request`를 받는 `ntk_share_content_async` |
| `.foreground`를 지정한 `shareViaService(content:serviceName:presenter:completion:)` | `ntk_share_service_request`를 받는 `ntk_share_with_service_async` |
| `ShareItem` `.text` / `.url` / `.imageFile(path:)` / `.file(path:)` | `NTK_SHARE_ITEM_TEXT` / `_URL` / `_IMAGE_FILE` / `_FILE`을 지정한 `ntk_share_item` |
| `ShareContent.excludedServiceTitles` | `excluded_service_titles`와 `excluded_service_title_count` |
| `ShareContent.recipients` / `subject` | `recipients`와 `recipient_count` / `subject` |
| `ShareResult.completed` / `serviceName` | `ntk_share_result_completed` / `ntk_share_result_service_name`, 그 후 `ntk_share_result_free` |
| `ShareError` | `ntk_share_error`(위의 표 참조) |
| `PresenterSelection`, `ShareAnchor` | 없음. C ABI는 항상 포그라운드 윈도우의 콘텐츠 뷰를 사용합니다 |
| `canPerform(content:serviceName:)` | 없음 |
| 사용 중단된 `shareViaService(content:serviceName:)`(즉시 실행) | 없음 |
