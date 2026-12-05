# Clipboard 기능

Language:

- 日本語: [clipboard.ja.md](clipboard.ja.md)
- English: [clipboard.md](clipboard.md)
- 한국어（이 페이지）

← [매뉴얼 홈으로 돌아가기](index.ko.md)

---

## 목차

- [Android](#android)
  - [AndroidClipboardManager](#androidclipboardmanager)
    - [스레드와 콜백](#스레드와-콜백)
  - [설정](#설정)
    - [Gradle 의존성](#gradle-의존성)
  - [복사](#복사)
    - [일반 텍스트 복사](#일반-텍스트-복사)
    - [일반 텍스트 복사（빈 문자열）](#일반-텍스트-복사빈-문자열)
    - [HTML 텍스트 복사](#html-텍스트-복사)
    - [URI 복사](#uri-복사)
    - [여러 텍스트 복사](#여러-텍스트-복사)
  - [복사 - 민감 정보](#복사---민감-정보)
    - [민감 정보 텍스트 복사](#민감-정보-텍스트-복사)
  - [읽기 / 확인](#읽기--확인)
    - [클립보드 읽기](#클립보드-읽기)
    - [데이터 존재 여부 확인](#데이터-존재-여부-확인)
    - [메타데이터 가져오기](#메타데이터-가져오기)
  - [지우기](#지우기)
    - [클립보드 지우기](#클립보드-지우기)
  - [변경 감시](#변경-감시)
    - [감시 시작](#감시-시작)
    - [감시 중지](#감시-중지)
  - [에러 처리](#에러-처리)
  - [C ABI](#c-abi)
    - [빌드](#빌드)
    - [초기화](#초기화)
    - [복사와 지우기](#복사와-지우기)
    - [읽기와 조회](#읽기와-조회)
    - [변경 이벤트](#변경-이벤트)
    - [에러 값](#에러-값)
- [iOS](#ios)
  - [IosClipboardManager](#iosclipboardmanager)
    - [스레드](#스레드)
    - [두 가지 호출 방식](#두-가지-호출-방식)
    - [기본값](#기본값)
  - [설정](#설정-1)
  - [스코프](#스코프)
    - [일반 페이스트보드 사용](#일반-페이스트보드-사용)
    - [이름 있는 페이스트보드 생성](#이름-있는-페이스트보드-생성)
    - [이름만 참조(생성하지 않음)](#이름만-참조생성하지-않음)
    - [고유 페이스트보드 생성](#고유-페이스트보드-생성)
    - [활성 페이스트보드 삭제](#활성-페이스트보드-삭제)
    - [이름 있는 / 고유 페이스트보드는 영속 저장소가 아닙니다](#이름-있는--고유-페이스트보드는-영속-저장소가-아닙니다)
  - [복사](#복사-1)
    - [일반 텍스트 복사](#일반-텍스트-복사-1)
    - [일반 텍스트 복사(빈 문자열)](#일반-텍스트-복사빈-문자열-1)
    - [HTML 텍스트 복사](#html-텍스트-복사-1)
    - [URL 복사](#url-복사)
    - [이미지 파일 복사](#이미지-파일-복사)
    - [이미지 데이터 복사](#이미지-데이터-복사)
    - [색상 복사](#색상-복사)
    - [커스텀 데이터 복사](#커스텀-데이터-복사)
    - [여러 텍스트 복사](#여러-텍스트-복사-1)
    - [다중 표현 복사](#다중-표현-복사)
  - [복사 옵션](#복사-옵션)
    - [localOnly를 지정해 복사](#localonly를-지정해-복사)
    - [expirationDate를 지정해 복사](#expirationdate를-지정해-복사)
  - [추가](#추가)
    - [일반 텍스트 추가](#일반-텍스트-추가)
    - [URL 추가](#url-추가)
    - [추가는 개인정보 옵션을 이어받지 않습니다](#추가는-개인정보-옵션을-이어받지-않습니다)
  - [읽기 / 확인](#읽기--확인-1)
    - [읽기](#읽기)
    - [데이터 읽기](#데이터-읽기)
    - [스냅샷](#스냅샷)
    - [스냅샷(타입 지정)](#스냅샷타입-지정)
    - [개인정보: 권한 요청과 접근 알림](#개인정보-권한-요청과-접근-알림)
  - [비동기 로드](#비동기-로드)
    - [텍스트 로드](#텍스트-로드)
    - [URL 로드](#url-로드)
    - [이미지 로드](#이미지-로드)
    - [파일 로드](#파일-로드)
    - [모든 로드 취소](#모든-로드-취소)
  - [감지](#감지)
    - [패턴 감지](#패턴-감지)
    - [값 감지](#값-감지)
    - [number와 probableWebSearch는 클립보드 전체를 분류합니다](#number와-probablewebsearch는-클립보드-전체를-분류합니다)
    - [감지에는 취소 토큰이 없습니다](#감지에는-취소-토큰이-없습니다)
  - [변경 감시](#변경-감시-1)
    - [감시 시작](#감시-시작-1)
    - [감시 중지](#감시-중지-1)
    - [포그라운드 복귀 시 변경 확인](#포그라운드-복귀-시-변경-확인)
  - [붙여넣기 컨트롤](#붙여넣기-컨트롤)
    - [붙여넣기 컨트롤 생성](#붙여넣기-컨트롤-생성)
  - [지우기](#지우기-1)
  - [에러 처리](#에러-처리-1)
  - [로드 하나 취소(RequestBox)](#로드-하나-취소requestbox)
    - [텍스트를 로드한 뒤 바로 취소](#텍스트를-로드한-뒤-바로-취소)
    - [미리 취소한 박스로 텍스트 로드](#미리-취소한-박스로-텍스트-로드)
  - [C ABI](#c-abi-1)
    - [빌드](#빌드-1)
    - [페이스트보드](#페이스트보드)
    - [복사하기](#복사하기)
    - [복사 옵션, 추가, 지우기](#복사-옵션-추가-지우기)
    - [읽어 오기](#읽어-오기)
    - [로드와 취소](#로드와-취소)
    - [감지하기](#감지하기)
    - [변경 이벤트](#변경-이벤트-1)
    - [에러 값](#에러-값-1)
- [macOS](#macos)
  - [1.x에서 바뀐 점](#1x에서-바뀐-점)
  - [MacClipboardManager](#macclipboardmanager)
    - [스레드](#스레드-1)
    - [두 가지 호출 방식](#두-가지-호출-방식-1)
    - [콘텐츠는 타입 식별자와 바이트의 딕셔너리입니다](#콘텐츠는-타입-식별자와-바이트의-딕셔너리입니다)
    - [기본값](#기본값-1)
    - [개인정보 보호: macOS가 묻는 것](#개인정보-보호-macos가-묻는-것)
  - [설정](#설정-2)
  - [스코프](#스코프-1)
    - [이름 있는 페이스트보드 생성](#이름-있는-페이스트보드-생성-1)
    - [고유 페이스트보드 생성](#고유-페이스트보드-생성-1)
    - [현재 페이스트보드 삭제](#현재-페이스트보드-삭제)
    - [general 삭제(에러 1508)](#general-삭제에러-1508)
    - [빈 이름으로 페이스트보드 생성(에러 1505)](#빈-이름으로-페이스트보드-생성에러-1505)
  - [복사](#복사-2)
    - [텍스트 복사](#텍스트-복사)
    - [URL 복사](#url-복사-1)
    - [이미지 복사](#이미지-복사)
    - [여러 항목 복사](#여러-항목-복사)
    - [여러 표현 복사](#여러-표현-복사)
    - [부분 붙여넣기 콘텐츠 복사](#부분-붙여넣기-콘텐츠-복사)
    - [빈 콘텐츠 복사(에러 1501)](#빈-콘텐츠-복사에러-1501)
    - [표현이 없는 항목 복사(에러 1502)](#표현이-없는-항목-복사에러-1502)
  - [복사 옵션](#복사-옵션-1)
    - [localOnly의 기본값은 true입니다](#localonly의-기본값은-true입니다)
  - [추가](#추가-1)
    - [복사한 뒤 추가](#복사한-뒤-추가)
    - [추가는 추가 대상의 개인정보 설정을 이어받습니다](#추가는-추가-대상의-개인정보-설정을-이어받습니다)
    - [소유권을 잃은 상태에서 추가(에러 1511)](#소유권을-잃은-상태에서-추가에러-1511)
  - [읽기 / 확인](#읽기--확인-2)
    - [읽기](#읽기-1)
    - [특정 타입 읽기](#특정-타입-읽기)
    - [스냅샷](#스냅샷-1)
    - [타입 필터를 지정한 스냅샷](#타입-필터를-지정한-스냅샷)
    - [빈 필터를 지정한 스냅샷(에러 1512)](#빈-필터를-지정한-스냅샷에러-1512)
    - [Access Behavior](#access-behavior)
  - [감지](#감지-1)
    - [패턴 감지](#패턴-감지-1)
    - [값 감지](#값-감지-1)
    - [메타데이터 감지](#메타데이터-감지)
    - [패턴을 지정하지 않은 감지(에러 1503)](#패턴을-지정하지-않은-감지에러-1503)
    - [감지 하나 취소(RequestBox)](#감지-하나-취소requestbox)
  - [변경 감시](#변경-감시-2)
    - [감시 시작](#감시-시작-2)
    - [잘못된 간격(에러 1523)](#잘못된-간격에러-1523)
    - [감시 중지](#감시-중지-2)
    - [여러 수신자(changes)](#여러-수신자changes)
    - [포그라운드 복귀 시 변경 확인](#포그라운드-복귀-시-변경-확인-1)
  - [붙여넣기 컨트롤](#붙여넣기-컨트롤-1)
    - [잘못된 타입 식별자(에러 1504)](#잘못된-타입-식별자에러-1504)
  - [지우기](#지우기-2)
  - [에러 처리](#에러-처리-2)
    - [1514와 1515에 대하여](#1514와-1515에-대하여)
    - [일반적인 사용에서는 발생하지 않는 에러 코드](#일반적인-사용에서는-발생하지-않는-에러-코드)
  - [C ABI](#c-abi-2)
    - [빌드](#빌드-2)
    - [페이스트보드](#페이스트보드-1)
    - [복사하기](#복사하기-1)
    - [복사 옵션, 추가, 지우기](#복사-옵션-추가-지우기-1)
    - [읽어 오기](#읽어-오기-1)
    - [감지하기](#감지하기-1)
    - [변경 이벤트](#변경-이벤트-2)
    - [에러 값](#에러-값-2)
    - [Swift API와의 대응](#swift-api와의-대응)
- [Windows](#windows)
  - [설정](#설정-3)
    - [소유자 STA 스레드](#소유자-sta-스레드)
    - [동기와 비동기 작업](#동기와-비동기-작업)
    - [쓰기 옵션](#쓰기-옵션)
  - [초기화 / 라이프사이클](#초기화--라이프사이클)
    - [세션 생성](#세션-생성)
    - [히스토리 이벤트 핸들러](#히스토리-이벤트-핸들러)
    - [종료 처리](#종료-처리)
    - [파기 가능 여부 확인](#파기-가능-여부-확인)
  - [복사](#복사-3)
    - [일반 텍스트 복사](#일반-텍스트-복사-2)
    - [빈 문자열 복사](#빈-문자열-복사)
    - [HTML 복사](#html-복사)
    - [파일 복사](#파일-복사)
    - [이미지 복사](#이미지-복사-1)
    - [사용자 정의 형식 복사](#사용자-정의-형식-복사)
    - [여러 형식 동시 복사](#여러-형식-동시-복사)
  - [쓰기 옵션](#쓰기-옵션-1)
  - [붙여넣기](#붙여넣기)
    - [일반 텍스트 붙여넣기](#일반-텍스트-붙여넣기)
    - [HTML 붙여넣기](#html-붙여넣기)
    - [파일 붙여넣기](#파일-붙여넣기)
    - [이미지 붙여넣기](#이미지-붙여넣기)
    - [사용자 정의 형식 붙여넣기](#사용자-정의-형식-붙여넣기)
  - [검사 / 지우기](#검사--지우기)
    - [형식 존재 여부](#형식-존재-여부)
    - [형식 목록 가져오기](#형식-목록-가져오기)
    - [우선 형식 가져오기](#우선-형식-가져오기)
    - [클립보드 지우기](#클립보드-지우기-1)
  - [지연 렌더링](#지연-렌더링)
    - [형식 예약](#형식-예약)
    - [부분 상태 복구](#부분-상태-복구)
  - [히스토리](#히스토리)
    - [히스토리 사용 가능 여부](#히스토리-사용-가능-여부)
    - [히스토리 목록 가져오기](#히스토리-목록-가져오기)
    - [히스토리 항목 복원](#히스토리-항목-복원)
    - [히스토리 항목 삭제](#히스토리-항목-삭제)
    - [고정되지 않은 히스토리 지우기](#고정되지-않은-히스토리-지우기)
    - [요청 취소](#요청-취소)
  - [에러 처리](#에러-처리-3)
  - [C ABI](#c-abi-3)
    - [세션, 리스너, 종료](#세션-리스너-종료)
    - [쓰기](#쓰기)
    - [읽기와 검사](#읽기와-검사)
    - [지연 렌더링](#지연-렌더링-1)
    - [클립보드 히스토리](#클립보드-히스토리)

---

## Android

Android 12 (API 31) 이상의 시스템 클립보드(`ClipboardManager`)입니다. Android 라이브러리는 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱은 Kotlin API를 사용합니다.

| API | 이름 | 헤더 / 패키지 | 산출물 |
|---|---|---|---|
| Kotlin API | `AndroidClipboardManager` | `com.jonghyunkim.nativetoolkit.clipboard` | `android-native-toolkit-2.0.0.aar` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `android-native-toolkit-capi-2.0.0.aar` |

- 최소 SDK: Android 12 (API 31)
- 민감한 콘텐츠 미리보기 억제: Android 13 (API 33) 이상
- 지원 범위: 복사(일반 텍스트, HTML, URI, 여러 텍스트), 민감 정보 복사, 읽기, 메타데이터 확인, 지우기, 클립보드 변경 감시입니다.

Android 라이브러리 2.0.0에서는 Kotlin 패키지가 `android.library.*`에서 `com.jonghyunkim.nativetoolkit.*`로 바뀌었습니다. 1.x 기준으로 작성한 코드는 그대로는 컴파일되지 않습니다. [Android 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#android-라이브러리를-200으로-마이그레이션)을 참고하세요.

### AndroidClipboardManager

`AndroidClipboardManager`는 클립보드의 진입점입니다. `getInstance(context)`는 프로세스에 하나뿐인 인스턴스를 반환합니다. Application Context만 보관하므로 어떤 `Context`를 전달해도 됩니다.

```kotlin
import com.jonghyunkim.nativetoolkit.clipboard.AndroidClipboardManager
import com.jonghyunkim.nativetoolkit.clipboard.domain.error.ClipboardDomainError
import com.jonghyunkim.nativetoolkit.clipboard.domain.model.ClipContent

// 샘플 앱처럼 컴포저블 안에서 가져옵니다. 그 밖의 위치에서는 getInstance를 직접 호출합니다.
val context = LocalContext.current
val clipboardManager = remember(context) { AndroidClipboardManager.getInstance(context) }
```

복사, 읽기, 확인, 지우기 작업은 동기입니다. 결과를 반환하거나 `ClipboardDomainError`를 발생시킵니다([에러 처리](#에러-처리) 참고). 1.x의 진입점인 `ClipboardUseCases(context)`와 `ClipboardChangeMonitor`도 계속 공개되어 있지만, 권장하는 진입점은 `AndroidClipboardManager`이며 C ABI가 호출하는 것도 이쪽입니다.

#### 스레드와 콜백

| 작업 | 스레드 |
|---|---|
| `copyPlainText`, `copyHtmlText`, `copyUri`, `copyMultipleText`, `clear`, `read`, `hasClip`, `getDescription`, `errorCodeOf` | 모든 스레드에서 호출할 수 있습니다. 호출한 스레드에서 실행되며, 시스템 호출이 반환되면 반환합니다 |
| `startObserving`, `stopObserving`, `isObserving` | 메인 스레드 전용입니다. 다른 스레드에서는 `IllegalStateException`이 발생합니다 |
| `changes.addListener`, `EventHub.Registration.remove` | 메인 스레드 전용입니다. 다른 스레드에서는 `IllegalStateException`이 발생합니다 |
| `changes`의 리스너 | 메인 스레드에서 호출됩니다. 리스너가 던진 예외는 잡아서 로그로 남기며, 다른 리스너는 그대로 호출됩니다 |

---

### 설정

#### Gradle 의존성

`dist/1.15.0/android/`에는 AAR과, 이를 POM과 함께 담은 파일 기반 Maven 저장소 `m2/`가 있습니다. `m2/`에서 라이브러리를 해석하는 방법을 권장합니다. Gradle이 라이브러리가 의존하는 androidx 라이브러리도 함께 해석하기 때문입니다.

**settings.gradle.kts:**

```kotlin
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
        // dist/1.15.0/android/m2를 프로젝트에 복사한 것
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

대신 `android-native-toolkit-2.0.0.aar`를 파일로 추가하면 Gradle이 그 의존성을 알 수 없으므로 직접 선언해야 합니다. 두 방법의 절차, 의존성 목록, 라이브러리가 매니페스트에 추가하는 권한은 [라이브러리 통합 방법](index.ko.md#라이브러리-통합-방법)에 정리되어 있습니다.

| 요구 사항 | 값 |
|---|---|
| `minSdk` | 31 이상 |
| `compileSdk` | 36 이상 |
| Kotlin 컴파일러(Kotlin에서 호출하는 경우) | 2.1 이상 |

라이브러리는 초기화 처리를 androidx.startup(`InitializationProvider`)에 등록합니다. 클립보드는 이에 의존하지 않습니다. androidx.startup을 비활성화한 앱에서도 클립보드 작업은 모두 동작합니다. 그런 앱은 다른 기능을 위해 `LibraryRuntime.ensureInitialized(activity)`(`com.jonghyunkim.nativetoolkit.common.runtime`)에 현재 Activity를 전달해 라이브러리를 초기화합니다. [라이브러리 통합 방법](index.ko.md#라이브러리-통합-방법)을 참고하세요.

클립보드에는 권한도 매니페스트 설정도 필요하지 않습니다. `content://` URI를 복사하려면([URI 복사](#uri-복사) 참고) 그 파일을 제공할 수 있는 `FileProvider`가 필요합니다. 샘플 앱은 라이브러리가 Share 기능을 위해 선언한 것을 재사용합니다. 그 authority는 `<applicationId>.native_toolkit.share.fileprovider`이며, 앱의 files, cache, 외부 files 디렉터리를 제공합니다. 자체 프로바이더를 쓰려는 앱은 `FileProvider`의 서브클래스(예: `class ClipboardFileProvider : FileProvider()`)를 자체 authority로 선언합니다. `androidx.core.content.FileProvider` 자체를 다시 선언하면 매니페스트 병합에서 라이브러리의 항목과 충돌합니다.

---

### 복사

복사할 때마다 클립보드 전체가 하나의 클립으로 바뀝니다. 모든 `ClipContent`는 선택 사항인 `label`(기본값 `""`)과 `isSensitive`(기본값 `false`, [복사 - 민감 정보](#복사---민감-정보) 참고)를 받습니다.

#### 일반 텍스트 복사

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
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainText.png" alt="Example_ClipboardSampleScreen_CopyPlainText" width="400" />
</p>

#### 일반 텍스트 복사（빈 문자열）

빈 문자열은 허용되며 예외가 발생하지 않습니다.

```kotlin
clipboardManager.copyPlainText(ClipContent.PlainText(text = ""))
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyPlainTextEmpty.png" alt="Example_ClipboardSampleScreen_CopyPlainTextEmpty" width="400" />
</p>

#### HTML 텍스트 복사

`htmlText`는 비어 있으면 안 됩니다(`ClipboardDomainError.EmptyContent`). `plainText`는 HTML을 지원하지 않는 앱이 붙여넣는 일반 텍스트 대체 값입니다.

```kotlin
clipboardManager.copyHtmlText(
    ClipContent.HtmlText(plainText = "Hello", htmlText = "<b>Hello</b>")
)
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyHtmlText.png" alt="Example_ClipboardSampleScreen_CopyHtmlText" width="400" />
</p>

#### URI 복사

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
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyUri.png" alt="Example_ClipboardSampleScreen_CopyUri" width="400" />
</p>

#### 여러 텍스트 복사

여러 일반 텍스트를 하나의 클립에 담습니다(하나의 `ClipData`에 텍스트마다 항목 하나를 저장합니다). 리스트는 비어 있으면 안 됩니다(`ClipboardDomainError.EmptyItemList`).

```kotlin
clipboardManager.copyMultipleText(
    ClipContent.MultipleText(texts = listOf("first", "second", "third"))
)
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_CopyMultipleText.png" alt="Example_ClipboardSampleScreen_CopyMultipleText" width="400" />
</p>

---

### 복사 - 민감 정보

`isSensitive = true`를 지정하면 복사한 내용을 민감 정보(비밀번호, 일회용 코드 등)로 표시할 수 있습니다. 라이브러리는 클립에 `ClipDescription.EXTRA_IS_SENSITIVE`를 설정합니다.

- Android 13 (API 33) 이상에서는 시스템 표준 복사 확인 UI가 콘텐츠 미리보기를 억제합니다.
- Android 12L (API 32) 이하에서는 시스템 확인 UI 자체가 없으므로, 복사 후 직접 피드백(`Toast` 등)을 표시해야 합니다.

#### 민감 정보 텍스트 복사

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

### 읽기 / 확인

#### 클립보드 읽기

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
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_ReadClipboard.png" alt="Example_ClipboardSampleScreen_ReadClipboard" width="400" />
</p>

#### 데이터 존재 여부 확인

```kotlin
val hasClip: Boolean = clipboardManager.hasClip()
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_HasClip.png" alt="Example_ClipboardSampleScreen_HasClip" width="400" />
</p>

#### 메타데이터 가져오기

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
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_GetDescription.png" alt="Example_ClipboardSampleScreen_GetDescription" width="400" />
</p>

---

### 지우기

#### 클립보드 지우기

```kotlin
clipboardManager.clear()
```

<p align="center">
    <img src="images/android/clipboard/Example_ClipboardSampleScreen_ClearClipboard.png" alt="Example_ClipboardSampleScreen_ClearClipboard" width="400" />
</p>

---

### 변경 감시

클립보드 감시는 프로세스에 하나이며, `changes`의 모든 리스너(와 C ABI의 리스너)가 공유합니다. 감시와 리스너 등록은 별개입니다.

- `startObserving()`과 `stopObserving()`은 하나뿐인 시스템 리스너를 시작하고 중지합니다. 둘 다 이미 그 상태라면 아무것도 하지 않습니다. 상태는 `isObserving()`으로 확인할 수 있습니다.
- `changes.addListener`는 리스너를 추가하고 그 `EventHub.Registration`을 반환합니다. 리스너는 감시 중일 때만 변경을 받습니다. 등록된 리스너가 하나도 없는 동안 도착한 변경은 버려집니다.
- 리스너를 제거해도 감시는 멈추지 않으며, 감시를 중지하면 모든 리스너에 대해 멈춥니다.

이들은 모두 메인 스레드 전용이며, 리스너도 메인 스레드에서 호출됩니다. 감시는 앱이 포그라운드에 있는 동안에만 확실히 동작합니다. 앱에 입력 포커스가 없는 동안에는 시스템이 변경을 알리지 않습니다(Android 10 이상).

#### 감시 시작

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

#### 감시 중지

```kotlin
clipboardManager.stopObserving()
```

구독하는 쪽은 각자 해제될 때 자신의 리스너를 제거합니다. 중지는 사정이 다릅니다. 감시는 프로세스에 하나이므로 `stopObserving()`은 `changes`의 모든 구독자(와 C ABI의 리스너)에 대해 감시를 멈춥니다. 위 예처럼 감시의 소유자가 하나인 경우와 달리, 각 구독자의 해제 처리에서 호출하면 처음 닫힌 화면이 다른 모든 화면의 감시를 멈추게 됩니다. 여러 곳에서 감시하는 앱은 시작과 중지를 한 곳에 맡깁니다. 예를 들어 앱 쪽에서 참조 카운트를 두고, 첫 구독자가 생길 때 `startObserving()`을, 마지막 구독자가 떠날 때 `stopObserving()`을 호출합니다.

---

### 에러 처리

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

### C ABI

- C에서, 그리고 C 함수를 호출할 수 있는 언어(C#, Dart, Rust, Go 등)에서 같은 클립보드를 사용하기 위한 API입니다. Kotlin과 Java 앱은 대신 `AndroidClipboardManager`를 직접 호출합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있으며 메인 스레드를 **기다리지 않습니다**. 복사, 지우기, 읽기, 조회는 호출한 스레드에서 실행되어 결과를 반환합니다. `ntk_clipboard_start_observing`과 `ntk_clipboard_stop_observing`은 메인 스레드에 포스트됩니다. `NTK_CLIPBOARD_ERROR_NONE`은 요청이 수락되었다는 뜻이며, 감시가 시작되었다는 뜻이 아닙니다.
- 변경 이벤트와, 수락된 리스너의 `release`는 **Android 메인 스레드**에서 호출됩니다. 메인 스레드를 블록하지 마세요. 또한 콜백 밖으로 예외가 나가지 않게 하세요. 라이브러리까지 도달한 예외는 프로세스를 종료시킵니다.
- 읽기는 호출자가 소유하는 핸들로 반환됩니다. `ntk_clipboard_content`와 `ntk_clipboard_description`이 있으며 각각 대응하는 `_free`로 해제합니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다. 리스너의 `user_data`는 호출자의 것이며, `release`가 호출된 뒤에 해제해도 됩니다.
- 복사 옵션은 `ntk_clipboard_copy_options` 구조체입니다. `NULL`은 레이블 없음, 민감 정보 아님을 뜻합니다.
- C ABI는 64비트 ABI(`arm64-v8a`, `x86_64`)에만 있습니다. 앱에는 Kotlin 또는 Java 코드도 있어야 합니다(C ABI는 JNI를 통해 Kotlin 라이브러리를 호출합니다). 또한 C ABI를 직접 초기화하지 않는 한 앱의 기본 프로세스에서 호출합니다.

#### 빌드

두 AAR을 모두 추가하고 Prefab을 활성화한 뒤, APK와 CMake 빌드를 모두 64비트 ABI로 제한합니다. AGP는 CMake 빌드가 대상으로 하는 모든 ABI에 대해 Prefab 패키지를 확인하므로, 32비트 ABI도 대상으로 하는 CMake 빌드는 CXX1210으로 실패합니다(매뉴얼 홈의 [C ABI](index.ko.md#c-abi) 참고). 32비트 코드도 함께 배포하는 앱은 32비트 기기에 `libntk.so` 없이 설치됩니다. 크래시는 나지 않지만 라이브러리 로드가 실패하며(C#에서는 `DllNotFoundException`, Dart에서는 `DynamicLibrary.open`의 예외), 앱에서 이를 처리해야 합니다.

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

헤더는 `NativeToolkitC/Common.h`, `NativeToolkitC/Android.h`, `NativeToolkitC/Clipboard.h`입니다. AAR에는 자체 R8 keep 규칙이 포함되어 있습니다. 바인딩 생성 도구(ClangSharp, bindgen, ffigen)를 위해 같은 헤더가 `dist/1.15.0/android/include/NativeToolkitC/`에도 있습니다.

#### 초기화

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

#### 복사와 지우기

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

#### 읽기와 조회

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

#### 변경 이벤트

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

#### 에러 값

`ntk_clipboard_error`는 위 함수 중 읽기용 함수, `_free` 함수, `ntk_clipboard_listener_remove`를 제외한 모든 함수의 반환 값입니다. Android에서 `ntk_last_system_code()`는 항상 0입니다. 인수는 초기화보다 먼저 확인되므로, C ABI가 초기화되기 전에도 잘못된 인수에는 해당 에러가 반환됩니다.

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

---

## iOS

iOS 18.0 이상의 시스템 페이스트보드(`UIPasteboard`)입니다. iOS 라이브러리는 하나의 구현을 두 가지 공개 API로 제공합니다. 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | 산출물 |
|---|---|---|---|
| Swift API | `IosClipboardManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_clipboard_*` | `<IosLibraryCApi/NativeToolkitC/Clipboard.h>` | `ios-native-toolkit-capi-2.0.0.xcframework`(`ios-native-toolkit-2.0.0.xcframework`와 함께 사용) |

- 최소 배포 타깃: iOS 18.0
- Xcode: Swift API로 빌드하려면 26.3 이상
- 지원 범위: 복사와 추가, 동기 읽기, 메타데이터 스냅샷, 이름 있는 페이스트보드와 고유 페이스트보드, 요청 단위로 취소할 수 있는 `NSItemProvider` 기반 비동기 로드, 패턴 감지, 변경 감시, 배치만 하면 바로 동작하는 `UIPasteControl` 붙여넣기 버튼(Swift API 전용)입니다.

iOS 라이브러리 2.0.0에서도 모듈 이름은 `IosLibrary` 그대로이며, 1.x의 클립보드 선언도 바뀌지 않았습니다. `RequestBox`로 어느 스레드에서든 취소할 수 있는 로드가 추가되었습니다([로드 하나 취소(RequestBox)](#로드-하나-취소requestbox) 참고). 다른 기능과 앱 전체에서 달라지는 점은 [iOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#ios-라이브러리를-200으로-마이그레이션)에 정리되어 있습니다.

### IosClipboardManager

`IosClipboardManager`는 클립보드의 진입점이며, 일반적인 용도에는 `IosClipboardManager.shared` 인스턴스를 사용합니다.

```swift
import IosLibrary

let manager = IosClipboardManager.shared
```

#### 스레드

| 멤버 | 스레드 |
|---|---|
| `shared`와 모든 작업 | 메인 액터입니다. SwiftUI와 UIKit 코드는 이미 메인 액터에서 실행됩니다. 다른 컨텍스트에서는 `await MainActor.run { ... }`을 사용합니다. 페이스트보드 자체는 메인 스레드에서 사용됩니다 |
| `cancelLoad(_:)` | 모든 스레드에서 호출할 수 있으며, 메인 스레드를 기다리지 않습니다. `shared`를 읽을 수 없는 곳(메인 액터 밖)에서는 정적 형식인 `IosClipboardManager.cancelLoad(box)`를 호출합니다 |
| 콜백 형식의 완료 핸들러 | 메인 액터에서 한 번 호출됩니다 |
| `startObserving`의 `onEvent` | 메인 스레드에서 호출됩니다 |
| `init(timeouts:limits:)`로 만든 매니저의 해제 | 모든 스레드에서 할 수 있습니다. 정리 작업(옵저버 제거, 해당 로드 취소)은 메인 액터에서 한 번 실행됩니다 |

`read`와 `readData`는 iOS가 사용자에게 붙여넣기 허용을 묻는 동안 메인 스레드를 멈출 수 있습니다. [읽기](#읽기)를 참고하세요.

#### 두 가지 호출 방식

값을 다루는 모든 작업은 다음 두 가지 형식을 제공합니다.

- `async throws`(Swift 호출자에게 권장): 타입이 지정된 값을 반환하며, 실패 시 `ClipboardError`를 throw 합니다.
- 콜백: `(isSuccess, value?, errorCode?, errorMessage?)`. 반환값이 없는 작업은 `(isSuccess, errorCode?, errorMessage?)`입니다.

```swift
// async throws(Swift 호출자에게 권장)
Task {
    do {
        try await IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample"))
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}

// 콜백(동일한 동작)
IosClipboardManager.shared.copy(.plainText("Hello from IosLibraryExample")) { isSuccess, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil", errorMessage ?? "nil")
}
```

`cancelAllLoads`, `cancelLoad(_:)`, `startObserving`, `stopObserving`, `checkForegroundChange`, `makePasteControl`은 동기적으로 완료되므로 동기 형식만 제공합니다.

아래 예제는 샘플 앱과 마찬가지로 `async throws` 형식을 사용합니다. SwiftUI의 `Button` 액션은 동기이므로 각 호출을 `Task { ... }`로 감쌉니다.

#### 기본값

| 설정 | 기본값 |
|---|---|
| 복사 최대 크기 | 64 MiB |
| 로드 최대 크기 | 64 MiB |
| 이미지 최대 픽셀 수 | 100,000,000 |
| 감지 타임아웃 | 5초 |
| 프로바이더 로드 타임아웃 | 15초 |
| 이미지 인코딩 타임아웃 | 10초 |

`IosClipboardManager(timeouts:limits:)`는 `ClipboardTimeouts`와 `ClipboardLimits`로 다른 값을 가진 인스턴스를 생성합니다. 두 이니셜라이저 모두 모든 값이 0보다 크지 않으면(타임아웃은 유한하지 않은 경우도 포함) `nil`을 반환합니다. 이렇게 만든 인스턴스는 로드, 감시, 변경 횟수 기준값을 각각 따로 가집니다. 일반적인 용도에는 `shared`를 사용하세요. C ABI는 항상 `shared`를 사용합니다.

---

### 설정

1. `ios-native-toolkit-2.0.0.xcframework`를 Xcode 프로젝트에 추가합니다. 프로젝트로 드래그한 뒤 타깃의 Frameworks, Libraries, and Embedded Content에서 "Embed & Sign"으로 설정합니다.
2. 클립보드를 사용하는 파일에서 라이브러리를 임포트합니다.

```swift
import IosLibrary
```

클립보드에는 초기화도 `Info.plist` 설정도 필요하지 않습니다. 프레임워크에는 자체 개인정보 보호 매니페스트(`PrivacyInfo.xcprivacy`)가 포함되어 있습니다.

---

### 스코프

모든 작업은 `scope: PasteboardScope` 매개변수를 받으며 기본값은 `.general`입니다. 일반 페이스트보드는 모든 앱과 공유되고 실행을 넘어 유지됩니다. 이름 있는 페이스트보드와 고유 페이스트보드는 실행 중인 앱 사이에서 데이터를 주고받기 위한 것입니다.

```swift
public enum PasteboardScope {
    case general
    case named(String)   // 동일한 Team ID 앱과 공유
    case unique(String)  // withUniqueName() 으로 생성. 이름은 출력값
}
```

#### 일반 페이스트보드 사용

`.general`은 기본값이므로 생략할 수도 있습니다.

```swift
let scope: PasteboardScope = .general
```

#### 이름 있는 페이스트보드 생성

`createPasteboard(.named(_:))`는 해당 이름의 페이스트보드가 있으면 해석하고, 없으면 생성합니다. 반환된 `PasteboardScope`를 이후 호출에 전달하세요. 빈 이름은 `CLIPBOARD_INVALID_NAME`으로 실패합니다.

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

#### 이름만 참조(생성하지 않음)

생성하지 않고 이름만 참조할 수도 있지만, 무언가가 생성하기 전까지는 해당 이름에 대한 모든 작업이 `CLIPBOARD_UNAVAILABLE`로 실패합니다.

```swift
let scope = PasteboardScope.named("com.jonghyunkim.nativetoolkit.example.sample")
```

#### 고유 페이스트보드 생성

`.unique`는 이름 생성을 시스템에 맡깁니다. 생성된 이름은 반환된 스코프에 담겨 오므로, 그 페이스트보드를 다시 사용하려면 보관해 두세요.

```swift
Task {
    let scope = try await IosClipboardManager.shared.createPasteboard(.unique)
    // scope == .unique("<시스템이 생성한 이름>")
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CreateUniquePasteboard.png" alt="Example_IosClipboardManager_CreateUniquePasteboard" width="400" />
</p>

#### 활성 페이스트보드 삭제

```swift
Task {
    try await IosClipboardManager.shared.removePasteboard(scope)
}
```

`.general`을 삭제하려고 하면 `ClipboardError.cannotRemoveGeneralPasteboard`를 throw 합니다. 존재하지 않는 이름을 삭제하면 성공합니다. 삭제한 뒤에는 그 스코프에 대한 모든 작업이 `CLIPBOARD_UNAVAILABLE`로 실패합니다(샘플 앱의 "Probe Last Removed Scope" 버튼은 삭제한 스코프를 읽어 이를 보여 줍니다).

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_RemovePasteboard.png" alt="Example_IosClipboardManager_RemovePasteboard" width="400" />
</p>

#### 이름 있는 / 고유 페이스트보드는 영속 저장소가 아닙니다

`createPasteboard(.named(_:))`나 `.unique`로 만든 페이스트보드는 영속을 의도한 것이 아니지만, **생성한 앱이 종료될 때 내용이 폐기된다는 보장도 없습니다**. iOS 18.7.2에서 측정한 결과, 앱을 강제 종료한 뒤 다시 실행해도 종료 전에 기록한 이름 있는 페이스트보드를 읽을 수 있었습니다. 시스템은 그러한 페이스트보드가 언제 회수되는지 규정하지 않습니다.

이 스코프들은 실행 중인 앱 사이에서 데이터를 주고받는 용도로만 사용하고, **민감한 데이터는 `removePasteboard(_:)`로 명시적으로 삭제하세요**. 앱 종료에 폐기를 의존하지 마세요. 강제 종료에서는 `deinit`이 실행되지 않으므로, 라이브러리가 종료 시점에 정리를 수행하더라도 이 상황에는 도움이 되지 않습니다.

설계상 생성한 앱보다 오래 유지되어야 하는 공유에는 App Group 공유 컨테이너를 사용하세요. 이는 본 라이브러리의 범위를 벗어납니다.

---

### 복사

`copy`는 페이스트보드의 내용을 교체합니다. `ClipboardContent`가 지원하는 모든 형식을 표현합니다.

#### 일반 텍스트 복사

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

#### 일반 텍스트 복사(빈 문자열)

빈 문자열도 허용되며 throw 하지 않습니다.

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText(""), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyPlainTextEmpty.png" alt="Example_IosClipboardManager_CopyPlainTextEmpty" width="400" />
</p>

#### HTML 텍스트 복사

두 가지 표현을 가진 하나의 항목으로 기록되므로, HTML을 처리하지 못하는 앱도 일반 텍스트 대체값을 얻을 수 있습니다.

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

#### URL 복사

URL은 문자열로 전달하며 라이브러리 내부에서 검증합니다. `http` / `https` / `file` 스킴만 허용하고, 그 외에는 `ClipboardError.invalidURL`을 throw 합니다.

```swift
Task {
    try await IosClipboardManager.shared.copy(.url("https://www.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyURL.png" alt="Example_IosClipboardManager_CopyURL" width="400" />
</p>

#### 이미지 파일 복사

파일 경로에서 이미지를 읽어들입니다. 경로가 없으면 `ClipboardError.fileNotFound`, 이미지로 디코딩할 수 없으면 `ClipboardError.imageLoadFailed`를 throw 합니다. 이미지는 페이스트보드에 기록하기 전에 메인 액터 밖에서 디코딩하고 인코딩합니다.

```swift
Task {
    guard let path = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png")?.path else { return }
    try await IosClipboardManager.shared.copy(.imageFile(path: path), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_CopyImageFile.png" alt="Example_IosClipboardManager_CopyImageFile" width="400" />
</p>

#### 이미지 데이터 복사

이미지 바이트를 알려진 이미지 UTI와 함께 명시적으로 기록합니다. 이미지로 디코딩할 수 없는 데이터는 `ClipboardError.invalidImageData`를 throw 합니다.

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

#### 색상 복사

RGBA 각 성분은 유한한 값이면서 `0.0...1.0` 범위여야 합니다. 범위를 벗어나면 `ClipboardError.invalidColor`를 throw 합니다.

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

#### 커스텀 데이터 복사

앱이 정의한 UTI로 임의의 바이트를 기록합니다. UTI는 구문이 검증되며, 잘못된 경우 `ClipboardError.invalidTypeIdentifier`를 throw 합니다.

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

앱의 `Info.plist`에 선언하지 않은 커스텀 UTI는 `public.data`에 적합하지 않으므로, `public.data`로 파일을 로드할 때 찾을 수 없습니다. 범용 파일로 로드하려면 `public.data` 자체를 지정하세요.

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

#### 여러 텍스트 복사

같은 형식의 일반 텍스트를 여러 개 기록합니다. 빈 배열은 `ClipboardError.emptyItemList`를 throw 합니다.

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

#### 다중 표현 복사

하나의 항목에 여러 표현을 UTI를 키로 담습니다. 받는 앱이 해석할 수 있는 표현을 선택합니다. 빈 딕셔너리는 `ClipboardError.emptyItemList`를 throw 합니다.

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

### 복사 옵션

`ClipboardCopyOptions`는 `copy`의 개인정보 설정을 담습니다. 기본값은 `localOnly: true`이고 만료 시각은 없습니다.

```swift
public struct ClipboardCopyOptions {
    public let localOnly: Bool       // 근처 기기로 전송하지 않음(유니버설 클립보드)
    public let expirationDate: Date? // 이 시각이 지나면 시스템이 항목을 폐기함
    public static let `default` = ClipboardCopyOptions(localOnly: true, expirationDate: nil)
}
```

#### localOnly를 지정해 복사

`localOnly: true`는 유니버설 클립보드를 통해 근처 기기로 항목을 전달하지 말 것을 시스템에 요청합니다. 기기 간 전송을 의도할 때만 `false`로 설정하세요.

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

#### expirationDate를 지정해 복사

지정하는 시각은 미래여야 하며, 그렇지 않으면 `ClipboardError.invalidExpirationDate`를 throw 합니다.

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

### 추가

`append`는 이미 페이스트보드에 있는 항목을 교체하지 않고 그 뒤에 항목을 추가합니다.

#### 일반 텍스트 추가

```swift
Task {
    try await IosClipboardManager.shared.append(.plainText("appended item"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_AppendPlainText.png" alt="Example_IosClipboardManager_AppendPlainText" width="400" />
</p>

#### URL 추가

```swift
Task {
    try await IosClipboardManager.shared.append(.url("https://developer.apple.com"), scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_AppendURL.png" alt="Example_IosClipboardManager_AppendURL" width="400" />
</p>

#### 추가는 개인정보 옵션을 이어받지 않습니다

`append`는 `ClipboardCopyOptions`를 받을 수 없으며, 직전 `copy`에서 지정한 `localOnly` / `expirationDate`가 추가된 항목에 적용된다는 보장도 없습니다. **민감한 데이터에는 반드시 `copy(_:options:)`를 사용하세요.**

---

### 읽기 / 확인

#### 읽기

페이스트보드를 동기적으로 읽습니다. 각 항목의 타입 식별자, 텍스트, URL을 읽습니다. 큰 페이로드(이미지 바이트)는 결과에 포함되지 않고 UTI만 보고됩니다. 빈 페이스트보드는 에러가 아니라 **정상 상태**이며 `numberOfItems`가 `0`이 됩니다.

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

**`read`는 메인 스레드를 멈출 수 있습니다.** 다른 앱이 기록한 내용이면 iOS가 사용자에게 붙여넣기 허용을 묻고, `read`는 메인 스레드에서 그 응답을 기다립니다. 사용자가 응답할 때까지 앱은 반응하지 않습니다. 실기기(iOS 18.7.2)에서 측정한 결과, 사용자가 응답할 때까지 44초 동안 메인 스레드가 멈췄고 시스템은 앱을 종료하지 않았습니다. iOS 26.2 시뮬레이터에서는 앱이 백그라운드에 있는 동안에도 권한 요청이 표시되었습니다. 자신의 앱이 기록한 내용은 권한 요청 없이 읽습니다.

- `read`와 `readData`는 메인 스레드가 기다려도 되는 곳에서만 호출하세요. 예를 들어 붙여넣기를 요청하는 탭에 대한 응답입니다.
- 메인 스레드를 멈추지 않고 읽으려면 [`loadItem`](#비동기-로드)을 사용하세요. 응답을 기다리는 동안 요청 박스로 어느 스레드에서든 취소할 수 있습니다([로드 하나 취소(RequestBox)](#로드-하나-취소requestbox) 참고).
- 거부된 붙여넣기는 에러가 아닙니다. `read`는 타입 식별자도 텍스트도 없는 항목 하나를 반환하고, `readData`는 `nil`을 반환합니다.

#### 데이터 읽기

지정한 UTI로 등록된 바이트를 반환합니다. 일치하는 항목이 없으면 `nil`을 반환합니다. `read`와 마찬가지로, 사용자가 붙여넣기를 허용할 때까지 메인 스레드에서 기다릴 수 있습니다.

```swift
Task {
    let data = try await IosClipboardManager.shared.readData(utType: "public.png", scope: scope)
    print(data?.count ?? 0)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_ReadData.png" alt="Example_IosClipboardManager_ReadData" width="400" />
</p>

#### 스냅샷

본문을 건드리지 않고 메타데이터만 읽습니다. 사전 확인에는 이 API를 사용하세요. iOS 16 이상의 권한 요청과 iOS 14 이상의 접근 알림 중 어느 것도 발생시키지 않는다고 Apple이 명시한 API만으로 구성되어 있습니다. `typeIdentifiers`는 첫 번째 항목의 타입을, `allTypeIdentifiers`는 모든 항목의 타입을 페이스트보드 순서대로 담습니다.

```swift
Task {
    let snapshot = try await IosClipboardManager.shared.snapshot(scope: scope)
    // snapshot.hasStrings, snapshot.hasURLs, snapshot.hasImages, snapshot.hasColors
    // snapshot.numberOfItems, snapshot.typeIdentifiers, snapshot.allTypeIdentifiers
    if snapshot.hasStrings {
        // 붙여넣기 UI를 표시합니다
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Snapshot.png" alt="Example_IosClipboardManager_Snapshot" width="400" />
</p>

`hasStrings`로는 특정 타입에 대한 붙여넣기가 성공할지 판단할 수 없습니다. 예를 들어 `public.vcard`는 `public.plain-text`의 하위 타입이 아니라 형제 타입이므로, `hasStrings`를 만족해도 일반 텍스트로는 로드할 수 없습니다. 허용할 타입을 명시적으로 선언하세요([붙여넣기 컨트롤](#붙여넣기-컨트롤) 참고).

#### 스냅샷(타입 지정)

`matchingTypes`를 전달하면 해당 타입을 가진 항목의 인덱스도 알 수 있습니다. `matchingTypes`를 지정하지 않으면 `matchingItemIndexes`는 `nil`입니다.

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

#### 개인정보: 권한 요청과 접근 알림

`read` / `readData` / `loadItem` / `detectValues`는 페이스트보드에서 데이터를 가져오므로, 시스템의 판단에 따라 iOS 16 이상의 권한 요청이나 iOS 14 이상의 접근 알림이 표시될 수 있습니다. 사전 확인에는 `snapshot`과 `detectPatterns`를 사용하세요.

| 작업 | 사용자에게 붙여넣기 허용을 물을 때 |
|---|---|
| `read`, `readData` | 메인 스레드에서 응답을 기다립니다. 거부된 붙여넣기는 빈 항목 / `nil`을 반환합니다 |
| `loadItem` | 메인 스레드를 멈추지 않습니다. 15초 타임아웃에는 응답하는 시간도 포함됩니다(`CLIPBOARD_TIMED_OUT`. 그 뒤의 응답으로는 아무것도 전달되지 않습니다). 거부된 붙여넣기는 `CLIPBOARD_LOAD_FAILED`입니다 |
| `detectValues` | 메인 스레드를 멈추지 않습니다. 5초 타임아웃에는 응답하는 시간도 포함됩니다(`CLIPBOARD_TIMED_OUT`). 거부된 붙여넣기는 `CLIPBOARD_DETECTION_FAILED`입니다 |

`UIPasteControl`(`makePasteControl` 경유)은 iOS 16 이상의 권한 요청을 피하지만, iOS 14 이상의 접근 알림까지 피한다고 Apple이 명시하지는 않았습니다. 어느 쪽이든 표시되지 않는다고 전제하기 전에 대상 OS 버전의 실기기에서 확인하세요.

---

### 비동기 로드

`loadItem`은 처음으로 일치하는 항목을 `NSItemProvider`를 통해 해석합니다. 표현 간 변환이나 메인 스레드 밖에서의 이미지 디코딩이 가능합니다. `read`만으로 부족하거나, 메인 스레드가 붙여넣기 권한 요청을 기다리면 안 될 때 사용하세요([개인정보: 권한 요청과 접근 알림](#개인정보-권한-요청과-접근-알림) 참고).

#### 텍스트 로드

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

#### URL 로드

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

#### 이미지 로드

이미지는 백그라운드 executor에서 PNG로 다시 인코딩되므로, 반환되는 UTI는 항상 `public.png`입니다.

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

#### 파일 로드

항목을 임시 파일로 복사하고 그 URL을 넘겨줍니다. **반환된 URL과 그 상위 디렉터리의 소유권은 호출자에게 넘어가므로**, 사용이 끝나면 둘 다 삭제해야 합니다. 전달되지 못한 파일(실패, 취소, 타임아웃)은 라이브러리 내부에서 정리합니다.

```swift
Task {
    let item = try await IosClipboardManager.shared.loadItem(
        .file(utType: "public.data"),
        scope: scope
    )
    if case .file(let url) = item {
        let size = (try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? -1
        print(size)
        // 파일 하나가 아니라, 라이브러리가 넘겨준 디렉터리를 삭제합니다.
        try? FileManager.default.removeItem(at: url.deletingLastPathComponent())
    }
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadFile.png" alt="Example_IosClipboardManager_LoadFile" width="400" />
</p>

`ClipboardLoadedItem`을 비롯한 라이브러리의 열거형은 frozen이 아닙니다. 샘플 앱처럼 열거형에 대한 `switch`에는 `@unknown default` 분기가 필요합니다.

#### 모든 로드 취소

취소된 로드는 `async throws` 형식에서 `ClipboardError.cancelled`(`CLIPBOARD_CANCELLED`)를 throw 하고, 콜백 형식에서는 같은 코드와 함께 `isSuccess == false`를 보고합니다. 호출자는 이를 무시해도 되는 정상적인 결과로 다룰 수 있습니다. 취소하는 방법은 네 가지입니다.

| 방법 | 취소 대상 | 스레드 |
|---|---|---|
| `cancelAllLoads()` | 이 매니저의 대기 중인 모든 로드(`loadItem`의 세 가지 형식 모두). 나중에 시작한 로드는 취소되지 않습니다 | 메인 액터 |
| 콜백 형식이 반환하는 `ClipboardLoadToken`의 `cancel()` | 해당 로드 | 메인 액터 |
| `async` 형식을 기다리는 태스크의 취소 | 해당 로드 | 모든 스레드 |
| `loadItem(_:scope:requestBox:completion:)`의 `RequestBox`를 전달한 `cancelLoad(_:)` | 해당 로드. 시작하기 전에도 취소할 수 있습니다 | 모든 스레드 |

```swift
IosClipboardManager.shared.cancelAllLoads()
```

콜백 형식은 `ClipboardLoadToken`을 반환하므로 개별 로드만 취소할 수도 있습니다.

```swift
let token = IosClipboardManager.shared.loadItem(.image, scope: scope) { isSuccess, item, errorCode, errorMessage in
    print(isSuccess, errorCode ?? "nil")
}
token.cancel()
```

다른 스레드에서, 또는 로드가 시작되기 전에 취소하려면 요청 박스를 사용하세요. [로드 하나 취소(RequestBox)](#로드-하나-취소requestbox)를 참고하세요.

---

### 감지

데이터 감지는 페이스트보드가 무엇을 *담고 있는지* 보고합니다. `detectPatterns`는 본문을 읽지 않고(따라서 권한 요청 없이) 이를 수행합니다.

```swift
public enum ClipboardDetectionPattern: String, CaseIterable {
    case probableWebURL, probableWebSearch, number, link, emailAddress, phoneNumber
    case postalAddress, calendarEvent, flightNumber, moneyAmount, shipmentTrackingNumber
}
```

샘플 앱의 Detect 섹션 맨 앞에는 값만 단독으로 복사하는 버튼 두 개("Copy Number Fixture (42 only)", "Copy Search Fixture (phrase only)")가 있습니다. [number와 probableWebSearch는 클립보드 전체를 분류합니다](#number와-probablewebsearch는-클립보드-전체를-분류합니다)를 참고하세요.

#### 패턴 감지

요청한 패턴 중 발견된 것을 반환합니다. 빈 패턴 집합을 전달하면 `ClipboardError.emptyDetectionPatterns`를 throw 합니다.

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

#### 값 감지

감지된 값 자체를 반환합니다. 이 작업은 내용을 읽으므로 iOS가 사용자에게 붙여넣기 허용을 물을 수 있습니다([개인정보: 권한 요청과 접근 알림](#개인정보-권한-요청과-접근-알림) 참고). 메인 스레드는 멈추지 않습니다.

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

#### number와 probableWebSearch는 클립보드 전체를 분류합니다

`number`와 `probableWebSearch`는 내용에서 등장 위치를 추출하는 것이 아니라 클립보드 **전체**를 분류합니다. 숫자를 언급하기만 한 문단은 숫자도 검색어도 아니므로, 혼합된 내용에서는 이 두 패턴이 감지되지 않습니다. 확인하려면 값만 단독으로 복사하세요.

```swift
Task {
    try await IosClipboardManager.shared.copy(.plainText("42"), scope: scope)                 // number
}
// 또는
Task {
    try await IosClipboardManager.shared.copy(.plainText("swift concurrency"), scope: scope)  // probableWebSearch
}
```

#### 감지에는 취소 토큰이 없습니다

`detectPatterns` / `detectValues`는 `UIPasteboard`의 `async` 감지 API를 감싸고 있으며, 이 API는 취소를 지원하지 않습니다. Task 취소나 내부의 5초 타임아웃은 즉시 호출자에게 제어를 돌려주지만, 그 뒤에서 시스템 호출이 계속 실행될 수 있습니다. 그 결과는 폐기됩니다.

---

### 변경 감시

#### 감시 시작

하나의 스코프에 대해 변경 감시를 시작합니다. 두 번째 호출은(같은 스코프든 다른 스코프든) 먼저 이전 감시를 중지하므로, 매니저 하나에서 동시에 유효한 구독은 항상 하나뿐입니다. 새 스코프를 해석할 수 없으면 `startObserving`은 `pasteboardUnavailable`을 throw 하며, 이때 이전 감시는 이미 중지된 상태입니다.

이벤트는 메인 스레드에서 전달됩니다.

```swift
do {
    try IosClipboardManager.shared.startObserving(scope: scope) { event in
        switch event.kind {
        case .changed(let typesAdded, let typesRemoved):
            print(typesAdded, typesRemoved)
        case .removed:
            // 이름 있는 페이스트보드 자체가 삭제됨
            break
        case .changedDetectedOnForeground:
            // 2.0.0에서는 전달되지 않습니다. checkForegroundChange를 사용합니다
            break
        @unknown default:
            break
        }
    }
} catch let error as ClipboardError {
    // pasteboardUnavailable: 스코프를 해석할 수 없어 감시가 시작되지 않았습니다
    print(error.errorCode)
} catch {
    // startObserving은 `throws`로 선언되어 있으므로 catch가 모든 경우를 다뤄야 합니다. 라이브러리는 ClipboardError만 throw 합니다
    print(error.localizedDescription)
}
```

`UIPasteboard.changedNotification`은 **이 앱이 포그라운드에 있는 동안 이 앱이 수행한 변경**에 대해서만 전달됩니다. 다른 앱의 변경이나 백그라운드 중의 변경에는 알림이 발생하지 않으므로, 그 경우에는 `checkForegroundChange`를 사용하세요.

`IosClipboardManager.shared`의 감시는 C ABI가 시작하고 중지하는 감시와 같은 것입니다. 둘 다 사용하는 앱에서는 어느 쪽에서 시작하든 다른 쪽의 감시를 대체합니다.

#### 감시 중지

감시를 중지합니다. 이 호출 뒤에는 이미 대기열에 있는 이벤트를 포함해 어떤 이벤트도 전달되지 않습니다. 감시 중이 아니면 아무것도 하지 않습니다.

```swift
IosClipboardManager.shared.stopObserving()
```

샘플 앱처럼 감시하는 화면을 해제할 때 호출하세요.

```swift
.onDisappear {
    IosClipboardManager.shared.stopObserving()
}
```

#### 포그라운드 복귀 시 변경 확인

페이스트보드의 `changeCount`를 이 매니저가 마지막으로 기록한 값과 비교해 변했는지 반환합니다. 내용은 읽지 않습니다. 알림이 발생하지 않는 변경을 잡기 위해, 앱이 포그라운드로 복귀했을 때 호출하세요.

```swift
let changed = IosClipboardManager.shared.checkForegroundChange(scope: scope)
```

특정 스코프에 대한 첫 호출은 기준값을 확립하므로 항상 `false`를 반환합니다. 기준값은 `startObserving`이나 변경 알림 수신으로도 갱신됩니다. 반환되는 `Bool`로는 "해석되었고 변경이 없음"과 "해석할 수 없음"을 구분할 수 없습니다. 그 차이가 필요하면 `snapshot`을 사용하세요.

---

### 붙여넣기 컨트롤

`UIPasteControl`은 시스템 붙여넣기 버튼입니다. 사용자의 탭 자체가 동의에 해당하므로 iOS 16 이상의 권한 요청을 피할 수 있습니다. 붙여넣기 컨트롤에는 C ABI가 없습니다.

#### 붙여넣기 컨트롤 생성

`makePasteControl`은 배치만 하면 바로 동작하는 하나의 뷰(`ClipboardPasteControlContainerView`)를 반환합니다. 내부 리시버가 자동으로 리스폰더 체인에 참여하므로, 반환된 뷰를 그대로 뷰 계층에 추가하세요. 그 `control` 속성이 `UIPasteControl` 자체입니다.

`acceptedTypes`는 비어 있을 수 없으며(`ClipboardError.invalidRequest`), 각 요소는 유효한 UTI여야 합니다(`ClipboardError.invalidTypeIdentifier`).

```swift
let pasteView = try IosClipboardManager.shared.makePasteControl(
    acceptedTypes: ["public.plain-text", "public.url", "public.image"],
    onPaste: { items in
        print(items.count)
    },
    onPartialFailure: { errors in
        // 붙여넣은 항목 중 일부를 로드하지 못한 경우
        print(errors.map(\.errorCode))
    },
    onPasteFailure: { error in
        // 붙여넣기 자체가 실패한 경우
        print(error.errorCode)
    }
)
```

`displayMode`의 기본값은 `.iconAndLabel`입니다. 버튼의 모양을 바꾸려면 `.iconOnly` / `.labelOnly` / `.arrowAndLabel`을 지정합니다. 붙여넣기 동작은 어느 모드에서나 동일합니다.

SwiftUI에서는 샘플 앱처럼 직접 만든 `UIViewRepresentable`로 감쌉니다.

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
            // makeUIView 안에서 동기적으로 보고하면 "Modifying state during view update"가
            // 발생하므로, 다음 메인 액터 턴으로 미룹니다.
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

붙여넣기 버튼은 다른 곳에서 사용하는 `scope`와 무관하게 항상 시스템 일반 페이스트보드를 대상으로 합니다.

대기 중인 붙여넣기가 취소된 경우(새 붙여넣기가 발생하거나 뷰가 해제된 경우) `onPaste` / `onPartialFailure` / `onPasteFailure`는 **호출되지 않습니다**. 취소는 호출자가 시작한 것이며 붙여넣기 결과로 전달하지 않습니다.

버튼과 리시버를 각각 따로 배치해야 하는 고급 사례에는 `PasteControlFactory.makeComponents`를 사용할 수 있습니다. 그 경우 리시버의 보유와 배치는 **호출자의 책임**입니다.

---

### 지우기

스코프에서 모든 항목을 삭제합니다. 페이스트보드 자체는 남습니다.

```swift
Task {
    try await IosClipboardManager.shared.clear(scope: scope)
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_Clear.png" alt="Example_IosClipboardManager_Clear" width="400" />
</p>

---

### 에러 처리

`async throws` 형식은 `ClipboardError`를 throw 합니다. 콜백 형식은 같은 실패를 `errorCode` / `errorMessage`로 보고하며, 성공 시에는 둘 다 `nil`입니다.

`errorMessage`는 케이스별로 고정된 영어 문자열이며 **입력값을 포함하지 않습니다**. 그대로 로그에 남겨도 안전합니다. `diagnosticDetail`은 도메인과 숫자 코드를 담으며, `ClipboardFailureDetail`을 가진 케이스에서만 설정됩니다.

| `errorCode` | 케이스 | 원인 | 에러 메시지 |
|---|---|---|---|
| `CLIPBOARD_EMPTY_CONTENT` | `emptyContent` | 텍스트도 HTML도 없는 콘텐츠 | `"Clipboard content is empty. Please provide text or HTML."` |
| `CLIPBOARD_EMPTY_ITEMS` | `emptyItemList` | `.multipleText([])` 또는 `.multiRepresentation([:])` | `"No items provided for clipboard copy."` |
| `CLIPBOARD_EMPTY_PATTERNS` | `emptyDetectionPatterns` | 빈 패턴 집합으로 감지를 호출 | `"No detection patterns were specified."` |
| `CLIPBOARD_INVALID_URL` | `invalidURL` | URL이 비었거나 스킴이 `http` / `https` / `file`이 아님 | `"The URL is invalid."` |
| `CLIPBOARD_INVALID_TYPE` | `invalidTypeIdentifier` | UTI 구문이 올바르지 않음 | `"The uniform type identifier is invalid."` |
| `CLIPBOARD_INVALID_NAME` | `invalidPasteboardName` | 페이스트보드 이름이 비었거나 사용할 수 없음 | `"The pasteboard name is invalid."` |
| `CLIPBOARD_INVALID_COLOR` | `invalidColor` | RGBA 성분이 유한하지 않거나 `0.0...1.0` 범위를 벗어남 | `"Color components must be finite and within 0.0...1.0."` |
| `CLIPBOARD_INVALID_IMAGE_DATA` | `invalidImageData` | 전달된 바이트를 이미지로 디코딩할 수 없음 | `"The provided image data could not be decoded."` |
| `CLIPBOARD_INVALID_EXPIRATION` | `invalidExpirationDate` | `expirationDate`가 미래가 아님 | `"expirationDate must be in the future."` |
| `CLIPBOARD_INVALID_REQUEST` | `invalidRequest` | 요청이 올바르지 않음(`acceptedTypes`가 비어 있거나, 다른 요청이 이미 사용 중인 `RequestBox`) | `"The request is invalid."` |
| `CLIPBOARD_CONTENT_TOO_LARGE` | `contentTooLarge` | 페이로드가 설정된 크기 상한(기본 64 MiB)을 초과 | `"The clipboard content exceeds the configured size limit."` |
| `CLIPBOARD_FILE_NOT_FOUND` | `fileNotFound` | `.imageFile(path:)`의 경로가 존재하지 않음 | `"The requested file was not found."` |
| `CLIPBOARD_IMAGE_LOAD_FAILED` | `imageLoadFailed` | 파일은 있으나 이미지로 디코딩할 수 없음 | `"Failed to load the image."` |
| `CLIPBOARD_IMAGE_ENCODE_FAILED` | `imageEncodingFailed` | 붙여넣은 이미지를 PNG로 다시 인코딩할 수 없음 | `"Failed to encode the pasted image."` |
| `CLIPBOARD_UNAVAILABLE` | `pasteboardUnavailable` | 이름 있는 / 고유 페이스트보드를 해석할 수 없음 | `"The requested pasteboard is unavailable."` |
| `CLIPBOARD_CANNOT_REMOVE_GENERAL` | `cannotRemoveGeneralPasteboard` | `removePasteboard(.general)`을 호출 | `"The general pasteboard cannot be removed."` |
| `CLIPBOARD_NO_MATCHING_ITEM` | `noMatchingItem` | 요청한 타입을 가진 항목이 없음 | `"No clipboard item matches the requested type."` |
| `CLIPBOARD_LOAD_FAILED` | `providerLoadFailed` | `NSItemProvider`가 항목 로드에 실패했거나, 사용자가 붙여넣기를 거부함 | `"Failed to load the clipboard item."` |
| `CLIPBOARD_UNEXPECTED_TYPE` | `unexpectedType` | 항목을 요청한 타입으로 변환할 수 없음 | `"The clipboard item could not be converted to the requested type."` |
| `CLIPBOARD_FILE_COPY_FAILED` | `fileCopyFailed` | 붙여넣은 파일을 임시 위치로 복사하지 못함 | `"Failed to copy the pasted file."` |
| `CLIPBOARD_CANCELLED` | `cancelled` | 호출자가 로드를 취소함 | `"The clipboard load was cancelled."` |
| `CLIPBOARD_TIMED_OUT` | `timedOut` | 작업이 타임아웃됨(사용자가 붙여넣기 권한 요청에 응답하는 시간 포함) | `"The clipboard operation timed out."` |
| `CLIPBOARD_DETECTION_FAILED` | `detectionFailed` | 데이터 감지 시스템이 실패를 보고했거나, `detectValues`에서 사용자가 붙여넣기를 거부함 | `"Pattern detection failed."` |
| `CLIPBOARD_UNKNOWN` | `unknown` | 분류되지 않은 시스템 에러 | `"An unknown error occurred."` |

빈 클립보드는 이 에러들에 **해당하지 않습니다**. `read`는 `numberOfItems == 0`을, `readData`는 `nil`을 반환하며 둘 다 정상 상태입니다.

```swift
Task {
    do {
        try await IosClipboardManager.shared.copy(.url("example.com"), scope: scope)
    } catch ClipboardError.invalidURL {
        // 스킴이 없음
    } catch let error as ClipboardError {
        print(error.errorCode, error.errorDescription ?? "nil")
    }
}
```

샘플 앱의 Error Cases 섹션은 `CLIPBOARD_EMPTY_ITEMS`, `CLIPBOARD_FILE_NOT_FOUND`, `CLIPBOARD_INVALID_TYPE`, `CLIPBOARD_INVALID_URL`, `CLIPBOARD_INVALID_COLOR`, `CLIPBOARD_CANNOT_REMOVE_GENERAL`, `CLIPBOARD_UNAVAILABLE`(존재하지 않는 이름 있는 페이스트보드 감시), `CLIPBOARD_EMPTY_PATTERNS`, `CLIPBOARD_INVALID_REQUEST`(허용 타입이 없는 붙여넣기 컨트롤)를 발생시킵니다.

---

### 로드 하나 취소(RequestBox)

`loadItem(_:scope:requestBox:completion:)`은 콜백 형식과 같은 로드를, 호출 전에 만든 `RequestBox`의 요청으로 수행합니다. `cancelLoad(_:)`는 그 요청을 어느 스레드에서든 취소합니다. 로드가 시작되기 전에도 취소할 수 있으며, 메인 스레드를 기다리지 않습니다. 완료 핸들러는 메인 스레드에서 정확히 한 번 호출되며, 호출 안에서 호출되는 일은 없습니다.

| 완료 핸들러 | 조건 |
|---|---|
| `(true, item, nil, nil)` | 항목을 로드함 |
| `(false, nil, "CLIPBOARD_CANCELLED", <고정 문자열>)` | 결과보다 먼저 `cancelLoad(_:)`가 박스를 닫음. 로드 중인 경우와 호출 전인 경우(이때는 아무것도 읽지 않습니다)가 있습니다. `cancelAllLoads()`도 같습니다 |
| `(false, nil, "CLIPBOARD_INVALID_REQUEST", <고정 문자열>)` | 다른 요청이 이미 그 박스를 사용 중(박스는 한 번만 사용할 수 있습니다). 그 요청에는 영향이 없으며 아무것도 읽지 않습니다 |
| `(false, nil, <errorCode>, <고정 문자열>)` | 다른 형식과 마찬가지로 로드가 실패함 |

결과와 취소 중 먼저 온 쪽이 박스를 닫으며, 그쪽만 보고됩니다. 취소 뒤에 도착한 결과는 폐기되고, 이렇게 폐기된 `.file` 항목은 삭제됩니다. 결과 뒤의 취소는 아무것도 바꾸지 않습니다. `box.isClosed`는 요청이 끝났는지 알려 줍니다. 이 값이 `true`가 된 시점에 완료 핸들러가 아직 메인 스레드로 가는 중일 수 있습니다.

`cancelLoad(_:)`는 전달된 박스를 무엇이든 닫습니다. Clipboard 로드의 박스만 전달하세요(Dialog 요청이 사용하는 박스를 전달하면 그 요청이 끝납니다).

#### 텍스트를 로드한 뒤 바로 취소

```swift
let manager = IosClipboardManager.shared
let box = RequestBox()
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    if isSuccess, case .text(let value)? = item {
        print(value.count)
    } else if errorCode == "CLIPBOARD_CANCELLED" {
        // 취소: 정상적인 결과입니다
    } else {
        print(errorCode ?? "nil", errorMessage ?? "nil")
    }
}
manager.cancelLoad(box)
// 여기서 box.isClosed는 true입니다. 완료 핸들러는 나중에 메인 스레드에서 CLIPBOARD_CANCELLED를 한 번 보고합니다.
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadTextThenCancel.png" alt="Example_IosClipboardManager_LoadTextThenCancel" width="400" />
</p>

`shared`를 읽을 수 없는 스레드에서는 박스를 보관해 두고 정적 형식을 호출합니다.

```swift
IosClipboardManager.cancelLoad(box)
```

#### 미리 취소한 박스로 텍스트 로드

호출 전에 취소한 박스는 닫힌 상태로 남습니다. 로드는 아무것도 읽지 않고 `CLIPBOARD_CANCELLED`를 보고합니다.

```swift
let box = RequestBox()
manager.cancelLoad(box)
manager.loadItem(.text, scope: scope, requestBox: box) { isSuccess, item, errorCode, errorMessage in
    // isSuccess == false, errorCode == "CLIPBOARD_CANCELLED"
}
```

<p align="center">
    <img src="images/ios/clipboard/Example_IosClipboardManager_LoadTextWithCancelledBox.png" alt="Example_IosClipboardManager_LoadTextWithCancelledBox" width="400" />
</p>

---

### C ABI

- C, 그리고 C 함수를 호출할 수 있는 언어(C#, Dart, Rust 등)에서 같은 클립보드를 사용하기 위한 API입니다. Swift 앱은 대신 `IosClipboardManager`를 직접 호출합니다. C ABI는 기본 타임아웃과 상한을 가진 `IosClipboardManager.shared`를 호출합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있으며 메인 스레드를 **기다리지 않습니다**. 페이스트보드는 메인 스레드에서 사용되므로 모든 작업은 비동기(`_async`)입니다. 함수는 인수를 확인하고 요청을 메인 큐에 넣은 뒤 반환합니다. `NTK_CLIPBOARD_ERROR_NONE`은 수락되었다는 뜻이며, 그 뒤 콜백이 **메인 스레드에서 정확히 한 번** 호출됩니다. `ntk_clipboard_cancel_load`, `ntk_clipboard_add_change_listener`, `ntk_clipboard_listener_remove`, 읽기용 함수, `_free` 함수는 호출한 스레드에서 실행됩니다.
- 메인 스레드에서 호출하면 콜백은 함수가 반환된 뒤에 호출됩니다. 다른 스레드에서 호출하면 함수가 반환되기 전, 즉 요청 ID 같은 출력이 보이기 전에 호출될 수 있습니다. 결과를 대응시킬 때는 `user_data`를 사용하세요.
- 그 밖의 반환 값은 거부되었다는 뜻입니다. 콜백은 호출되지 않으며, `release`(`NULL`이 아닌 경우)는 이미 호출한 스레드에서 호출된 상태입니다. `NULL` 콜백은 거부됩니다. 수락된 호출에서는 `release`가 콜백 뒤에 메인 스레드에서 한 번 호출되며, `user_data`는 거기서 해제합니다. 변경 리스너에는 한 번뿐인 콜백이 없습니다. 그 `release`는 `ntk_clipboard_listener_remove` 뒤에 메인 스레드에서 한 번 호출되며, 리스너가 등록되어 있는 동안에는 호출되지 않습니다. 따라서 `user_data`는 remove가 반환될 때가 아니라 거기서 해제합니다.
- 입력(문자열, 배열, 구조체와 그 안의 포인터)은 호출하는 동안에만 유효하면 됩니다. 라이브러리는 필요한 것을 함수가 반환되기 전에 복사합니다.
- 콜백이 받는 핸들(`ntk_clipboard_read_result`, `ntk_clipboard_snapshot`, `ntk_clipboard_loaded_item`, `ntk_clipboard_change`, `ntk_string`, `ntk_bytes`)은 받는 쪽의 것이며, 각각 대응하는 `_free`로 해제합니다. 에러가 `NTK_CLIPBOARD_ERROR_NONE`이 아니면 `NULL`입니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다. `_free(NULL)`은 아무것도 하지 않습니다.
- 문자열은 NUL로 끝나는 UTF-8입니다. 인수의 잘못된 UTF-8은 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다. 반환되는 텍스트에서는 잘못된 서로게이트와 U+0000이 U+FFFD가 됩니다. 불리언은 `int32_t`입니다. 구조체는 0으로 채우고 `struct_size`를 설정한 뒤 필요한 필드를 설정합니다. 모든 필드의 기본값은 0이며, 예약 필드는 0으로 두어야 합니다.
- 모든 콜백의 `system_code`와 `ntk_last_system_code()`는 iOS에서 항상 0입니다.
- 콜백은 메인 스레드에서 실행됩니다. 메인 스레드를 오래 블록하지 말고, 콜백에서 예외(C++, Objective-C, C#)가 밖으로 나가지 않게 하세요.
- 클립보드는 포그라운드 씬을 필요로 하지 않으며, 함수도 이를 확인하지 않습니다. 다른 앱이 기록한 내용을 읽으면 Swift API와 마찬가지로 붙여넣기 권한 요청이 표시될 수 있습니다([개인정보: 권한 요청과 접근 알림](#개인정보-권한-요청과-접근-알림) 참고).
- C ABI에 없는 것: 붙여넣기 컨트롤, `cancelAllLoads`(요청마다 ID로 취소합니다), 사용자 지정 타임아웃과 상한입니다. `.changedDetectedOnForeground` 이벤트에도 대응하는 C 값이 없지만 잃는 것은 없습니다. 2.0.0의 Swift API는 이 이벤트를 전달하지 않기 때문입니다(Swift 코드가 `checkForegroundChange`를 사용하듯이 `ntk_clipboard_check_foreground_change_async`를 사용합니다).

#### 빌드

두 xcframework를 모두 앱 타깃에 추가하고 둘 다 "Embed & Sign"으로 설정합니다. `IosLibraryCApi.framework`는 `IosLibrary.framework`에 의존하며, 둘은 같은 버전의 한 쌍입니다. 앱 자체에는 Swift 코드가 필요하지 않습니다. C로만 작성한 앱은 어떤 Xcode 26으로도 빌드할 수 있으며, 최소 배포 타깃은 iOS 18.0입니다. 함수는 앱 확장이 아니라 앱의 프로세스(UIKit 앱)에서 호출합니다.

`<IosLibraryCApi/NativeToolkitC/Clipboard.h>`를 포함합니다. 이 헤더가 `Common.h`를 포함합니다. 헤더는 C99이고 ASCII로만 작성되어 있으며, `<stddef.h>`와 `<stdint.h>`만 포함합니다. 바인딩 생성 도구(ClangSharp, bindgen, ffigen)를 위해 같은 헤더가 `dist/1.15.0/ios/include/NativeToolkitC/`에도 있습니다. 클립보드에는 초기화 함수가 없습니다. 아래 예제에서는 `#include` 줄을 생략합니다.

```c
/* 라이브러리와 헤더는 같은 버전이어야 합니다. */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0이면 0x020000 */
if (version != NTK_VERSION) {
    /* 포함한 프레임워크가 이 헤더가 설명하는 것과 다릅니다. */
}

/* 모든 콜백의 system_code와 마찬가지로 iOS에서는 항상 0입니다. */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h`는 Windows C ABI가 반환하는 리스트 핸들 `ntk_string_list`도 선언합니다(`Common.h`는 모든 OS에서 같습니다). 2.0.0의 iOS 함수 중 이를 반환하는 것은 없습니다. 여러 OS에서 공유하는 코드는 같은 방법으로 이를 읽습니다.

```c
/* 문자열 리스트를 읽고 해제합니다(2.0.0의 iOS 함수는 이를 반환하지 않습니다). */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* NULL이면 0 */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* NULL에 대해서는 아무것도 하지 않습니다 */
}
```

#### 페이스트보드

스코프의 `NULL`은 일반 페이스트보드입니다. 이름 있는 페이스트보드와 고유 페이스트보드는 `ntk_clipboard_scope`로 지정하며, 그 `name`은 필수입니다.

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_string* name)
{
    /* 메인 스레드에서 호출됩니다. error가 NONE이 아니면 name은 NULL입니다. */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope에 넣을 이름 */
        size_t length = ntk_string_size(name);      /* 종료 문자를 뺀 바이트 수 */
        /* 나중에 필요하면 복사하세요. ntk_string_free까지 유효합니다. */
        (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL에 대해서는 아무것도 하지 않습니다 */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 일반 페이스트보드이면 CANNOT_REMOVE_GENERAL입니다. 존재하지 않는 이름은 에러 없이 삭제됩니다. */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 한 번 호출됩니다. 콜백 뒤에 메인 스레드에서, 또는 거부된 호출이 반환되기 전에 호출한 스레드에서
       호출됩니다. user_data는 여기서 해제합니다. */
}

/* 이름 있는 페이스트보드입니다. 생성하거나, 있으면 엽니다. NULL이나 빈 이름은 INVALID_PARAMETER입니다. */
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(
    NTK_CLIPBOARD_SCOPE_NAMED, "com.jonghyunkim.nativetoolkit.example.sample",
    &on_pasteboard_created, NULL, &release_request);

/* 고유 페이스트보드입니다. 이름은 시스템이 만들고 콜백이 받습니다. name은 읽지 않습니다. */
error = ntk_clipboard_create_pasteboard_async(NTK_CLIPBOARD_SCOPE_UNIQUE, NULL,
                                              &on_pasteboard_created, NULL, &release_request);

/* 이후 호출에서는 스코프로 페이스트보드를 지정합니다. */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* 또는 UNIQUE. 이름은 콜백이 준 것 */
scope.name = "com.jonghyunkim.nativetoolkit.example.sample";

/* 삭제에는 스코프를 전달합니다. NULL은 안 됩니다. */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);
```

#### 복사하기

`ntk_clipboard_write_content`는 하나의 내용을 담습니다. `kind`에 따라 읽는 필드가 정해지며, 나머지 필드는 읽지 않습니다. 내용 자체의 확인(URL 스킴, 색상 범위, 파일, 타입 식별자)은 라이브러리가 수행하며, 결과는 콜백으로 전달됩니다.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 메인 스레드에서 호출됩니다. INVALID_URI, INVALID_COLOR, FILE_NOT_FOUND, IMAGE_LOAD_FAILED,
       INVALID_IMAGE_DATA, INVALID_TYPE, EMPTY_CONTENT, CONTENT_TOO_LARGE, UNAVAILABLE은 여기로 옵니다. */
}

static void reset_content(ntk_clipboard_write_content* content, ntk_clipboard_content_kind kind)
{
    memset(content, 0, sizeof(*content));
    content->struct_size = (uint32_t)sizeof(*content);
    content->kind = kind;
}

/* path: 앱 번들 또는 컨테이너 안의 파일. NULL이나 ""는 INVALID_PARAMETER입니다. */
static void copy_image_file(const char* path)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_FILE);
    content.path = path;
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* png, png_size: PNG 이미지의 바이트. */
static void copy_image_data(const uint8_t* png, size_t png_size)
{
    ntk_clipboard_write_content content;
    reset_content(&content, NTK_CLIPBOARD_CONTENT_IMAGE_DATA);
    content.data = png;
    content.data_size = png_size;      /* 0은 EMPTY_CONTENT */
    content.ut_type = "public.png";
    (void)ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);
}

/* 일반 페이스트보드(스코프 NULL)에 일반 텍스트를 넣습니다. 빈 문자열도 유효합니다.
   NULL 옵션은 이 기기 전용, 만료 없음입니다. release는 NULL이어도 됩니다. */
ntk_clipboard_write_content content;
reset_content(&content, NTK_CLIPBOARD_CONTENT_PLAIN_TEXT);
content.text = "Hello from IosLibraryExample";
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* HTML과 그 일반 텍스트를 하나의 항목으로 넣습니다. 빈 html은 EMPTY_CONTENT, NULL text는 ""입니다. */
reset_content(&content, NTK_CLIPBOARD_CONTENT_HTML);
content.text = "plain body";
content.html = "<b>html body</b>";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* URL입니다. http, https, file 중 하나이며, 그 밖에는 INVALID_URI입니다. */
reset_content(&content, NTK_CLIPBOARD_CONTENT_URL);
content.url = "https://www.apple.com";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 색상입니다. 각 성분은 0.0에서 1.0입니다. alpha는 필수이며, 0으로 채운 구조체는 투명합니다. */
reset_content(&content, NTK_CLIPBOARD_CONTENT_COLOR);
content.red = 0.2;
content.green = 0.4;
content.blue = 0.8;
content.alpha = 1.0;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 자체 타입의 바이트입니다. */
const uint8_t custom[2] = {0xCA, 0xFE};
reset_content(&content, NTK_CLIPBOARD_CONTENT_CUSTOM_DATA);
content.data = custom;
content.data_size = sizeof(custom);
content.ut_type = "com.jonghyunkim.nativetoolkit.example.custom";
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 여러 일반 텍스트 항목입니다. count가 0이면 EMPTY_ITEMS이며 바로 반환됩니다. */
const char* const texts[3] = {"first", "second", "third"};
reset_content(&content, NTK_CLIPBOARD_CONTENT_MULTIPLE_TEXT);
content.texts = texts;
content.text_count = 3;
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_written, NULL, NULL);

/* 여러 표현을 가진 하나의 항목입니다. 모든 요소의 struct_size는 같습니다. 같은 ut_type이 두 번 있으면
   INVALID_PARAMETER입니다. */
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

#### 복사 옵션, 추가, 지우기

`ntk_clipboard_copy_options`는 `ClipboardCopyOptions`의 C 형식입니다. `NULL` 또는 0으로 채운 구조체가 기본값이며, 이 기기 전용, 만료 없음입니다. 필드가 `not_local_only`이므로 0이면 기본값이 유지됩니다.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* INVALID_EXPIRATION: 만료 시각이 미래가 아닙니다. */
}

/* now_unix_seconds: 현재 시각. 예를 들어 time(NULL)에서 가져옵니다. */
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
    options.has_expiration = 1;                                 /* expiration_unix_seconds를 읽습니다 */
    options.expiration_unix_seconds = now_unix_seconds + 30.0;  /* 유한하지 않으면 INVALID_PARAMETER */
    (void)ntk_clipboard_copy_async(&content, &options, scope, &on_written, NULL, NULL);
}

ntk_clipboard_write_content content;
memset(&content, 0, sizeof(content));
content.struct_size = (uint32_t)sizeof(content);
content.kind = NTK_CLIPBOARD_CONTENT_PLAIN_TEXT;
content.text = "LOCALONLY-BODY";

/* Handoff가 항목을 사용자의 다른 기기로 옮기도록 허용합니다. */
ntk_clipboard_copy_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* 추가: 기존 항목 뒤에 새 항목을 넣습니다. 옵션을 받지 않으므로 민감한 데이터에는 copy를 사용합니다. */
content.text = "appended item";
error = ntk_clipboard_append_async(&content, NULL, &on_written, NULL, NULL);

/* 모든 항목을 삭제합니다. 페이스트보드 자체는 남습니다. */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

#### 읽어 오기

**`ntk_clipboard_read_async`와 `ntk_clipboard_read_data_async`는 어느 스레드에서 호출하든, 다른 앱이 기록한 내용의 붙여넣기 허용을 iOS가 사용자에게 묻는 동안 메인 스레드를 멈춥니다**([읽기](#읽기) 참고). 거부된 붙여넣기는 실패가 아닙니다. 읽기는 타입도 텍스트도 없는 항목 하나를 주고, 데이터 읽기는 `NULL`을 줍니다. 이 대기를 피하려면 [`ntk_clipboard_load_item_async`](#로드와-취소)를 사용하세요. `ntk_clipboard_get_snapshot_async`는 메타데이터만 읽습니다.

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result는 NULL입니다 */
    }
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 비어 있음. 에러가 아닙니다 */
    size_t item;
    for (item = 0; item < item_count; ++item) {
        size_t type_count = ntk_clipboard_read_result_item_type_count(result, item);
        size_t index;
        for (index = 0; index < type_count; ++index) {
            const char* type = ntk_clipboard_read_result_item_type_at(result, item, index, NULL);
            (void)type;
        }
        size_t text_size = 0;
        /* 항목에 없으면 각각 NULL입니다. 이미지 바이트는 읽지 않고 타입만 줍니다. */
        const char* text = ntk_clipboard_read_result_item_text_at(result, item, &text_size);
        const char* url = ntk_clipboard_read_result_item_url_at(result, item, NULL);
        const char* image_type = ntk_clipboard_read_result_item_image_type_at(result, item, NULL);
        (void)text; (void)url; (void)image_type;
    }
    ntk_clipboard_read_result_free(result);
}

static void NTK_CALL on_read_data(void* user_data, ntk_clipboard_error error, uint32_t system_code, ntk_bytes* data)
{
    /* 그 타입을 가진 항목이 없을 때와 사용자가 붙여넣기를 거부했을 때 data는 NULL입니다. */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* 핸들이면 NULL이 아닙니다. 0바이트여도 마찬가지입니다 */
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
    /* 첫 번째 항목의 타입입니다. */
    size_t type_count = ntk_clipboard_snapshot_type_count(snapshot);
    const char* first_type = ntk_clipboard_snapshot_type_at(snapshot, 0, NULL);   /* 범위를 벗어나면 NULL */
    /* 각 항목의 타입입니다. */
    size_t item_type_count = ntk_clipboard_snapshot_item_type_count(snapshot, 0);
    const char* item_type = ntk_clipboard_snapshot_item_type_at(snapshot, 0, 0, NULL);
    if (ntk_clipboard_snapshot_has_matching(snapshot)) {
        size_t count = ntk_clipboard_snapshot_matching_count(snapshot);
        size_t i;
        for (i = 0; i < count; ++i) {
            int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 범위를 벗어나면 -1 */
            (void)matching_item;
        }
    }
    (void)has_strings; (void)has_urls; (void)has_images; (void)has_colors; (void)number_of_items;
    (void)type_count; (void)first_type; (void)item_type_count; (void)item_type;
    ntk_clipboard_snapshot_free(snapshot);
}

/* 메인 스레드가 기다려도 되는 곳에서 호출합니다. 예를 들어 사용자가 붙여넣기를 요청한 뒤입니다. */
ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.png", NULL, &on_read_data, NULL, NULL);

/* 메타데이터만 읽습니다. 타입을 지정하지 않으면 matching_types는 NULL이어도 되고, has_matching은 0입니다. */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);
```

#### 로드와 취소

`ntk_clipboard_load_item_async`는 메인 스레드를 멈추지 않습니다. 15초 타임아웃에는 사용자가 붙여넣기 권한 요청에 응답하는 시간도 포함됩니다(`NTK_CLIPBOARD_ERROR_TIMED_OUT`. 그 뒤의 응답으로는 아무것도 전달되지 않습니다). 거부된 붙여넣기는 `NTK_CLIPBOARD_ERROR_LOAD_FAILED`입니다. 이 함수가 기록하는 요청 ID를 `ntk_clipboard_cancel_load`에 전달하면 어느 스레드에서든 로드를 취소할 수 있으며, 로드는 `NTK_CLIPBOARD_ERROR_CANCELED`로 끝납니다. 로드가 시작되기 전에 취소하면 아무것도 읽지 않습니다. 시작과 동시에 취소하면 붙여넣기 권한 요청이 표시될 수 있습니다.

```c
static void NTK_CALL on_loaded(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_clipboard_loaded_item* item)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* 취소: 정상적인 결과입니다 */
    }
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                     /* TIMED_OUT, LOAD_FAILED, NO_MATCHING_ITEM 등. item은 NULL입니다 */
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
        const char* type = ntk_clipboard_loaded_item_image_type(item, NULL);   /* 항상 "public.png" */
        (void)png; (void)type;
        break;
    }
    case NTK_CLIPBOARD_ITEM_FILE: {
        /* 파일과 그 상위 디렉터리는 호출자의 것입니다. 사용이 끝나면 둘 다 삭제합니다. _free는 삭제하지 않습니다. */
        const char* path = ntk_clipboard_loaded_item_file_path(item, NULL);
        (void)path;
        break;
    }
    default:
        break;                      /* 이후 버전의 종류 */
    }
    ntk_clipboard_loaded_item_free(item);
}

uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_TEXT, NULL, NULL,
                                                          &on_loaded, NULL, NULL, &request_id);
/* 어느 스레드에서든 언제든 호출할 수 있습니다. 알 수 없거나 끝난 request_id에는 아무것도 하지 않고 NONE을 반환합니다. */
error = ntk_clipboard_cancel_load(request_id);

/* 한 가지 타입의 파일입니다. ut_type은 FILE에서는 필수이고 다른 종류에서는 읽지 않습니다.
   out_request_id는 NULL이어도 됩니다. 그 경우 로드를 취소할 수 없습니다. */
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_FILE, "public.data", NULL,
                                      &on_loaded, NULL, NULL, NULL);
error = ntk_clipboard_load_item_async(NTK_CLIPBOARD_ITEM_IMAGE, NULL, NULL, &on_loaded, NULL, NULL, NULL);
```

#### 감지하기

패턴은 `NTK_CLIPBOARD_PATTERN_*` 비트의 집합입니다. 0은 `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`, 알 수 없는 비트는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며 둘 다 바로 반환됩니다. `ntk_clipboard_detect_values_async`는 내용을 읽습니다. 5초 타임아웃에는 붙여넣기 권한 요청에 응답하는 시간도 포함되며, 거부된 붙여넣기는 `NTK_CLIPBOARD_ERROR_DETECTION_FAILED`입니다. 값은 UTF-8 JSON 객체로 전달됩니다. 이 형식은 ABI의 일부입니다. 요청하거나 발견된 패턴과 관계없이 아래의 키는 항상 모두 있으며, 이후 버전에서 키가 추가될 수는 있어도 이 키들은 바뀌지 않습니다. 발견되지 않은 값은 마지막 열과 같이 `null` 또는 `[]`입니다.

| 키 | 타입 | 발견되지 않은 경우 |
|---|---|---|
| `detectedPatterns` | 문자열 배열. `ClipboardDetectionPattern`의 `rawValue`(`"probableWebURL"`, `"emailAddress"` 등)이며, 순서는 보장되지 않습니다 | `[]` |
| `probableWebURL`, `probableWebSearch` | 문자열 | `null` |
| `number` | 숫자. 유한하지 않은 값은 `null` | `null` |
| `links` | 문자열 배열 | `[]` |
| `emailAddresses`, `phoneNumbers` | 객체 `{"value": string, "label": string or null}`의 배열 | `[]` |
| `postalAddresses` | 객체 `{"street", "city", "state", "postalCode", "country"}`의 배열. 각각 문자열 또는 `null` | `[]` |
| `calendarEvents` | 객체의 배열. `"startDate"`와 `"endDate"`(소수 초를 포함한 UTC의 ISO 8601, 예: `"2027-03-03T10:00:00.000Z"`, 또는 `null`), `"startTimeZone"`과 `"endTimeZone"`(시간대 식별자 또는 `null`), `"isAllDay"`(`true` 또는 `false`) | `[]` |
| `flightNumbers` | 객체 `{"airline": string, "flightNumber": string}`의 배열 | `[]` |
| `moneyAmounts` | 객체 `{"amount": number, "currency": string}`의 배열. `amount`가 유한하지 않으면 `null` | `[]` |
| `shipmentTrackingNumbers` | 객체 `{"carrier": string, "trackingNumber": string}`의 배열 | `[]` |

다른 반환 텍스트와 마찬가지로 문자열 안의 U+0000은 U+FFFD가 됩니다.

```c
static void NTK_CALL on_patterns(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                 ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL) != 0) {
        /* 페이스트보드에 웹 URL이 있을 가능성이 높습니다. */
    }
}

static void NTK_CALL on_values(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                               ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON 라이브러리로 파싱합니다 */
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
/* 내용을 읽지 않습니다. 붙여넣기 권한 요청이 표시되지 않습니다. */
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(all, NULL, &on_patterns, NULL, NULL);
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL);
```

#### 변경 이벤트

리스너 등록과 감시는 별개입니다. 리스너를 추가하는 것만으로는 감시가 시작되지 않으며, 제거해도 감시는 멈추지 않습니다. 감시는 각각 전용 함수로 시작하고 중지합니다. 한 번에 감시하는 페이스트보드는 하나뿐이며, 시작하면 이전 감시를 대체합니다. `NTK_CLIPBOARD_ERROR_UNAVAILABLE`로 실패한 경우에도 이전 감시는 이미 중지된 상태입니다. `ntk_clipboard_stop_observing_async`는 다른 컴포넌트(또는 `IosClipboardManager.shared`를 사용하는 Swift 코드)가 시작한 감시라도 프로세스의 모든 사용자에 대해 감시를 멈춥니다. 나중에 등록하는 리스너를 위해 이벤트가 보관되지는 않습니다.

Swift API와 마찬가지로 iOS는 이 앱이 포그라운드에 있는 동안 수행한 변경만 알립니다. `ntk_clipboard_check_foreground_change_async`는 변경 횟수를 마지막 확인과 비교합니다(포그라운드 여부는 직접 확인하지 않습니다). 페이스트보드에 대한 첫 확인은 0을 주며, 해석할 수 없는 페이스트보드도 0을 줍니다.

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* 메인 스레드에서 호출됩니다. change는 호출자의 것입니다. */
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
        /* 감시하던 이름 있는 페이스트보드가 삭제되었습니다. */
    }
    ntk_clipboard_scope_kind scope_kind = ntk_clipboard_change_scope_kind(change);
    const char* scope_name = ntk_clipboard_change_scope_name(change, NULL);   /* 일반 페이스트보드이면 NULL */
    (void)scope_kind; (void)scope_name;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 한 번 호출됩니다. 리스너를 제거한 뒤 메인 스레드에서, 또는 추가에 실패했을 때 호출한 스레드에서
       호출됩니다. user_data는 여기서 해제합니다. */
}

static void NTK_CALL on_observing(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 시작: 스코프를 해석할 수 없으면 UNAVAILABLE입니다. 중지: 항상 NONE입니다. */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 마지막 확인 이후 페이스트보드가 바뀌었으면 changed는 0이 아닌 값입니다. */
}

void* state = NULL;   /* 자체 상태이며 user_data로 다시 전달됩니다 */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener(&on_clipboard_changed, state,
                                                              &release_listener_state, &listener);
error = ntk_clipboard_start_observing_async(NULL, &on_observing, NULL, NULL);

/* 앱이 포그라운드로 돌아왔을 때 호출합니다. */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);

/* 나중에. remove 뒤에는 핸들이 무효입니다. NULL에는 아무것도 하지 않습니다. 메인 스레드에서 제거하면
   리스너에 더 이상 이벤트가 오지 않습니다. 다른 스레드에서 제거하면 release가 실행될 때까지 이벤트가 올 수 있습니다. */
ntk_clipboard_listener_remove(listener);
listener = NULL;
error = ntk_clipboard_stop_observing_async(&on_observing, NULL, NULL);
```

#### 에러 값

`ntk_clipboard_error`는 위 함수 중 읽기용 함수, `_free` 함수, `ntk_clipboard_listener_remove`를 제외한 모든 함수의 반환 값이자, 모든 콜백의 `error`입니다. 값은 어느 쪽에서든 올 수 있습니다. 반환 값은 호출이 수락되었는지를, 콜백은 수락된 작업이 어떻게 끝났는지를 알려 줍니다. 값은 늘어날 수 있으므로 `default` 분기를 작성하세요.

| 값 | 이름 | 위치 | 조건 | Swift `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 둘 다 | 수락됨 / 성공 | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 반환 값 | `NULL` 콜백이나 필수 인수, 잘못된 UTF-8, 2.0.0 크기보다 작거나 4096보다 큰 `struct_size`, 0이 아닌 예약 필드, 범위를 벗어난 종류나 패턴 비트, `NULL`이거나 빈 페이스트보드 이름이나 이미지 경로, 표현에서 두 번 나오는 같은 `ut_type`, 유한하지 않은 만료 시각, 생성에 전달한 `GENERAL`, 삭제에 전달한 `NULL` 스코프, `NULL` `out_listener` | `CLIPBOARD_INVALID_REQUEST`는 C에서 발생하지 않습니다 |
| 2 | `NTK_CLIPBOARD_ERROR_NOT_INITIALIZED` | - | iOS에서는 반환되지 않음 | - |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 반환 값 | 이 버전이 모르는 구조체 부분에 0이 아닌 값이 있음 | - |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | 콜백 | 분류되지 않은 실패 | `CLIPBOARD_UNKNOWN` |
| 5 | `NTK_CLIPBOARD_ERROR_OUT_OF_MEMORY` | - | iOS에서는 반환되지 않음 | - |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | 콜백 | 빈 `html`, 또는 0바이트의 이미지 데이터, 커스텀 데이터, 표현 | `CLIPBOARD_EMPTY_CONTENT` |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 반환 값 | `text_count` 또는 `representation_count`가 0 | `CLIPBOARD_EMPTY_ITEMS` |
| 8 | `NTK_CLIPBOARD_ERROR_INVALID_URI` | 콜백 | 빈 URL, 또는 `http`, `https`, `file` 이외의 스킴 | `CLIPBOARD_INVALID_URL` |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | 콜백 | 이름 있는 페이스트보드나 고유 페이스트보드를 해석할 수 없음 | `CLIPBOARD_UNAVAILABLE` |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 반환 값 | `patterns`가 0 | `CLIPBOARD_EMPTY_PATTERNS` |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | 콜백 | 유효하지 않은 UTI | `CLIPBOARD_INVALID_TYPE` |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | 콜백 | 페이스트보드 이름이 비었거나 그 밖의 이유로 사용할 수 없음 | `CLIPBOARD_INVALID_NAME` |
| 15 | `NTK_CLIPBOARD_ERROR_INVALID_COLOR` | 콜백 | 색상 성분이 0.0에서 1.0 범위를 벗어나거나 유한하지 않음 | `CLIPBOARD_INVALID_COLOR` |
| 16 | `NTK_CLIPBOARD_ERROR_INVALID_IMAGE_DATA` | 콜백 | 디코딩할 수 없는 이미지 데이터 | `CLIPBOARD_INVALID_IMAGE_DATA` |
| 17 | `NTK_CLIPBOARD_ERROR_INVALID_EXPIRATION` | 콜백 | 미래가 아닌 만료 시각 | `CLIPBOARD_INVALID_EXPIRATION` |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | 콜백 | 64 MiB 초과 | `CLIPBOARD_CONTENT_TOO_LARGE` |
| 19 | `NTK_CLIPBOARD_ERROR_FILE_NOT_FOUND` | 콜백 | 이미지 파일이 존재하지 않음 | `CLIPBOARD_FILE_NOT_FOUND` |
| 20 | `NTK_CLIPBOARD_ERROR_IMAGE_LOAD_FAILED` | 콜백 | 이미지 파일을 이미지로 읽을 수 없음 | `CLIPBOARD_IMAGE_LOAD_FAILED` |
| 21 | `NTK_CLIPBOARD_ERROR_IMAGE_ENCODE_FAILED` | 콜백 | 로드한 이미지를 PNG로 다시 인코딩할 수 없었음 | `CLIPBOARD_IMAGE_ENCODE_FAILED` |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | 콜백 | 일반 페이스트보드를 삭제하도록 전달함 | `CLIPBOARD_CANNOT_REMOVE_GENERAL` |
| 23 | `NTK_CLIPBOARD_ERROR_NO_MATCHING_ITEM` | 콜백 | 요청한 종류나 타입을 가진 항목이 없음(`ut_type`이 빈 `FILE`도 포함) | `CLIPBOARD_NO_MATCHING_ITEM` |
| 24 | `NTK_CLIPBOARD_ERROR_LOAD_FAILED` | 콜백 | 로드가 실패함. 사용자가 붙여넣기를 거부한 경우도 포함합니다 | `CLIPBOARD_LOAD_FAILED` |
| 25 | `NTK_CLIPBOARD_ERROR_UNEXPECTED_TYPE` | 콜백 | 항목을 요청한 종류로 변환할 수 없었음 | `CLIPBOARD_UNEXPECTED_TYPE` |
| 26 | `NTK_CLIPBOARD_ERROR_FILE_COPY_FAILED` | 콜백 | 로드한 파일을 임시 위치로 복사할 수 없었음 | `CLIPBOARD_FILE_COPY_FAILED` |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | 콜백 | `ntk_clipboard_cancel_load` | `CLIPBOARD_CANCELLED`(C 이름은 L이 하나입니다) |
| 28 | `NTK_CLIPBOARD_ERROR_TIMED_OUT` | 콜백 | 감지(5초)나 로드(15초)가 너무 오래 걸림. 붙여넣기 권한 요청에 응답하는 시간도 포함합니다 | `CLIPBOARD_TIMED_OUT` |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | 콜백 | 감지가 실패함. `ntk_clipboard_detect_values_async`에서 사용자가 붙여넣기를 거부한 경우도 포함합니다 | `CLIPBOARD_DETECTION_FAILED` |

10과 11은 iOS에서 사용되지 않습니다(Android의 `READ_NOT_ALLOWED`와 `SECURITY`입니다). 이름이 같은 값은 Android에서도 번호가 같습니다.

| Swift API | C ABI |
|---|---|
| `IosClipboardManager.shared` | 없음(함수는 전역이며 `shared`를 사용합니다) |
| `PasteboardScope` | `ntk_clipboard_scope`(`NULL`은 `.general`) |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_pasteboard_async`(이름은 `ntk_string`으로 전달됩니다) / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async` |
| `ClipboardContent` | `ntk_clipboard_write_content`(`kind`와 그 필드)와 `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_copy_options`(`not_local_only`, `has_expiration`, `expiration_unix_seconds`) |
| `read`와 `ClipboardReadResult` | `ntk_clipboard_read_async`와 `ntk_clipboard_read_result_item_count` / `_item_type_count` / `_item_type_at` / `_item_text_at` / `_item_url_at` / `_item_image_type_at` / `_free` |
| `readData` | `ntk_clipboard_read_data_async`와 `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot`과 `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async`와 `ntk_clipboard_snapshot_*`(`typeIdentifiers`: `_type_count` / `_type_at`, `allTypeIdentifiers`: `_item_type_count` / `_item_type_at`, `matchingItemIndexes`: `_has_matching` / `_matching_count` / `_matching_at`) |
| `loadItem(_:scope:requestBox:completion:)` / `cancelLoad(_:)` | `ntk_clipboard_load_item_async`(요청 ID) / `ntk_clipboard_cancel_load` |
| `ClipboardLoadedItem` | `ntk_clipboard_loaded_item_kind` / `_text` / `_url` / `_image_data` / `_image_type` / `_file_path` / `_free` |
| `cancelAllLoads` | 없음(요청마다 취소합니다) |
| `detectPatterns` | `ntk_clipboard_detect_patterns_async`와 `NTK_CLIPBOARD_PATTERN_*` 비트 |
| `detectValues`와 `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async`와 JSON 객체 |
| `startObserving` / `stopObserving` | `ntk_clipboard_start_observing_async` / `_stop_observing_async` |
| `onEvent`와 `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener` / `ntk_clipboard_listener_remove`와 `ntk_clipboard_change_kind` / `_scope_kind` / `_scope_name` / `_types_added_count` / `_types_added_at` / `_types_removed_count` / `_types_removed_at` / `_free` |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteControl`, `PasteControlFactory` | 없음 |
| `init(timeouts:limits:)` | 없음(`shared`의 기본값을 사용합니다) |
| `ClipboardError.errorCode` | `ntk_clipboard_error`(위 표) |

---

## macOS

macOS 15.0 이상의 시스템 페이스트보드(`NSPasteboard`)입니다. macOS 라이브러리는 하나의 구현을 두 가지 공개 API로 제공하며, 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | XCFramework |
|---|---|---|---|
| Swift API | `MacClipboardManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_clipboard_*` | `<MacLibraryCApi/NativeToolkitC/Clipboard.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`. `mac-native-toolkit-2.0.0.xcframework`와 함께 사용합니다 |

- 최소 배포 타깃: macOS 15.0
- Xcode: Swift API를 사용해 빌드하려면 26.3 이상
- 지원 범위: 복사와 추가, 읽기와 스냅샷, 이름 있는 페이스트보드와 고유 페이스트보드, 어느 스레드에서든 `RequestBox`로 취소할 수 있는 패턴 감지(macOS 15.4 이상), 여러 수신자를 둘 수 있는 변경 감시, 배치만 하면 바로 쓸 수 있는 붙여넣기 버튼(Swift API만)입니다.
- 다른 기능과 앱 전체에서 바뀌는 점: [macOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#macos-라이브러리를-200으로-마이그레이션)

### 1.x에서 바뀐 점

모듈 이름은 `MacLibrary` 그대로이며, 1.x의 클립보드 작업은 이름과 인수가 바뀌지 않습니다. 바뀌는 점은 다음과 같습니다.

| 1.x | 2.0.0 |
|---|---|
| 버전 1.3.0의 라이브러리 XCFramework | `mac-native-toolkit-2.0.0.xcframework`. Swift 6 언어 모드로 빌드되어 있습니다 |
| `ClipboardCallbackResult`, `ClipboardVoidCallback`, `startObserving`의 `onEvent`, `makePasteButton`의 `onPaste` | 같은 이름 그대로이며 `@Sendable`이 되었습니다. Swift 6 언어 모드에서는 `Sendable`이 아닌 값을 캡처하는 클로저는 더 이상 컴파일되지 않습니다 |
| `ClipboardLog`와 `Log` | 제거되었습니다. 라이브러리는 `os.Logger`로 로그를 남깁니다 |
| 별도 XCFramework인 Unity 브리지 | 배포하지 않습니다. C, C++, Objective-C와 다른 언어는 [C ABI](#c-abi-2)를 사용합니다 |
| `startObserving(scope:interval:onEvent:)`가 변경의 유일한 수신자였습니다 | 새 `changes` 허브의 등록 하나를 관리합니다. `changes.add`로 수신자를 더 등록할 수 있습니다([여러 수신자(changes)](#여러-수신자changes) 참조) |
| 감지를 취소할 수 없었습니다 | `detectPatterns`, `detectValues`, `detectMetadata`가 `RequestBox`를 받으며, `cancelLoad(_:)`로 어느 스레드에서든 감지 하나를 취소할 수 있습니다([감지 하나 취소(RequestBox)](#감지-하나-취소requestbox) 참조) |

### MacClipboardManager

`MacClipboardManager`는 클립보드의 진입점이며, 일반적인 용도에는 인스턴스 `MacClipboardManager.shared`를 사용합니다. 아래 예제는 샘플 앱과 마찬가지로 `os.Logger`로 로그를 남깁니다.

```swift
import MacLibrary
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "ClipboardSampleView")

let manager = MacClipboardManager.shared
```

<p align="center">
    <img src="images/mac/clipboard/Example_MacClipboardManager_Overview.png" alt="Example_MacClipboardManager_Overview" width="400" />
</p>

이 절의 스크린샷은 `MacLibraryExample`의 것입니다. 이 앱의 Clipboard 화면은 아래 절과 같은 순서로 작업을 묶어 두었습니다.

#### 스레드

| 멤버 | 스레드 |
|---|---|
| `shared`와 모든 작업 | 메인 액터. SwiftUI와 AppKit 코드는 이미 메인 액터에서 실행됩니다. 다른 컨텍스트에서는 `await MainActor.run { ... }`을 사용해 주세요 |
| `cancelLoad(_:)` | 어느 스레드에서든 호출할 수 있으며 메인 스레드를 기다리지 않습니다. 메인 액터에서 `shared`를 한 번 읽고, 그 참조를 보관해 두었다가 다른 곳에서 호출해 주세요 |
| 콜백 방식의 완료 | 메인 액터에서 정확히 한 번 |
| `startObserving`의 `onEvent`, `changes`의 핸들러, 붙여넣기 버튼의 `onPaste` | 메인 액터 |
| 붙여넣기 버튼 뷰의 해제 | 메인 스레드. 해제한 뒤에는 `onPaste`가 호출되지 않습니다 |

macOS가 앱의 붙여넣기를 허용할지 사용자에게 묻는 동안에도 메인 스레드는 계속 동작합니다. 다른 완료는 도착하며, 묻게 만든 작업은 사용자가 응답한 뒤에 완료됩니다.

#### 두 가지 호출 방식

페이스트보드에 접근하는 모든 작업에는 두 가지 형태가 있습니다.

- `async throws`(Swift에서 호출할 때 권장): 타입이 있는 값을 반환하며, 실패하면 `ClipboardError`를 throw합니다.
- 콜백: `(isSuccess, value?, errorCode, errorMessage?)`이며, `removePasteboard`는 `(isSuccess, errorCode, errorMessage?)`입니다. 콜백은 이른 실패의 경우에도 메인 액터에서 정확히 한 번 실행됩니다. `nil`을 넘기면 결과를 보고하지 않고 작업만 수행합니다.

```swift
// async throws(Swift에서 호출할 때 권장)
Task {
    do {
        let ownership = try await MacClipboardManager.shared.copy(content, scope: scope)
        logger.info("changeCount=\(ownership.changeCount)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}

// 콜백(동등)
MacClipboardManager.shared.copy(content, scope: scope) { isSuccess, ownership, errorCode, errorMessage in
    logger.info("isSuccess=\(isSuccess), errorCode=\(errorCode)")
}
```

`accessBehavior`, `startObserving`, `stopObserving`, `checkForegroundChange`, `makePasteButton`, `cancelLoad`, `changes` 허브는 바로 완료되므로 동기 형태 하나만 있습니다.

아래 예제는 샘플 앱과 마찬가지로 `async throws` 방식을 사용합니다. SwiftUI `Button`의 액션은 동기이므로 각 호출을 `Task { ... }`로 감쌉니다. `scope`는 샘플 화면에서 선택한 페이스트보드입니다([스코프](#스코프-1) 참조).

#### 콘텐츠는 타입 식별자와 바이트의 딕셔너리입니다

`ClipboardContent`는 순서가 있는 항목 목록을 담고, 각 항목은 Uniform Type Identifier에서 그 바이트로의 딕셔너리를 담습니다. 편의용 `.plainText` 케이스는 없습니다. 작성한 그대로가 페이스트보드에 실립니다.

```swift
let content = ClipboardContent(items: [
    ClipboardItemData(representations: [
        "public.utf8-plain-text": Data("Copied from MacLibraryExample.".utf8)
    ])
])
```

타입 식별자는 시스템이 선언하고 있는지가 아니라 형식으로 검사합니다. `com.mycompany.myformat`도 쓰고 읽을 수 있습니다. 붙여넣기 버튼은 예외입니다([붙여넣기 컨트롤](#붙여넣기-컨트롤-1) 참조).

#### 기본값

| 설정 | 기본값 |
|---|---|
| `scope` | `.general`(시스템 페이스트보드) |
| `copy`의 `options` | `ClipboardCopyOptions.default`. 즉 `localOnly: true`입니다 |
| 감시의 `interval` | `MacClipboardManager.defaultObservationInterval`(0.5초). 0보다 크고 60 이하여야 합니다 |
| 붙여넣기 버튼의 `timeout` | 15초 |
| 크기 상한(`ClipboardLimits.default`) | 10 MiB를 넘는 표현은 로그에 기록됩니다. 100 MiB를 넘는 표현, 또는 합계가 200 MiB를 넘는 콘텐츠는 1506으로 실패합니다. 다른 상한은 `MacClipboardManager(limits:)`에 넘겨 주세요 |

크기 상한은 잠정값입니다. 실제 하드웨어에서 측정한 값이 아닙니다.

#### 개인정보 보호: macOS가 묻는 것

macOS 15.4부터는 다른 앱이 일반 페이스트보드에 넣은 내용을 읽으면 macOS가 붙여넣기를 허용할지 사용자에게 물을 수 있습니다. 작업별 동작은 다음과 같습니다.

| 작업 | 내용을 읽는가 | 사용자에게 물을 수 있는가 | 사용자가 거부한 경우 | 취소 가능 여부 |
|---|---|---|---|---|
| `detectPatterns` | 아니요 | 아니요 | - | 예, `RequestBox`로 |
| `detectMetadata` | 아니요 | 아니요 | -(묻지 않고 1514로 실패할 수 있습니다. [메타데이터 감지](#메타데이터-감지) 참조) | 예, `RequestBox`로 |
| `detectValues` | 예 | 예 | `detectionDenied`(1514)를 throw합니다 | 예, `RequestBox`로 |
| `read`, `readData` | 예 | 예 | 에러가 되지 않습니다. 페이스트보드가 비어 있는 것으로 읽힙니다 | 아니요 |
| `snapshot` | 아니요. 공지된 타입을 나열할 뿐 페이로드는 가져오지 않습니다 | 측정하지 않았습니다(macOS가 그래도 사용자에게 접근을 알릴 수 있습니다) | 측정하지 않았습니다 | 아니요 |
| `accessBehavior` | 아니요 | 아니요 | - | - |
| `copy`, `append`, `clear` | - | 아니요 | - | - |

- 내용을 읽지 않는다고 해서 사용자에게 알려지지 않는다는 보장은 아닙니다. macOS는 어떤 읽기든 사용자에게 알릴 수 있습니다.
- 거부된 `read`나 `readData`는 빈 페이스트보드와 구별할 수 없습니다.
- 이름 있는 페이스트보드와 고유 페이스트보드에서 사용자에게 물을 수 있는지는 측정하지 않았습니다.

### 설정

1. `mac-native-toolkit-2.0.0.xcframework`를 **Embed & Sign**으로 앱 타깃에 추가합니다(절차는 [지원 플랫폼: macOS](index.ko.md#지원-플랫폼-macos-arm64-x86_64)에 있습니다).
2. 클립보드를 사용하는 곳에서 라이브러리를 임포트합니다.

```swift
import MacLibrary
```

초기화와 entitlement는 필요하지 않습니다.

### 스코프

스코프는 `.general`, `.named(String)`, `.unique(String)` 중 하나입니다. 일반 페이스트보드는 항상 존재합니다. 이름 있는 페이스트보드와 고유 페이스트보드는 만들어야 하며, **앱이 종료되어도 해제되지 않습니다**. 페이스트보드 서버에 남아 있기 때문입니다. `removePasteboard(_:)`로 해제하고, 이름 있는 페이스트보드에는 기밀 데이터를 절대 두지 마세요.

#### 이름 있는 페이스트보드 생성

`createPasteboard`는 페이스트보드를 만들거나 **같은 이름이 이미 있으면 그것을 가져오므로**, 같은 이름으로 두 번 요청하면 내용이 그대로인 같은 페이스트보드가 반환됩니다.

```swift
Task {
    let scope = try await MacClipboardManager.shared.createPasteboard(.named("nt-sample"))
}
```

#### 고유 페이스트보드 생성

고유 페이스트보드에는 매번 시스템이 새 이름을 붙이며, `createPasteboard`가 반환한 스코프는 삭제할 때까지 그 페이스트보드를 가리킵니다. 다른 고유 페이스트보드를 만들어도 처음 것은 바뀌지 않습니다. 샘플 앱은 스코프를 한 번에 하나만 유지하므로, 새로 만들기 전에 이전 페이스트보드를 삭제합니다. 더 이상 필요 없는 페이스트보드는 삭제해 주세요.

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(previous)
    let scope = try await MacClipboardManager.shared.createPasteboard(.unique)
}
```

#### 현재 페이스트보드 삭제

```swift
Task {
    try await MacClipboardManager.shared.removePasteboard(scope)
}
```

#### general 삭제(에러 1508)

일반 페이스트보드와 그 밖의 표준 페이스트보드는 해제할 수 없습니다.

```swift
Task {
    do {
        try await MacClipboardManager.shared.removePasteboard(.general)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1508
    }
}
```

#### 빈 이름으로 페이스트보드 생성(에러 1505)

빈 이름은 거부됩니다.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.createPasteboard(.named(""))
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1505
    }
}
```

### 복사

`copy`는 페이스트보드의 소유권을 가져와 내용을 바꾸고, 나중에 `append`에 필요한 `PasteboardOwnership`(스코프와 쓰기 후의 변경 횟수)을 반환합니다.

#### 텍스트 복사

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

#### URL 복사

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

#### 이미지 복사

`pngData`는 PNG 이미지의 바이트입니다. 샘플 앱은 8 x 8 크기의 색 견본을 그립니다.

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

#### 여러 항목 복사

모든 항목이 페이스트보드에 실립니다. **받는 앱이 그중 어느 것을 사용할지는 그 앱이 정합니다.** 예를 들어 TextEdit는 모두 붙여넣습니다.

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

#### 여러 표현 복사

같은 내용을 두 번 담은 항목 하나입니다. 한 형식을 읽지 못하는 앱도 다른 형식을 찾을 수 있습니다.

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

#### 부분 붙여넣기 콘텐츠 복사

항목 두 개 중 하나는 샘플의 붙여넣기 버튼이 받지 않는 타입입니다. [붙여넣기 컨트롤](#붙여넣기-컨트롤-1)을 위해 페이스트보드를 준비하는 것으로, 버튼은 부분 실패가 아니라 항목 하나를 받습니다.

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

#### 빈 콘텐츠 복사(에러 1501)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(ClipboardContent(items: []), scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1501
    }
}
```

#### 표현이 없는 항목 복사(에러 1502)

표현이 없는 항목은 거부됩니다.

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

### 복사 옵션

`ClipboardCopyOptions(localOnly:)`는 내용을 유니버설 클립보드로 사용자의 다른 기기에 제공할지를 정합니다.

#### localOnly의 기본값은 true입니다

**요청하지 않는 한, 복사한 내용은 다른 기기에 제공되지 않습니다.** `ClipboardCopyOptions.default`는 `localOnly: true`이며, 옵션을 넘기지 않으면 `copy`가 이를 사용합니다. 내용을 다른 기기로 보내려면 `localOnly: false`를 넘겨 주세요. 샘플 앱에서는 토글이 이 값을 설정합니다.

```swift
Task {
    let options = ClipboardCopyOptions(localOnly: false)   // 다른 기기에 제공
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

2026-09-03에 Handoff로 macOS 26.3과 iOS 18.7.2 사이에서 측정했습니다. `localOnly: false`이면 약 1초 만에 연결된 기기에 내용이 도착했고, `localOnly: true`이면 도착하지 않았으며 상대 기기는 자신의 클립보드를 유지했습니다. 이는 한 쌍의 기기에서 얻은 결과이므로, 모든 기기와 OS에 대한 보장이 아니라 그 조합에 대한 근거로 받아들여 주세요.

### 추가

`append`는 **소유권이 가리키는 페이스트보드에** 항목을 추가합니다. 스코프를 따로 받지 않습니다. 소유권이 스코프를 담고 있습니다.

#### 복사한 뒤 추가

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

`append`도 소유권을 반환합니다. 샘플 앱의 AppendWithLastOwnership 버튼처럼 이를 다음 `append`에 넘겨 주세요.

#### 추가는 추가 대상의 개인정보 설정을 이어받습니다

`append`는 옵션을 받지 않습니다. `localOnly: true`로 복사한 내용에 추가해도 페이스트보드가 다시 공개되지는 않습니다. 원래 내용도, 추가한 항목도 다른 기기에 도착하지 않습니다. 2026-09-03에 위와 같은 기기 조합에서 측정했습니다.

#### 소유권을 잃은 상태에서 추가(에러 1511)

자신의 앱이든 다른 애플리케이션이든 다른 무언가가 페이스트보드에 쓰는 순간 소유권을 잃습니다. `append`는 먼저 변경 횟수를 비교하고, 쓰지 않은 채 throw합니다. 샘플 앱은 두 번 복사한 뒤 첫 번째 소유권으로 추가합니다.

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

페이스트보드를 가져간 것이 자신의 앱이든 다른 애플리케이션이든 에러는 같습니다. 라이브러리는 누가 가져갔는지가 아니라 소유권이 더 이상 유효하지 않다는 것을 보고합니다. iOS와 달리, 다른 앱이 쓴 뒤에 `append`가 조용히 성공하는 일은 없습니다.

### 읽기 / 확인

#### 읽기

`read`는 모든 항목과 그 모든 표현, 그리고 변경 횟수를 반환합니다.

```swift
Task {
    let result = try await MacClipboardManager.shared.read(scope: scope)
    for (index, item) in result.items.enumerated() {
        logger.info("item \(index): \(item.totalBytes) bytes, \(item.representations.count) types")
    }
}
```

반환되는 내용에 대해 코드를 작성하기 전에 알아 두면 좋은 점이 두 가지 있습니다.

**항목에는 쓴 쪽이 요청한 것보다 많은 표현이 실립니다.** AppKit이 변환할 수 있는 타입을 추가하기 때문입니다. TextEdit에서 서식 있는 텍스트를 복사하면 `public.rtf`, `public.utf8-plain-text`, `public.utf16-external-plain-text`가 함께 나옵니다. 필요한 타입을 찾아 사용하고, 타입 집합이 같은지 비교하지 마세요.

**`totalBytes`는 복사한 것의 크기가 아니라 항목의 모든 표현의 합계입니다.** Finder에서 텍스트 파일 하나를 복사했을 때 약 850 KB로 측정되었습니다. 페이스트보드에 파일의 아이콘도 `com.apple.icns`로 실리기 때문입니다.

#### 특정 타입 읽기

`readData`는 그 타입을 가진 첫 번째 항목에서 한 타입의 바이트를 반환하며, 페이스트보드에 그 타입이 없으면 `nil`을 반환합니다. **타입이 없는 것은 에러가 아니라 일반적인 결과입니다.**

```swift
Task {
    let data = try await MacClipboardManager.shared.readData(
        utType: "public.utf8-plain-text",
        scope: scope
    )
    logger.info("bytes=\(data?.count ?? -1)")   // -1: 일반 텍스트 없음
}
```

Finder에서 복사한 파일에도 `public.utf8-plain-text`가 실리며, 그 바이트는 대개 파일의 전체 경로입니다. 읽은 내용은 사용자가 건넬 생각이 없었던 내용일 수 있다고 보고 다뤄 주세요. 샘플 앱은 크기만 표시합니다.

#### 스냅샷

`snapshot`은 각 항목의 타입과 변경 횟수를 보고합니다.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(scope: scope)
    logger.info("items=\(snapshot.itemTypes.count), changeCount=\(snapshot.changeCount)")
}
```

#### 타입 필터를 지정한 스냅샷

`matchingItemIndexes`는 지정한 타입 중 하나를 가진 항목을 나열합니다.

```swift
Task {
    let snapshot = try await MacClipboardManager.shared.snapshot(
        matchingTypes: ["public.utf8-plain-text"],
        scope: scope
    )
    logger.info("matching=\(snapshot.matchingItemIndexes.count) of \(snapshot.itemTypes.count)")
}
```

#### 빈 필터를 지정한 스냅샷(에러 1512)

빈 필터는 아무것도 일치하지 않으며, 호출하는 쪽에서는 빈 페이스트보드와 구별되지 않으므로 대신 거부됩니다. 필터를 걸지 않으려면 `nil`(기본값)을 넘겨 주세요.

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

동기입니다. 이 앱이 일반 페이스트보드를 읽는 것에 대한 사용자의 설정을 보고합니다. `.default`, `.ask`, `.alwaysAllow`, `.alwaysDeny` 중 하나이며, macOS 15.4 미만에서는 `.unavailable`입니다.

```swift
let behavior = try MacClipboardManager.shared.accessBehavior(scope: scope)
logger.info("behavior=\(behavior.rawValue, privacy: .public)")
```

테스트한 macOS 15 기기와 macOS 26 기기에서 값이 달랐으므로, 이 값만으로 읽기가 사용자에게 물을지 판단하지 마세요.

### 감지

감지에는 **macOS 15.4 이상**이 필요합니다. 그보다 낮은 버전에서는 아무것도 읽지 않고 `detectionUnavailable`(1513)을 throw합니다. 패턴은 `ClipboardDetectionPattern` 값으로, `.probableWebURL`, `.probableWebSearch`, `.number`, `.links`, `.phoneNumbers`, `.emailAddresses`, `.postalAddresses`, `.calendarEvents`, `.shipmentTrackingNumbers`, `.flightNumbers`, `.moneyAmounts`가 있습니다.

샘플 앱은 각 감지의 대상이 정해지도록 먼저 `See https://www.apple.com or write to support@example.com.`을 선택한 페이스트보드에 복사합니다.

#### 패턴 감지

내용을 읽지 않고, 내용에 어떤 패턴이 있는지 보고합니다. 샘플 앱은 화면을 떠날 때 아직 기다리는 감지가 취소되도록 `RequestBox`를 넘깁니다. 그 밖에는 결과가 같습니다.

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

#### 값 감지

일치한 값(`ClipboardDetectedValues`)을 반환합니다. **이 작업은 내용을 읽으며, macOS가 먼저 사용자에게 물을 수 있으므로** 사용자 조작에서 호출해 주세요. 거부되면 `detectionDenied`(1514)를 throw합니다.

```swift
Task {
    let values = try await MacClipboardManager.shared.detectValues(
        [.probableWebURL, .links, .emailAddresses],
        scope: scope
    )
    // 개수만: 값은 사용자의 콘텐츠입니다.
    logger.info("links=\(values.links.count), emails=\(values.emailAddresses.count)")
}
```

#### 메타데이터 감지

내용을 읽지 않고 macOS가 제공하는 메타데이터(`ClipboardDetectedMetadata`: `metadataTypes`와 `contentTypeIdentifier`)를 보고합니다. **설명할 수 없는 내용에 대해서는 실패하며, 일반 텍스트도 여기에 포함됩니다.** 이때 사용자에게 묻지 않습니다. 샘플 앱은 먼저 일반 텍스트를 복사하고 실패를 기대합니다.

```swift
Task {
    do {
        let metadata = try await MacClipboardManager.shared.detectMetadata(scope: scope)
        logger.info("types=\(metadata.metadataTypes.count)")
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 일반 텍스트: 1514 또는 1515
    }
}
```

macOS 15와 26에서 라이브러리가 측정한 결과는 일반 텍스트에 대해 `detectionDenied`(1514)였으며, 샘플 앱은 `detectionFailed`(1515)를 기대합니다. 둘 다 "메타데이터 없음"으로 다뤄 주세요. "보고할 것이 없음"과 "보고할 수 없었음"은 구별할 수 없습니다.

#### 패턴을 지정하지 않은 감지(에러 1503)

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.detectPatterns([], scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")   // 1503
    }
}
```

#### 감지 하나 취소(RequestBox)

각 감지에는 두 호출 방식 모두에 `requestBox:`를 받는 형태가 있습니다. `cancelLoad(_:)`는 그 박스의 감지를 끝냅니다. 감지가 아직 시작되지 않았더라도 완료는 바로 `cancelled`(1524)로 오며, 시스템의 응답은 나중에 와도 버려집니다. 감지가 이미 완료되었다면 아무 일도 일어나지 않습니다. 샘플 앱은 화면이 사라질 때 취소합니다.

```swift
// 메인 액터에서: MacClipboardManager.shared는 @MainActor이므로 매니저는 거기서 가져옵니다.
let manager = MacClipboardManager.shared

// 화면이 사라질 때. cancelLoad(_:)는 nonisolated이므로 어느 스레드에서든 호출할 수 있습니다.
// pendingDetection: 아직 기다리고 있을 수 있는 감지의 박스.
if let box = pendingDetection {
    manager.cancelLoad(box)
}
```

- 박스는 요청 하나의 것입니다. 이미 사용한 박스를 넘기면 `invalidConfiguration`(1523)으로 실패합니다.
- `detectValues`의 붙여넣기 확인에 대한 사용자의 응답을 기다리지 않으려면 취소를 사용합니다. `read`, `readData`, `snapshot`은 취소할 수 없습니다.
- `RequestBox`는 `Sendable`입니다. 어느 스레드에서든 읽을 수 있는 `isClosed`는 요청이 끝났거나 취소되면 `true`가 됩니다. 이때 완료는 아직 메인 스레드로 오는 중일 수 있습니다.

### 변경 감시

#### 감시 시작

동기입니다. 페이스트보드가 바뀔 때마다 `onEvent`가 스코프와 새 변경 횟수를 받아 메인 액터에서 실행됩니다. 다시 호출하면 실패하지 않고 이전 감시를 대체합니다.

```swift
try MacClipboardManager.shared.startObserving(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}
```

앱이 비활성인 동안에는 감시가 멈추고, 다시 활성화되면 따라잡습니다. 페이스트보드는 담았던 내용의 이력을 보관하지 않으므로, **백그라운드에 있는 동안 일어난 세 번의 변경은 이벤트 하나로 도착합니다.** 해석할 수 없는 스코프는 throw하며, 실행 중이던 감시는 그대로 둡니다.

#### 잘못된 간격(에러 1523)

간격은 0보다 크고 60초 이하여야 합니다.

```swift
do {
    try MacClipboardManager.shared.startObserving(scope: scope, interval: 0) { _ in }
} catch let error as ClipboardError {
    logger.error("errorCode=\(error.errorCode)")   // 1523
}
```

#### 감시 중지

멱등이며 throw하지 않습니다. 화면이 사라질 때 호출해 주세요. 매니저는 공유되므로, 호출하지 않으면 폴링이 계속됩니다.

```swift
MacClipboardManager.shared.stopObserving()
```

#### 여러 수신자(changes)

`startObserving`은 `MacClipboardManager.shared.changes`의 등록 하나를 관리합니다. `changes`는 필요한 만큼 등록을 받는 허브이며, 각 등록은 자신의 스코프와 간격을 가집니다. 한 스코프는 그 등록들 중 가장 짧은 간격으로 폴링됩니다. `stopObserving`은 `startObserving`의 등록만 제거합니다. 다른 등록은 계속 수신하며, 둘 다 사용하는 컴포넌트에는 변경이 두 번 도착합니다.

```swift
let observation = try MacClipboardManager.shared.changes.add(scope: scope) { event in
    logger.info("changeCount=\(event.changeCount)")
}

// 나중에
MacClipboardManager.shared.changes.remove(observation)
```

`add`는 `startObserving`과 같은 경우에 throw합니다(간격은 1523). 이미 제거한 감시를 제거해도 아무 일도 일어나지 않습니다.

#### 포그라운드 복귀 시 변경 확인

동기입니다. 이 앱이 마지막으로 확인한 뒤 페이스트보드가 바뀌었는지를 보고하며, 스코프에 대한 첫 호출에서는 `true`를 반환합니다.

```swift
let changed = try MacClipboardManager.shared.checkForegroundChange(scope: scope)
logger.info("changed=\(changed)")
```

**감시와 함께가 아니라 감시 대신 사용해 주세요.** 둘은 같은 표시를 움직이므로, 감시가 실행 중이면 이 함수는 거의 항상 `false`를 반환합니다. 폴링이 이미 변경을 감지해 보고했기 때문입니다. 이 함수는 변경 횟수만 비교하며, 앱이 포그라운드에 있는지는 보지 않습니다.

### 붙여넣기 컨트롤

`makePasteButton`은 시스템 붙여넣기 버튼을 `NSView`로 반환합니다. 동기입니다. 뷰를 만드는 것은 즉시 끝나는 팩토리 작업이며, 버튼을 누르면 시작되는 로드는 누를 때마다 한 번 `onPaste`로 항목과 실패를 함께 보고합니다. 이전에 누른 로드가 진행 중일 때 다시 누르면 새 누름이 이를 대체합니다. 이전 누름의 결과는 버려지고 새 누름만 보고합니다.

```swift
let button = try MacClipboardManager.shared.makePasteButton(
    acceptedTypes: ["public.utf8-plain-text", "public.png"],
    timeout: 5
) { result in
    logger.info("items=\(result.items.count), failures=\(result.failures.count), partial=\(result.isPartial)")
}
```

SwiftUI에서는 `NSViewRepresentable`로 호스팅하고, **한 번만** 만들어 주세요. 호출할 때마다 로더가 등록됩니다.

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

시스템 컨트롤의 동작에서 비롯되는 점은 다음과 같습니다.

- **`acceptedTypes`는 우선순위 순서입니다.** 항목이 제공할 수 있는 첫 번째 타입이 로드되므로, 같은 페이스트보드에서는 항상 같은 표현을 얻습니다.
- **버튼은 general 스코프 전용입니다.** 다른 호출이 어떤 스코프를 사용하든 시스템 페이스트보드에서 붙여넣습니다.
- **시스템은 `acceptedTypes`와 일치하는 것만 로더에 넘깁니다.** 받지 않는 타입의 항목은 전달되지 않습니다. [부분 붙여넣기 콘텐츠 복사](#부분-붙여넣기-콘텐츠-복사)의 내용을 붙여넣으면 부분 실패가 아니라 항목 하나를 받습니다.
- **버튼은 항상 활성 상태입니다.** iOS의 붙여넣기 컨트롤과 달리, 페이스트보드에 받는 타입이 있는지와 관계없습니다.
- **`timeout`은 로드 전체에 적용됩니다.** 시간이 지났을 때 아직 로드 중인 항목은 `pasteLoadTimedOut`(1522) 실패가 되고, 로드할 수 없는 항목은 `pasteLoadFailed`(1521)가 됩니다.
- **뷰는 메인 스레드에서 해제해 주세요.** 해제한 뒤에는 `onPaste`가 호출되지 않으며, 진행 중인 로드는 취소됩니다. 메인 스레드에서 결과를 전달하는 중에 다른 스레드에서 마지막 참조가 사라지면, 그 결과 하나는 그래도 도착할 수 있습니다.

#### 잘못된 타입 식별자(에러 1504)

형식이 올바르지 않거나 시스템이 선언하지 않은 타입 식별자는 버튼을 누를 때가 아니라 만들 때 거부됩니다. `copy`와 달리 버튼에는 선언된 타입이 필요하므로, 여기서는 `com.mycompany.myformat`이 거부됩니다.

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

### 지우기

`clear`는 페이스트보드를 비우고 **페이스트보드의 새 변경 횟수**를 반환합니다. 이는 `clearContents()`가 보고하는 값이며, 제거된 항목의 개수가 아닙니다.

```swift
Task {
    let changeCount = try await MacClipboardManager.shared.clear(scope: scope)
    logger.info("changeCount=\(changeCount)")
}
```

### 에러 처리

모든 작업은 `ClipboardError`를 throw합니다. `ClipboardError`는 `errorCode`와 `errorMessage`를 담으며 `LocalizedError`입니다. 메시지가 아니라 케이스나 코드로 분기해 주세요.

```swift
Task {
    do {
        _ = try await MacClipboardManager.shared.copy(content, scope: scope)
    } catch let error as ClipboardError {
        logger.error("errorCode=\(error.errorCode)")
    }
}
```

| 코드 | 케이스 | 발생 조건 |
|---|---|---|
| 1501 | `emptyContent` | 항목 없이 `copy` 또는 `append`를 호출했습니다 |
| 1502 | `emptyRepresentations(itemIndex:)` | 표현이 없는 항목이 있습니다 |
| 1503 | `emptyDetectionPatterns` | 빈 패턴 집합으로 감지했습니다 |
| 1504 | `invalidTypeIdentifier` | 형식이 올바르지 않은 타입 식별자. 붙여넣기 버튼에서는 시스템이 선언하지 않은 타입 식별자도 해당됩니다 |
| 1505 | `invalidPasteboardName` | 비어 있거나 사용할 수 없는 페이스트보드 이름 |
| 1506 | `contentTooLarge(bytes:limit:)` | 내용이 크기 상한을 넘었습니다 |
| 1507 | `pasteboardUnavailable(name:)` | 이름 있는 페이스트보드 또는 고유 페이스트보드를 해석할 수 없었습니다 |
| 1508 | `cannotReleaseStandardPasteboard(name:)` | 일반 페이스트보드나 다른 표준 페이스트보드에 `removePasteboard`를 호출했습니다 |
| 1509 | `writeRejected` | 페이스트보드가 쓰기를 거부했습니다 |
| 1510 | `appendRejected` | 소유권이 유효한데도 페이스트보드가 추가를 거부했습니다 |
| 1511 | `ownershipLost(expected:actual:)` | 복사한 뒤 다른 무언가가 페이스트보드에 썼습니다 |
| 1512 | `emptyTypeFilter` | 빈 필터로 `snapshot`을 호출했습니다 |
| 1513 | `detectionUnavailable(minimumOS:)` | macOS 15.4 미만에서 감지했습니다 |
| 1514 | `detectionDenied` | 감지 중에 시스템이 앱의 읽기를 허용하지 않았습니다(아래 참조) |
| 1515 | `detectionFailed` | 그 밖의 이유로 감지에 실패했습니다 |
| 1521 | `pasteLoadFailed` | 붙여넣기 버튼을 누른 뒤 항목을 로드할 수 없었습니다 |
| 1522 | `pasteLoadTimedOut(seconds:)` | 붙여넣기 로드가 `timeout`을 넘었습니다 |
| 1523 | `invalidConfiguration` | 0~60초 범위를 벗어난 감시 간격, 잘못된 `ClipboardLimits`, 두 번 사용한 `RequestBox` |
| 1524 | `cancelled` | `cancelLoad(_:)`로 취소한 감지 |
| 1599 | `unknown` | 그 밖의 경우 |

#### 1514와 1515에 대하여

1514는 사용자가 `detectValues`의 확인을 거부했을 때 오며, `detectMetadata`가 내용(예: 일반 텍스트)을 설명할 수 없을 때도 아무 확인 없이 옵니다. **1514만으로 분기하지 마세요.** 1514와 1515는 똑같이 "내용을 감지할 수 없었음"으로 다뤄 주세요.

#### 일반적인 사용에서는 발생하지 않는 에러 코드

1506, 1507, 1509, 1510은 API가 보고할 수는 있지만 애플리케이션이 의도적으로 일으키기는 어려운 상황을 나타냅니다. 각각에 분기가 필요해서가 아니라, 받은 코드를 찾아볼 수 있도록 실어 두었습니다.

### C ABI

- C, 그리고 C 함수를 호출할 수 있는 언어(C#, Dart, Rust 등)에서 같은 클립보드를 사용하기 위한 API입니다. Swift 앱은 대신 `MacClipboardManager`를 직접 호출합니다. C ABI는 기본 상한을 가진 `MacClipboardManager.shared`를 호출합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있으며 메인 스레드를 **기다리지 않습니다**. 페이스트보드는 메인 스레드에서 사용되므로 모든 작업은 비동기(`_async`)입니다. 함수는 인수를 확인하고 요청을 메인 큐에 넣은 뒤 반환합니다. `NTK_CLIPBOARD_ERROR_NONE`은 수락되었다는 뜻이며, 그 뒤 콜백이 **메인 스레드에서 정확히 한 번** 호출됩니다. 변경 리스너(`ntk_clipboard_add_change_listener_async`)는 다릅니다. 그 `done`은 한 번 호출되어 등록이 시작되었는지를 알리고, 그 뒤 `callback`은 리스너가 제거될 때까지 0개 이상의 변경 이벤트를 받으며, `release`는 `ntk_clipboard_listener_remove` 뒤에만 호출됩니다. 그때까지 `user_data`를 유지해 주세요. `ntk_clipboard_cancel_detection`, `ntk_clipboard_listener_remove`, 읽기용 함수, `_free` 함수는 호출한 스레드에서 실행됩니다.
- 메인 스레드에서 호출하면 콜백은 함수가 반환된 뒤에 호출됩니다. 다른 스레드에서 호출하면 함수가 반환되기 전, 즉 요청 ID 같은 출력이 보이기 전에 호출될 수 있습니다. 결과를 대응시킬 때는 `user_data`를 사용하세요.
- 그 밖의 반환 값은 거부되었다는 뜻입니다. 콜백은 호출되지 않으며, `release`(`NULL`이 아닌 경우)는 이미 호출한 스레드에서 호출된 상태입니다. `NULL` 콜백은 거부됩니다. 수락된 호출에서는 `release`가 콜백 뒤에 메인 스레드에서 한 번 호출되며, `user_data`는 거기서 해제합니다.
- 입력(문자열, 배열, 구조체와 그 안의 포인터)은 호출하는 동안에만 유효하면 됩니다. 라이브러리는 필요한 것을 함수가 반환되기 전에 복사합니다.
- 콜백이 받는 핸들(`ntk_clipboard_read_result`, `ntk_clipboard_snapshot`, `ntk_clipboard_change`, `ntk_string`, `ntk_bytes`)은 받는 쪽의 것이며, 각각 대응하는 `_free`로 해제합니다. 에러가 `NTK_CLIPBOARD_ERROR_NONE`이 아니면 `NULL`입니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다. `_free(NULL)`은 아무것도 하지 않으며, 읽기용 함수에 `NULL`을 넘기면 `NULL`, 0 또는 -1을 반환합니다.
- 문자열은 NUL로 끝나는 UTF-8이며, 엄격한 UTF-8이 아닌 텍스트는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다. 반환되는 텍스트에서는 U+0000이 U+FFFD가 됩니다. 불리언은 정수입니다(0이 아니면 참). 구조체는 0으로 채우고 `struct_size`를 설정한 뒤 필요한 필드를 설정합니다. 모든 필드의 기본값은 0이며, 예약 필드는 0으로 두어야 합니다. 2.0.0의 크기보다 작거나 4096보다 큰 `struct_size`는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며, 이 버전이 모르는 부분에 0이 아닌 바이트가 있으면 `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`입니다.
- 모든 콜백의 `system_code`와 `ntk_last_system_code()`는 macOS에서 항상 0입니다.
- 콜백은 메인 스레드에서 실행됩니다. 메인 스레드를 오래 블록하지 말고, 콜백에서 예외(C++, Objective-C, C#)가 밖으로 나가지 않게 하세요. 열거형은 늘어날 수 있으므로 `default` 분기를 작성해 주세요.
- 일반 페이스트보드를 읽으면 Swift API와 마찬가지로 macOS가 사용자에게 물을 수 있습니다(macOS 15.4 이상. [개인정보 보호: macOS가 묻는 것](#개인정보-보호-macos가-묻는-것) 참조). macOS가 묻는 동안에도 메인 스레드는 계속 동작합니다. 거부된 읽기는 에러가 아니라 빈 내용으로 읽히며, 거부된 `ntk_clipboard_detect_values_async`는 `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED`입니다.
- C ABI에 없는 것: 붙여넣기 버튼, 사용자 지정 상한, `startObserving`/`stopObserving`입니다(`changes.add`와 마찬가지로 변경 리스너는 각각 독립된 등록입니다). 에러는 Swift 케이스의 연관 값이 없는 값입니다.

#### 빌드

두 xcframework를 모두 앱 타깃에 추가하고 둘 다 "Embed & Sign"으로 설정합니다. `MacLibraryCApi.framework`는 `MacLibrary.framework`에 의존하며, 둘은 같은 버전의 한 쌍입니다. 앱 자체에는 Swift 코드가 필요하지 않습니다. 최소 배포 타깃은 macOS 15.0입니다. 절차는 [지원 플랫폼: macOS](index.ko.md#지원-플랫폼-macos-arm64-x86_64)를, 모든 기능에 공통인 사항은 [C ABI](index.ko.md#c-abi-2)를 참조해 주세요. 완료는 메인 큐를 통해 오므로, AppKit 앱처럼 앱의 메인 스레드가 런 루프를 돌리고 있어야 합니다.

`<MacLibraryCApi/NativeToolkitC/Clipboard.h>`를 포함합니다. 이 헤더가 `Common.h`를 포함합니다. 대신 `<NativeToolkitC/Clipboard.h>`를 포함하려면 `dist/1.15.0/mac/include`를 헤더 검색 경로에 추가합니다. 바인딩 생성 도구(ClangSharp, bindgen, ffigen)를 위해 같은 헤더가 그곳에 있습니다. 모듈을 활성화한 Objective-C에서는 `@import MacLibraryCApi;`라고 쓸 수 있습니다. 헤더는 C99이고 ASCII로만 작성되어 있으며, `<stddef.h>`와 `<stdint.h>`만 포함합니다. 클립보드에는 초기화 함수가 없습니다. 아래 예제에서는 `#include` 줄을 생략합니다.

```c
/* 라이브러리와 헤더는 같은 버전이어야 합니다. */
uint32_t version = ntk_version();   /* (MAJOR << 16) | (MINOR << 8) | PATCH: 2.0.0이면 0x020000 */
if (version != NTK_VERSION) {
    /* 임베드된 프레임워크가 이 헤더가 설명하는 것이 아닙니다. */
}

/* macOS에서는 모든 콜백의 system_code와 마찬가지로 항상 0입니다. */
uint32_t system_code = ntk_last_system_code();
(void)system_code;
```

`Common.h`는 Windows C ABI가 반환하는 리스트 핸들 `ntk_string_list`도 선언합니다(`Common.h`는 모든 OS에서 같습니다). 2.0.0의 macOS 함수 중 이를 반환하는 것은 없습니다. 여러 OS에서 공유하는 코드는 같은 방법으로 이를 읽습니다.

```c
/* 문자열 목록을 읽고 해제합니다(2.0.0에서는 이를 반환하는 macOS 함수가 없습니다). */
static void read_string_list(ntk_string_list* list)
{
    size_t count = ntk_string_list_count(list);           /* NULL이면 0 */
    for (size_t i = 0; i < count; i++) {
        size_t length = 0;
        const char* text = ntk_string_list_at(list, i, &length);
        (void)text; (void)length;
    }
    ntk_string_list_free(list);                           /* NULL이면 아무것도 하지 않음 */
}
```

#### 페이스트보드

스코프에 `NULL`을 넘기면 일반 페이스트보드이며, 0으로 채운 `ntk_clipboard_scope`도 마찬가지입니다. 이름 있는 페이스트보드와 고유 페이스트보드는 종류와 이름을 지정한 `ntk_clipboard_scope`입니다. `GENERAL`은 이름을 받지 않습니다. 이름을 지정하면 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다.

`ntk_clipboard_create_pasteboard_async`는 `ntk_clipboard_create_request`를 받습니다. 이름과 함께 `NAMED`를 지정하거나, 이름 없이 `UNIQUE`를 지정합니다(이름은 시스템이 만듭니다). 콜백은 이후 호출의 스코프에 넣을 종류와 이름을 받습니다. `NULL`이나 빈 이름은 바로 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다(Swift API는 빈 이름을 1505로 보고합니다). Swift와 마찬가지로 이름 있는 페이스트보드와 고유 페이스트보드는 앱보다 오래 남으므로, 다 쓰면 삭제해 주세요.

```c
static void NTK_CALL on_pasteboard_created(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                           ntk_clipboard_scope_kind kind, ntk_string* name)
{
    /* 메인 스레드에서. error가 NONE이 아니면 name은 NULL입니다. */
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* text = ntk_string_data(name);   /* ntk_clipboard_scope에 넣을 이름 */
        size_t length = ntk_string_size(name);      /* 바이트 단위, 종료 문자 제외 */
        /* 나중에 필요하면 복사해 두세요. ntk_string_free까지 유효합니다. */
        (void)kind; (void)text; (void)length;
    }
    ntk_string_free(name);                          /* NULL이면 아무것도 하지 않음 */
}

static void NTK_CALL on_pasteboard_removed(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 일반 페이스트보드이면 CANNOT_REMOVE_GENERAL입니다. */
}

static void NTK_CALL release_request(void* user_data)
{
    /* 한 번: 메인 스레드에서 콜백 뒤에, 또는 거부된 호출이 반환되기 전에 호출한 스레드에서.
       여기서 user_data를 해제합니다. */
}

/* 이름 있는 페이스트보드: 만들거나, 이미 있으면 엽니다. */
ntk_clipboard_create_request request;
memset(&request, 0, sizeof(request));
request.struct_size = (uint32_t)sizeof(request);
request.kind = NTK_CLIPBOARD_SCOPE_NAMED;
request.name = "nt-sample";
ntk_clipboard_error error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL,
                                                                  &release_request);

/* 고유 페이스트보드: name은 NULL로 두며, 콜백이 시스템이 만든 이름을 받습니다. */
request.kind = NTK_CLIPBOARD_SCOPE_UNIQUE;
request.name = NULL;
error = ntk_clipboard_create_pasteboard_async(&request, &on_pasteboard_created, NULL, &release_request);

/* 이후의 호출은 scope로 페이스트보드를 지정합니다. */
ntk_clipboard_scope scope;
memset(&scope, 0, sizeof(scope));
scope.struct_size = (uint32_t)sizeof(scope);
scope.kind = NTK_CLIPBOARD_SCOPE_NAMED;   /* 또는 UNIQUE와 콜백이 준 이름 */
scope.name = "nt-sample";

/* 제거에는 scope가 필요하며, NULL은 받지 않습니다. */
error = ntk_clipboard_remove_pasteboard_async(&scope, &on_pasteboard_removed, NULL, &release_request);

/* 일반 페이스트보드는 제거할 수 없습니다. 콜백은 CANNOT_REMOVE_GENERAL을 받습니다. */
ntk_clipboard_scope general;
memset(&general, 0, sizeof(general));
general.struct_size = (uint32_t)sizeof(general);
general.kind = NTK_CLIPBOARD_SCOPE_GENERAL;
error = ntk_clipboard_remove_pasteboard_async(&general, &on_pasteboard_removed, NULL, NULL);
```

#### 복사하기

`ntk_clipboard_write_content`는 `ClipboardContent`의 C 형태입니다. 항목(`ntk_clipboard_item`)을 담고, 각 항목은 표현(`ntk_clipboard_representation`: 타입과 그 바이트)을 담습니다. 한 배열의 요소는 같은 `struct_size`를 가집니다. 항목이 0개이면 `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT`, 표현이 0개인 항목은 `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS`, 한 항목에 같은 타입이 두 번 있으면 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며, 모두 바로 반환됩니다. 타입의 형식이 올바른지와 내용이 상한에 들어가는지는 콜백으로 옵니다.

복사의 콜백은 쓰기 후의 페이스트보드 변경 횟수를 받습니다(실패하면 -1). 나중에 추가할 때를 위해 보관해 두세요.

```c
static void NTK_CALL on_copied(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* 메인 스레드에서. INVALID_TYPE, CONTENT_TOO_LARGE, UNAVAILABLE, WRITE_REJECTED는 여기로 옵니다. */
}

static void set_representation(ntk_clipboard_representation* representation, const char* type,
                               const uint8_t* data, size_t size)
{
    memset(representation, 0, sizeof(*representation));
    representation->struct_size = (uint32_t)sizeof(*representation);
    representation->type = type;
    representation->data = data;      /* size가 0이면 NULL이어도 됨 */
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

/* png, png_size: PNG 이미지의 바이트. */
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

/* 일반 페이스트보드에 텍스트(scope NULL). NULL 옵션: 이 Mac에서만. release는 NULL이어도 됩니다. */
const char* text = "Copied from MacLibraryExample.";
ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_representation(&representation, "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_item(&item, &representation, 1);
set_content(&content, &item, 1);
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* URL은 public.url 아래의 바이트입니다. */
const char* url = "https://www.apple.com";
set_representation(&representation, "public.url", (const uint8_t*)url, strlen(url));
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 항목 두 개. */
ntk_clipboard_representation first;
ntk_clipboard_representation second;
set_representation(&first, "public.utf8-plain-text", (const uint8_t*)"first", 5);
set_representation(&second, "public.utf8-plain-text", (const uint8_t*)"second", 6);
ntk_clipboard_item items[2];
set_item(&items[0], &first, 1);
set_item(&items[1], &second, 1);
set_content(&content, items, 2);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 같은 텍스트의 두 가지 표현을 가진 항목 하나. */
const char* rtf = "{\\rtf1\\ansi Copied from MacLibraryExample.}";
ntk_clipboard_representation both[2];
set_representation(&both[0], "public.utf8-plain-text", (const uint8_t*)text, strlen(text));
set_representation(&both[1], "public.rtf", (const uint8_t*)rtf, strlen(rtf));
set_item(&item, both, 2);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);

/* 콜백 없이 즉시 거부됩니다. 항목이 0개이면 EMPTY_CONTENT, 표현이 0개인 항목은 EMPTY_ITEMS입니다. */
set_content(&content, &item, 0);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
set_item(&item, both, 0);
set_content(&content, &item, 1);
error = ntk_clipboard_copy_async(&content, NULL, NULL, &on_copied, NULL, NULL);
```

#### 복사 옵션, 추가, 지우기

`ntk_clipboard_write_options`는 `ClipboardCopyOptions`의 C 형태입니다. `NULL` 또는 0으로 채운 구조체가 기본값이며, 이 Mac에만 머뭅니다. 0이 기본값을 유지하도록 필드 이름은 `not_local_only`입니다.

`ntk_clipboard_append_async`는 `ntk_clipboard_ownership`을 받습니다. 복사에 넘긴 스코프(일반 페이스트보드는 `NULL`)와 그 콜백이 받은 변경 횟수입니다. 그 복사 뒤에 다른 무언가가 페이스트보드에 썼다면 콜백은 `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST`를 받고 아무것도 쓰이지 않습니다. 추가는 옵션을 받지 않습니다.

```c
static void NTK_CALL on_written(void* user_data, ntk_clipboard_error error, uint32_t system_code, int64_t change_count)
{
    /* change_count: 복사나 추가 뒤에는 다음 추가에 쓸 값, 지우기 뒤에는 페이스트보드의
       새 변경 횟수(제거된 항목의 수가 아닙니다). 실패하면 -1. */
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

/* scope로의 복사의 콜백이 받은 변경 횟수로 호출합니다. */
static void append_text(const ntk_clipboard_scope* scope, int64_t change_count)
{
    ntk_clipboard_representation representation;
    ntk_clipboard_item item;
    ntk_clipboard_write_content content;
    set_text(&representation, &item, &content, "appended");

    ntk_clipboard_ownership ownership;
    memset(&ownership, 0, sizeof(ownership));
    ownership.struct_size = (uint32_t)sizeof(ownership);
    ownership.scope = scope;                  /* NULL: 일반 페이스트보드 */
    ownership.change_count = change_count;
    /* 복사 뒤에 다른 무언가가 썼으면 콜백에서 OWNERSHIP_LOST입니다. */
    (void)ntk_clipboard_append_async(&content, &ownership, &on_written, NULL, NULL);
}

ntk_clipboard_representation representation;
ntk_clipboard_item item;
ntk_clipboard_write_content content;
set_text(&representation, &item, &content, "Copied from MacLibraryExample.");

/* 유니버설 클립보드를 통해 사용자의 다른 기기에 콘텐츠를 제공합니다. */
ntk_clipboard_write_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.not_local_only = 1;
ntk_clipboard_error error = ntk_clipboard_copy_async(&content, &options, NULL, &on_written, NULL, NULL);

/* 모든 항목을 제거합니다. 페이스트보드 자체는 남습니다. */
error = ntk_clipboard_clear_async(NULL, &on_written, NULL, NULL);
```

#### 읽어 오기

`ntk_clipboard_read_async`는 모든 항목을 그 모든 타입과 바이트와 함께 읽습니다. `ntk_clipboard_read_data_async`는 그 타입을 가진 첫 번째 항목에서 한 타입의 바이트를 읽으며, 그 타입을 가진 항목이 없으면 `NTK_CLIPBOARD_ERROR_NONE`과 함께 `NULL`을 줍니다. `ntk_clipboard_get_snapshot_async`는 페이로드를 가져오지 않고, 각 항목의 타입과 지정한 타입 중 하나를 준수하는 타입을 가진 항목을 줍니다(`public.text`는 `public.utf8-plain-text`와 일치합니다). 모두 취소할 수 없습니다. 사용자가 붙여넣기를 거부하면 두 읽기는 에러 없이 빈 페이스트보드를 읽습니다([개인정보 보호: macOS가 묻는 것](#개인정보-보호-macos가-묻는-것) 참조).

타입 이름은 읽기용 함수가 주는 그대로 옵니다. 페이스트보드가 가진 이름에 있는 U+0000은 U+FFFD가 되며, 그 결과 두 이름이 같아지면 둘 다 나열됩니다. 나열된 이름으로 `ntk_clipboard_read_result_data`를 호출하면 그 이름 자체를 가진 타입의 데이터를, 없으면 페이스트보드가 가진 이름을 정렬한 순서에서 그중 첫 번째 타입의 데이터를 찾습니다. 이름 자체에 U+0000이 있는 타입은 C 문자열로 나타낼 수 없으므로 `ntk_clipboard_read_data_async`로 이름을 지정해 읽을 수 없습니다. `ntk_clipboard_read_async`로 읽어 주세요.

```c
static void NTK_CALL on_read(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                             ntk_clipboard_read_result* result)
{
    if (error != NTK_CLIPBOARD_ERROR_NONE) {
        return;                                    /* result는 NULL */
    }
    int64_t change_count = ntk_clipboard_read_result_change_count(result);
    size_t item_count = ntk_clipboard_read_result_item_count(result);   /* 0: 비어 있음. 오류가 아닙니다 */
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
    /* 그 타입의 항목이 없으면 data는 NULL입니다. */
    if (error == NTK_CLIPBOARD_ERROR_NONE && data != NULL) {
        const uint8_t* bytes = ntk_bytes_data(data);   /* 핸들이면 0바이트라도 NULL이 아님 */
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
    /* 타입 필터가 없으면 모든 항목이 일치하므로, 개수는 항목의 수입니다. */
    size_t matching_count = ntk_clipboard_snapshot_matching_count(snapshot);
    size_t i;
    for (i = 0; i < matching_count; ++i) {
        int64_t matching_item = ntk_clipboard_snapshot_matching_at(snapshot, i);   /* 범위를 벗어나면 -1 */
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
    case NTK_CLIPBOARD_ACCESS_UNAVAILABLE:   /* macOS 15.4 미만 */
        break;
    default:
        break;                               /* 이후 버전의 값 */
    }
}

ntk_clipboard_error error = ntk_clipboard_read_async(NULL, &on_read, NULL, NULL);
error = ntk_clipboard_read_data_async("public.utf8-plain-text", NULL, &on_read_data, NULL, NULL);

/* 타입 없음: NULL과 0. NULL이 아닌 배열에 개수 0은 INVALID_PARAMETER입니다. */
error = ntk_clipboard_get_snapshot_async(NULL, 0, NULL, &on_snapshot, NULL, NULL);
const char* const matching_types[1] = {"public.utf8-plain-text"};
error = ntk_clipboard_get_snapshot_async(matching_types, 1, NULL, &on_snapshot, NULL, NULL);

/* 일반 페이스트보드 읽기에 대한 사용자의 설정. 이것만으로 판단하지 마세요. */
error = ntk_clipboard_get_access_behavior_async(NULL, &on_access_behavior, NULL, NULL);
```

#### 감지하기

패턴은 `NTK_CLIPBOARD_PATTERN_*`의 비트 집합이며, 이름과 비트는 iOS와 같습니다. 0은 `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS`, 알 수 없는 비트는 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`이며, 둘 다 바로 반환됩니다. macOS 15.4 미만에서는 콜백이 `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED`를 받습니다.

각 감지 함수는 반환하기 전에 `out_request_id`(`NULL`이어도 됩니다)에 요청 ID를 씁니다. 그 ID로 어느 스레드에서든 `ntk_clipboard_cancel_detection`을 호출하면 콜백이 바로 `NTK_CLIPBOARD_ERROR_CANCELED`로 오며, 시스템의 응답은 나중에 와도 버려집니다. 알 수 없는 ID나 콜백이 이미 온 ID는 `NTK_CLIPBOARD_ERROR_NONE`을 반환하고 아무것도 하지 않습니다.

`ntk_clipboard_detect_values_async`는 내용을 읽으며, macOS가 먼저 사용자에게 물을 수 있습니다. 거부되면 `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED`입니다. `ntk_clipboard_detect_metadata_async`는 내용을 읽지 않고 묻지도 않지만, 일반 텍스트처럼 설명할 수 없는 내용에 대해서는 실패합니다(`READ_NOT_ALLOWED` 또는 `DETECTION_FAILED`. 둘 다 "메타데이터 없음"으로 다뤄 주세요).

값은 UTF-8 JSON 객체로 옵니다. 1.x의 Unity 브리지가 주던 것과 같습니다. 이 형태는 ABI의 일부입니다. 요청하거나 찾은 패턴과 관계없이 아래의 모든 키가 항상 있으며 키는 정렬되어 있습니다. 이후 버전에서 키가 추가될 수는 있지만 이 키들은 바뀌지 않습니다. 배열 안의 모든 객체에는 일치한 텍스트인 `matchedString`도 있습니다. 다른 반환 텍스트와 마찬가지로 문자열 안의 U+0000은 U+FFFD가 됩니다.

| 키 | 타입 | 찾지 못한 경우 |
|---|---|---|
| `patterns` | 문자열 배열: `ClipboardDetectionPattern`의 `rawValue`(`"links"`, `"emailAddresses"` 등)를 정렬한 것 | `[]` |
| `probableWebURL`, `probableWebSearch` | 문자열 | `null` |
| `number` | 숫자. 유한하지 않은 값은 `null` | `null` |
| `links` | 객체 `{"matchedString", "url"}`의 배열 | `[]` |
| `phoneNumbers` | 객체 `{"label", "matchedString", "phoneNumber"}`의 배열. `label`은 문자열 또는 `null` | `[]` |
| `emailAddresses` | 객체 `{"emailAddress", "label", "matchedString"}`의 배열. `label`은 문자열 또는 `null` | `[]` |
| `postalAddresses` | 객체 `{"city", "country", "matchedString", "postalCode", "state", "street"}`의 배열. `matchedString` 외에는 각각 문자열 또는 `null` | `[]` |
| `calendarEvents` | 객체의 배열: `"startDate"`와 `"endDate"`(`"2027-03-03T10:00:00Z"`와 같은 UTC의 ISO 8601, 또는 `null`), `"startTimeZoneIdentifier"`와 `"endTimeZoneIdentifier"`(시간대 식별자 또는 `null`), `"isAllDay"`(`true` 또는 `false`), `"matchedString"` | `[]` |
| `flightNumbers` | 객체 `{"airline", "flightNumber", "matchedString"}`의 배열 | `[]` |
| `moneyAmounts` | 객체 `{"amount", "currencyCode", "matchedString"}`의 배열. `amount`는 숫자이며, 유한하지 않으면 `null` | `[]` |
| `shipmentTrackingNumbers` | 객체 `{"carrier", "matchedString", "trackingNumber"}`의 배열 | `[]` |

```c
static void NTK_CALL on_patterns(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_patterns patterns)
{
    if (error == NTK_CLIPBOARD_ERROR_CANCELED) {
        return;                     /* ntk_clipboard_cancel_detection: 정상적인 결과 */
    }
    if (error == NTK_CLIPBOARD_ERROR_NONE && (patterns & NTK_CLIPBOARD_PATTERN_LINK) != 0) {
        /* 페이스트보드에 링크가 있습니다. */
    }
}

static void NTK_CALL on_values(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                               uint32_t system_code, ntk_string* values_json)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE) {
        const char* json = ntk_string_data(values_json);   /* JSON 라이브러리로 해석합니다 */
        (void)json;
    } else if (error == NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED) {
        /* 사용자가 붙여넣기를 거부했습니다. */
    }
    ntk_string_free(values_json);
}

static void NTK_CALL on_metadata(void* user_data, uint64_t request_id, ntk_clipboard_error error,
                                 uint32_t system_code, ntk_clipboard_metadata_types types, ntk_string* content_type)
{
    if (error == NTK_CLIPBOARD_ERROR_NONE && (types & NTK_CLIPBOARD_METADATA_CONTENT_TYPE) != 0) {
        const char* type = ntk_string_data(content_type);   /* UTI(Uniform Type Identifier) */
        (void)type;
    }
    /* 일반 텍스트이면 READ_NOT_ALLOWED 또는 DETECTION_FAILED: 메타데이터 없음. */
    ntk_string_free(content_type);                          /* CONTENT_TYPE이 없으면 NULL */
}

ntk_clipboard_patterns patterns = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_LINK |
                                  NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS;
ntk_clipboard_patterns all = NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_URL | NTK_CLIPBOARD_PATTERN_PROBABLE_WEB_SEARCH |
                             NTK_CLIPBOARD_PATTERN_NUMBER | NTK_CLIPBOARD_PATTERN_LINK |
                             NTK_CLIPBOARD_PATTERN_EMAIL_ADDRESS | NTK_CLIPBOARD_PATTERN_PHONE_NUMBER |
                             NTK_CLIPBOARD_PATTERN_POSTAL_ADDRESS | NTK_CLIPBOARD_PATTERN_CALENDAR_EVENT |
                             NTK_CLIPBOARD_PATTERN_FLIGHT_NUMBER | NTK_CLIPBOARD_PATTERN_MONEY_AMOUNT |
                             NTK_CLIPBOARD_PATTERN_SHIPMENT_TRACKING_NUMBER;

/* 콘텐츠를 읽지 않음: 확인 창 없음. */
uint64_t request_id = 0;
ntk_clipboard_error error = ntk_clipboard_detect_patterns_async(patterns, NULL, &on_patterns, NULL, NULL,
                                                                &request_id);

/* 콘텐츠를 읽습니다: macOS가 사용자에게 물을 수 있습니다. 응답 대기를 멈추려면 취소합니다. */
uint64_t values_request = 0;
error = ntk_clipboard_detect_values_async(all, NULL, &on_values, NULL, NULL, &values_request);
/* 어느 스레드에서든, 언제든. */
error = ntk_clipboard_cancel_detection(values_request);

/* NULL out_request_id: 감지를 취소할 수 없습니다. */
error = ntk_clipboard_detect_metadata_async(NULL, &on_metadata, NULL, NULL, NULL);
```

#### 변경 이벤트

`ntk_clipboard_add_change_listener_async`는 페이스트보드 하나의 감시를 시작하며, `changes.add`의 C 형태입니다. 각 리스너는 자신의 스코프와 간격을 가진 독립된 등록이며, 한 스코프는 그 리스너들 중 가장 짧은 간격으로 폴링됩니다. 간격 0은 기본값(0.5초)입니다. 음수, NaN, 60을 넘는 값은 `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER`입니다. Swift API와 마찬가지로 앱이 비활성인 동안에는 폴링이 멈추고, 그동안 일어난 변경은 앱이 돌아왔을 때 이벤트 하나로 도착합니다.

수락된 호출은 리스너를 `out_listener`에 쓰고, 나중에 첫 이벤트보다 먼저 메인 스레드에서 `done`을 한 번 호출합니다.

| `done`이 받는 값 | 그 뒤 |
|---|---|
| `NTK_CLIPBOARD_ERROR_NONE` | 리스너를 제거할 때까지 이벤트가 옵니다. `release`는 제거한 뒤에 옵니다 |
| `NTK_CLIPBOARD_ERROR_UNAVAILABLE`(스코프를 해석할 수 없음) 등의 에러 | 이벤트는 오지 않습니다. `release`는 `done` 뒤에 옵니다 |
| `NTK_CLIPBOARD_ERROR_CANCELED`(감시가 시작되기 전에 제거됨) | 이벤트는 오지 않습니다. `release`는 `done` 뒤에 옵니다 |

`NULL`이 아닌 `out_listener`마다 `ntk_clipboard_listener_remove`를 한 번 호출해 주세요. `done`이 실패를 보고한 뒤에도 마찬가지입니다. 메인 스레드에서 제거하면 리스너는 더 이상 이벤트를 받지 않습니다. 다른 스레드에서 제거하면 `release`가 실행될 때까지 이벤트가 올 수 있으므로, `user_data`는 `release`에서 해제해 주세요.

`ntk_clipboard_check_foreground_change_async`는 변경 횟수를 같은 스코프의 마지막 확인(자신의 확인이든 변경 리스너의 확인이든)과 비교합니다(포그라운드 여부는 보지 않습니다). **macOS에서는 스코프의 첫 확인이 1을 줍니다**(iOS는 0을 줍니다). 리스너와 함께가 아니라 리스너 대신 사용해 주세요.

```c
static void NTK_CALL on_clipboard_changed(void* user_data, ntk_clipboard_change* change)
{
    /* 메인 스레드에서. change는 받는 쪽이 소유합니다. */
    ntk_clipboard_scope_kind kind = ntk_clipboard_change_scope_kind(change);   /* NULL이면 -1 */
    const char* name = ntk_clipboard_change_scope_name(change, NULL);           /* 일반 페이스트보드이면 NULL */
    int64_t change_count = ntk_clipboard_change_count(change);
    (void)kind; (void)name; (void)change_count;
    ntk_clipboard_change_free(change);
}

static void NTK_CALL on_listening(void* user_data, ntk_clipboard_error error, uint32_t system_code)
{
    /* 첫 번째 이벤트 전에 한 번: 감시가 시작되었으면 NONE입니다. */
}

static void NTK_CALL release_listener_state(void* user_data)
{
    /* 메인 스레드에서 한 번, 또는 호출이 거부되었으면 호출한 스레드에서. 여기서 user_data를 해제합니다. */
}

static void NTK_CALL on_foreground_change(void* user_data, ntk_clipboard_error error, uint32_t system_code,
                                          int32_t changed)
{
    /* 변경 횟수가 마지막 확인과 다르면(그리고 첫 번째 확인이면) changed는 1입니다. */
}

void* state = NULL;   /* user_data로 돌려받는 자신의 상태 */
ntk_clipboard_listener* listener = NULL;
ntk_clipboard_error error = ntk_clipboard_add_change_listener_async(NULL, 0.0, &on_clipboard_changed,
                                                                    &on_listening, state,
                                                                    &release_listener_state, &listener);

/* 나중에, 호출이 써 준 리스너마다 한 번. NULL은 아무것도 하지 않으며, 이 뒤로 핸들은 무효입니다. */
ntk_clipboard_listener_remove(listener);
listener = NULL;

/* 리스너가 없으면: 앱이 포그라운드로 돌아올 때. */
error = ntk_clipboard_check_foreground_change_async(NULL, &on_foreground_change, NULL, NULL);
```

#### 에러 값

`ntk_clipboard_error`는 읽기용 함수, `_free` 함수, `ntk_clipboard_listener_remove`를 제외한 위의 모든 함수의 반환 값이며, 모든 콜백의 `error`입니다. 반환 값은 호출이 수락되었는지를, 콜백은 수락된 작업이 어떻게 끝났는지를 나타냅니다. 값은 늘어날 수 있으므로 `default` 분기를 작성해 주세요.

| 값 | 이름 | 위치 | 조건 | Swift `errorCode` |
|---|---|---|---|---|
| 0 | `NTK_CLIPBOARD_ERROR_NONE` | 둘 다 | 수락됨 / 성공 | - |
| 1 | `NTK_CLIPBOARD_ERROR_INVALID_PARAMETER` | 반환 값 | `NULL` 콜백 또는 필수 인수, 잘못된 UTF-8, 2.0.0의 크기보다 작거나 4096보다 큰 `struct_size`, 0이 아닌 예약 필드, 범위를 벗어난 스코프 종류나 패턴 비트, `GENERAL`에 지정한 이름, `NAMED`나 `UNIQUE`에 지정한 `NULL` 또는 빈 이름(생성할 때는 `UNIQUE`에 지정한 이름), 한 항목에 두 번 있는 같은 타입, 개수가 0인 `NULL`이 아닌 타입 배열, 0 미만이거나 60을 넘거나 NaN인 간격 | 1512, 1523(여기서 먼저 검사합니다) |
| 3 | `NTK_CLIPBOARD_ERROR_NOT_SUPPORTED` | 둘 다 | 반환 값: 이 버전이 모르는 구조체 부분에 0이 아닌 바이트가 있습니다. 콜백: macOS 15.4 미만에서 감지했습니다 | 1513 |
| 4 | `NTK_CLIPBOARD_ERROR_UNKNOWN` | 콜백 | 분류되지 않은 실패 | 1599 |
| 6 | `NTK_CLIPBOARD_ERROR_EMPTY_CONTENT` | 반환 값 | `item_count`가 0 | 1501 |
| 7 | `NTK_CLIPBOARD_ERROR_EMPTY_ITEMS` | 반환 값 | 어떤 항목의 `representation_count`가 0 | 1502 |
| 9 | `NTK_CLIPBOARD_ERROR_UNAVAILABLE` | 콜백 | 이름 있는 페이스트보드 또는 고유 페이스트보드를 해석할 수 없습니다 | 1507 |
| 10 | `NTK_CLIPBOARD_ERROR_READ_NOT_ALLOWED` | 콜백 | `ntk_clipboard_detect_values_async`에서 사용자가 붙여넣기를 거부했습니다. `ntk_clipboard_detect_metadata_async`가 설명할 수 없는 내용인 경우 | 1514 |
| 12 | `NTK_CLIPBOARD_ERROR_EMPTY_PATTERNS` | 반환 값 | `patterns`가 0 | 1503 |
| 13 | `NTK_CLIPBOARD_ERROR_INVALID_TYPE` | 콜백 | 형식이 올바르지 않은 타입 식별자 | 1504 |
| 14 | `NTK_CLIPBOARD_ERROR_INVALID_NAME` | 콜백 | 라이브러리가 사용할 수 없는 페이스트보드 이름 | 1505 |
| 18 | `NTK_CLIPBOARD_ERROR_CONTENT_TOO_LARGE` | 콜백 | 100 MiB를 넘는 표현, 또는 200 MiB를 넘는 내용 | 1506 |
| 22 | `NTK_CLIPBOARD_ERROR_CANNOT_REMOVE_GENERAL` | 콜백 | 일반 페이스트보드나 다른 표준 페이스트보드를 삭제하려 했습니다 | 1508 |
| 27 | `NTK_CLIPBOARD_ERROR_CANCELED` | 콜백 | `ntk_clipboard_cancel_detection`. `done`에서는 감시가 시작되기 전에 제거된 리스너 | 1524(`cancelled`. C 이름은 L이 하나입니다) |
| 29 | `NTK_CLIPBOARD_ERROR_DETECTION_FAILED` | 콜백 | 그 밖의 이유로 감지에 실패했습니다 | 1515 |
| 30 | `NTK_CLIPBOARD_ERROR_WRITE_REJECTED` | 콜백 | 페이스트보드가 쓰기 또는 추가를 거부했습니다 | 1509, 1510 |
| 31 | `NTK_CLIPBOARD_ERROR_OWNERSHIP_LOST` | 콜백 | 소유권의 변경 횟수가 나온 쓰기 뒤에 다른 무언가가 페이스트보드에 썼습니다 | 1511 |

macOS에서 반환되지 않는 값: 2(`NOT_INITIALIZED`), 5(`OUT_OF_MEMORY`), 8, 11, 15, 16, 17, 19, 20, 21, 23, 25, 26이며, 다른 OS에서 사용합니다. 24(`LOAD_FAILED`)와 28(`TIMED_OUT`)은 붙여넣기 버튼만 보고하는 1521과 1522의 C 이름이므로, 이것들도 C ABI에서는 오지 않습니다. 이름이 같은 값은 모든 OS에서 번호가 같습니다.

#### Swift API와의 대응

| Swift API | C ABI |
|---|---|
| `MacClipboardManager.shared` | 없음. 함수는 전역이며 `shared`를 사용합니다 |
| `PasteboardScope` | `ntk_clipboard_scope`(`NULL`은 `.general`) |
| `createPasteboard` / `removePasteboard` | `ntk_clipboard_create_request`를 넘기는 `ntk_clipboard_create_pasteboard_async`(종류와 이름이 돌아오며, 이름은 `ntk_string`) / `ntk_clipboard_remove_pasteboard_async` |
| `copy` / `append` / `clear` | `ntk_clipboard_copy_async` / `_append_async` / `_clear_async`(콜백이 변경 횟수를 받습니다) |
| `ClipboardContent`, `ClipboardItemData` | `ntk_clipboard_write_content`, `ntk_clipboard_item`, `ntk_clipboard_representation` |
| `ClipboardCopyOptions` | `ntk_clipboard_write_options`(`not_local_only`) |
| `PasteboardOwnership` | `ntk_clipboard_ownership`(스코프와 변경 횟수) |
| `read`와 `ClipboardReadResult` | `ntk_clipboard_read_async`와 `ntk_clipboard_read_result_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_data` / `_free` |
| `readData` | `ntk_clipboard_read_data_async`와 `ntk_bytes_data` / `ntk_bytes_size` / `ntk_bytes_free` |
| `snapshot`과 `ClipboardSnapshot` | `ntk_clipboard_get_snapshot_async`와 `ntk_clipboard_snapshot_change_count` / `_item_count` / `_item_type_count` / `_item_type_at` / `_matching_count` / `_matching_at` / `_free` |
| `accessBehavior` | `ntk_clipboard_get_access_behavior_async` |
| `detectPatterns(_:scope:requestBox:)` | `NTK_CLIPBOARD_PATTERN_*` 비트를 넘기는 `ntk_clipboard_detect_patterns_async` |
| `detectValues(_:scope:requestBox:)`와 `ClipboardDetectedValues` | `ntk_clipboard_detect_values_async`와 JSON 객체 |
| `detectMetadata(scope:requestBox:)`와 `ClipboardDetectedMetadata` | `ntk_clipboard_detect_metadata_async`(`NTK_CLIPBOARD_METADATA_*` 비트와 콘텐츠 타입) |
| `RequestBox` / `cancelLoad(_:)` | `out_request_id`에 쓰인 요청 ID / `ntk_clipboard_cancel_detection` |
| `changes.add` / `changes.remove`와 `ClipboardChangeEvent` | `ntk_clipboard_add_change_listener_async` / `ntk_clipboard_listener_remove`와 `ntk_clipboard_change_scope_kind` / `_scope_name` / `ntk_clipboard_change_count` / `ntk_clipboard_change_free` |
| `startObserving` / `stopObserving` | 없음. 변경 리스너를 사용합니다 |
| `checkForegroundChange` | `ntk_clipboard_check_foreground_change_async` |
| `makePasteButton` | 없음 |
| `MacClipboardManager(limits:)` | 없음. `shared`의 기본값을 사용합니다 |
| `ClipboardError.errorCode` | `ntk_clipboard_error`(위의 표) |

---

## Windows

Win32 클립보드와 WinRT 클립보드 히스토리입니다. Windows 11 이상이 필요합니다. Windows 라이브러리는 하나의 구현을 두 가지 공개 API로 제공하며, 샘플 앱은 C++ API를 사용합니다.

| API | 이름 | 헤더 | NuGet 패키지 |
|---|---|---|---|
| C++ API | `NativeToolkit::Clipboard` | `<NativeToolkit/Clipboard.h>` | `NativeToolkit` |
| C ABI | `ntk_clipboard_*` | `<NativeToolkitC/Clipboard.h>` | `NativeToolkit.CApi` |

- 범위: 텍스트, HTML, 파일, 이미지, 사용자 정의 형식의 복사와 붙여넣기, 여러 형식 동시 쓰기, 내용 검사, 변경 감시, 지연 렌더링, 클립보드 히스토리입니다.

이 절의 스크린샷은 `WindowsLibraryExample`의 것입니다. 샘플의 클립보드 화면은 아래 절과 같은 순서로 작업을 배치하고 있습니다.

<p align="center">
    <img src="images/windows/clipboard/Example_WindowsClipboardManager.png" alt="Example_WindowsClipboardManager" width="800" />
</p>

---

### 설정

```cpp
#include <NativeToolkit/Clipboard.h>

namespace Clipboard = NativeToolkit::Clipboard;
```

#### 소유자 STA 스레드

`Clipboard::Session::Create`를 호출한 스레드가 세션의 소유자가 되며, 두 가지 의무를 집니다.

1. 세션이 살아 있는 동안 메시지 루프를 계속 돌려야 합니다. 런타임에 확인할 수 없으므로 오류가 아니라 호출하는 쪽과의 약속입니다.
2. 이미 STA(단일 스레드 아파트먼트)여야 합니다(`CoInitializeEx`에 `COINIT_APARTMENTTHREADED`, 또는 `winrt::init_apartment(winrt::apartment_type::single_threaded)`). 이쪽은 **확인합니다**. MTA이거나 초기화되지 않은 스레드에서는 `ErrorCode::WrongApartment`가 되고 세션은 만들어지지 않습니다.

아파트먼트의 초기화와 해제는 툴킷이 하지 않습니다. 호스트의 몫입니다.

클립보드는 프로세스마다 하나이므로 두 번째 `Create`는 실패합니다. 소유 스레드에서는 `ErrorCode::NotSupported`, 다른 스레드에서는 `ErrorCode::WrongThread`입니다.

프로세스 전체 상태를 다루는 작업은 소유 스레드 전용이며, 다른 스레드에서는 `ErrorCode::WrongThread`가 됩니다: `SetHistoryHandlers`, `Close`, `ReserveDeferred`, `RecoverDeferredState`입니다. 모든 핸들러는 소유 스레드에서 호출됩니다.

핸들러 안에서 세션을 파기하지 마시고, `Close`와 `SetHistoryHandlers`도 호출하지 마세요. 세션에 건네는 핸들러가 세션을 캡처하는 것도 순환이 되므로 피해 주세요.

#### 동기와 비동기 작업

| 형식 | 결과 | 대상 |
|---|---|---|
| 동기 | 반환 전에 `Clipboard::Result<T>` | 복사, 붙여넣기, 검사 전부 |
| 비동기 요청 | `Clipboard::Result<RequestId>`. 핸들러는 정확히 한 번 | 히스토리 작업 5가지 |

접수된 요청은 `RequestId`를 반환하고, 그 핸들러는 소유 스레드에서 정확히 한 번 호출됩니다. 접수되지 않으면 실패가 반환되고 핸들러는 호출되지 않습니다.

값에는 타입이 있습니다. 읽기는 `std::wstring`이나 `std::vector<std::byte>`를 그대로 반환하므로 크기를 묻는 호출도, 버퍼 관리도 없습니다.

#### 쓰기 옵션

모든 복사 작업은 `Clipboard::WriteOptions`를 받습니다. Windows가 내용을 어디까지 퍼뜨려도 되는지를 지정합니다. 두 항목 모두 기본값은 허용입니다.

| 항목 | 효과 |
|---|---|
| 아무것도 설정하지 않음 | 제한하지 않습니다 |
| `excludeFromHistory` | 클립보드 히스토리(Win+V)에 남기지 않습니다 |
| `excludeFromRoaming` | 다른 기기로 동기화하지 않습니다 |
| 둘 다 | C ABI가 SENSITIVE라고 부르는 상태입니다 |

이 옵션은 히스토리와 동기화에만 영향을 줍니다. 어느 옵션으로 쓴 내용이든 Ctrl+V로는 평소대로 붙여넣어집니다. 마커 설정은 최선 노력이 아닙니다. 실패하면 쓰기 전체가 되돌려집니다.

---

### 초기화 / 라이프사이클

#### 세션 생성

```cpp
#include <optional>

// 이동 전용이며, 생성한 화면보다 오래 삽니다.
std::optional<Clipboard::Session> g_session;

void OnClipboardChanged()
{
    // 이 세션이 아닌 다른 쪽이 클립보드에 썼습니다.
    // 소유 스레드에서 호출되며, 원인이 된 호출 안에서는 호출되지 않습니다.
}

Clipboard::SessionOptions options;
// 비워 두면 리스너 등록 자체를 하지 않습니다.
options.onClipboardChanged = &OnClipboardChanged;

auto created = Clipboard::Session::Create(options);
if (created.has_value())
{
    g_session.emplace(std::move(created).value());
}
else
{
    // WrongApartment: 호출한 스레드가 초기화된 STA가 아닙니다.
    const Clipboard::ErrorCode code = created.error().code;
}
```

#### 히스토리 이벤트 핸들러

소유 스레드 전용입니다. 기본 생성한 `HistoryHandlers`를 전달하면 모든 등록이 해제됩니다. `onHistoryChanged`는 항목이 추가될 때 호출되며, 삭제나 전체 지우기에서는 호출되지 않습니다.

```cpp
Clipboard::HistoryHandlers handlers;
handlers.onHistoryChanged = &OnHistoryChanged;                  // void()
handlers.onHistoryEnabledChanged = &OnHistoryEnabledChanged;    // void(bool)
handlers.onRoamingEnabledChanged = &OnRoamingEnabledChanged;    // void(bool)

const auto result = g_session->SetHistoryHandlers(std::move(handlers));
// 실패하면 이전 핸들러가 그대로 남습니다.
```

#### 종료 처리

소유 스레드 전용입니다. 닫는 일은 호출하는 쪽의 책임입니다. `Close`는 끝내지 못한 이유를 반환하므로, 받은 쪽에서 다시 시도해 주세요. `WrongThread` 이외의 실패에서는 세션이 열린 채로 남으며, 이후 시도에서 해소될 수 있습니다. 소유 스레드의 메시지 루프에서(예: 매 프레임) 성공할 때까지 `Close`를 호출해 주세요.

처리 중인 요청은 취소되고, 그 완료는 `Close` 안에서 전달됩니다. 취소된 기록 요청이 시작한 처리는 취소로 멈추지 않습니다. 그 WinRT 처리가 끝날 때까지 `Close`는 `Busy`를 반환하며, 처리는 소유 스레드가 메시지를 처리하는 동안에만 끝납니다. 메시지를 처리하지 않고 다시 시도만 하면 계속 `Busy`입니다.

```cpp
const auto closed = g_session->Close();
if (closed.has_value())
{
    g_session.reset();
}
else
{
    // 아직 닫히지 않았습니다: Busy(기록 요청의 WinRT 처리나 다른 스레드의
    // 읽기·쓰기가 남아 있음), Canceled, PartialState, MonitorRegisterFailed.
    // 메시지 처리를 계속하고 Close를 다시 호출합니다.
}
```

닫기에 성공하지 못한 채 파기하면 세션은 **포기**됩니다. 윈도우, 리스너, 처리 중인 요청이 프로세스 종료까지 남고, 이후 `Create`는 계속 실패하며 되돌릴 방법이 없습니다.

#### 파기 가능 여부 확인

두 번의 `Close` 사이에서, 시작된 종료 처리에 기다릴 것이 남아 있지 않은지를 알려 줍니다. 아직 닫기 시작하지 않은 열린 세션은 false, 닫힌 세션은 true를 반환합니다. 따라서 처음 `Close`를 호출할지 판단하는 데에는 쓸 수 없습니다.

```cpp
const bool canClose = !g_session.has_value() || g_session->CanClose();
```

---

### 복사

#### 일반 텍스트 복사

```cpp
const auto result = g_session->CopyText(L"Hello from native-toolkit", Clipboard::WriteOptions{});
```

#### 빈 문자열 복사

빈 문자열은 올바른 값이며 오류가 아닙니다.

```cpp
const auto result = g_session->CopyText(L"", Clipboard::WriteOptions{});
```

#### HTML 복사

CF_HTML 헤더는 라이브러리 안에서 만듭니다. 두 번째 인수는 함께 쓰는 일반 텍스트 대체본입니다.

```cpp
const auto result = g_session->CopyHtml(
    L"<b>Hello</b> from native-toolkit",   // HTML 조각
    L"Hello from native-toolkit",          // 일반 텍스트 대체본
    Clipboard::WriteOptions{});
```

#### 파일 복사

각 경로는 전체 경로이며, 목록을 비울 수 없습니다.

```cpp
const std::vector<std::wstring> paths{ firstFilePath, secondFilePath };
const auto result = g_session->CopyFiles(paths, Clipboard::WriteOptions{});
```

#### 이미지 복사

바이트열은 패킹된 DIB(`BITMAPINFOHEADER`, 있다면 컬러 테이블, 픽셀)입니다. 헤더는 라이브러리가 검사합니다.

```cpp
const std::vector<std::byte> dib = BuildSampleDib();  // 8x8, 32bpp, BI_RGB
const auto result = g_session->CopyDib(dib, Clipboard::WriteOptions{});
```

#### 사용자 정의 형식 복사

표준 형식 이름이 아니면 Windows에 등록됩니다.

```cpp
const std::vector<std::byte> blob = ToBytes("native-toolkit-sample-payload");
const auto result = g_session->CopyCustom(L"NativeToolkitSample", blob, Clipboard::WriteOptions{});
```

#### 여러 형식 동시 복사

한 번의 쓰기로 여러 형식을 배치합니다. 한 항목은 텍스트, HTML, 바이트열 중 하나이며 섞이지 않습니다. 배치 순서는 받는 앱이 보는 정보이므로 가장 풍부한 형식을 앞에 둡니다.

```cpp
const std::vector<Clipboard::FormatPayload> items{
    Clipboard::HtmlPayload{ L"HTML Format", L"<b>Hello</b> from native-toolkit" },
    Clipboard::TextPayload{ L"CF_UNICODETEXT", L"Hello from native-toolkit" },
    Clipboard::BytesPayload{ L"CF_DIB", BuildSampleDib() },
};
const auto result = g_session->CopyMultiple(items, Clipboard::WriteOptions{});
```

형식 이름이 중복되거나 형식에 맞지 않는 값을 담은 항목이 있으면 `ErrorCode::InvalidParameter`가 되고 아무것도 쓰이지 않습니다.

---

### 쓰기 옵션

```cpp
// 두 가지 제외를 동시에 지정합니다. C ABI가 SENSITIVE라고 부르는 상태입니다.
const Clipboard::WriteOptions sensitive{ true, true };
const auto result = g_session->CopyText(L"Sensitive sample value", sensitive);

// 하나씩 지정할 수도 있습니다.
const Clipboard::WriteOptions excludeHistory{ true, false };
const Clipboard::WriteOptions excludeRoaming{ false, true };
```

---

### 붙여넣기

#### 일반 텍스트 붙여넣기

```cpp
const auto text = g_session->PasteText();
if (text.has_value())
{
    const std::wstring& value = text.value();
}
else if (text.error().code == Clipboard::ErrorCode::FormatUnavailable)
{
    // 클립보드에 텍스트가 없습니다.
}
```

#### HTML 붙여넣기

CF_HTML 헤더를 제거한 조각을 반환합니다.

```cpp
const auto html = g_session->PasteHtml();
```

#### 파일 붙여넣기

```cpp
const auto files = g_session->PasteFiles();
if (files.has_value())
{
    for (const std::wstring& path : files.value())
    {
        // 받은 파일 한 건입니다.
    }
}
```

#### 이미지 붙여넣기

클립보드에 있는 패킹된 DIB를 그대로 반환합니다.

```cpp
const auto pasted = g_session->PasteDib();
if (pasted.has_value())
{
    const std::vector<std::byte>& dib = pasted.value();
}
```

#### 사용자 정의 형식 붙여넣기

```cpp
const auto pasted = g_session->PasteCustom(L"NativeToolkitSample");
```

---

### 검사 / 지우기

#### 형식 존재 여부

```cpp
const auto present = g_session->HasFormat(L"CF_UNICODETEXT");
const bool yes = present.has_value() && present.value();
```

#### 형식 목록 가져오기

지금 클립보드에 있는 형식을 이름으로 반환합니다.

```cpp
const auto formats = g_session->GetFormats();
```

#### 우선 형식 가져오기

Windows가 가장 먼저 건네줄 형식입니다. 빈 문자열은 후보가 없다는 뜻입니다.

```cpp
const auto name = g_session->GetPreferredFormat();
```

#### 클립보드 지우기

```cpp
const auto result = g_session->Clear();
```

---

### 지연 렌더링

바이트열을 준비하지 않은 채 형식만 제시하고, 다른 앱이 붙여넣을 때 비로소 제공자에게 요청합니다.

#### 형식 예약

소유 스레드 전용입니다. 제공자는 소유 스레드에서, 데이터를 모으는 메시지 안에서 호출됩니다. 그래서 세 가지 제약이 있습니다. 클립보드 작업을 전혀 호출할 수 없고, 블로킹해서는 안 되며, 세션을 캡처해서도 안 됩니다.

```cpp
Clipboard::Result<std::vector<std::byte>> RenderDeferredFormat(std::wstring_view formatName)
{
    const auto it = g_deferredPayloads.find(std::wstring(formatName));
    if (it == g_deferredPayloads.end())
    {
        return NativeToolkit::Unexpected{ Clipboard::Error{ Clipboard::ErrorCode::FormatUnavailable } };
    }
    return it->second;   // 형식을 제시한 시점에 확정한 바이트열입니다.
}

const std::vector<std::wstring> formats{ L"HTML Format", L"CF_UNICODETEXT" };
const auto result = g_session->ReserveDeferred(formats, &RenderDeferredFormat);
```

실패를 반환하거나 예외를 던지면 그 형식은 빈 값으로 전달됩니다. 그 시점에 상대 앱은 붙여넣는 중이어서 보고할 상대가 없기 때문입니다. 둘 다 로그에는 남습니다.

#### 부분 상태 복구

소유 스레드 전용입니다. `ErrorCode::PartialState` 이후에 반쯤 배치된 예약을 정리합니다.

```cpp
const auto result = g_session->RecoverDeferredState();
```

---

### 히스토리

히스토리 작업 5가지는 비동기입니다. `RequestId`를 반환하고 핸들러를 소유 스레드에서 정확히 한 번 호출합니다. `ErrorCode::HistoryDisabled`는 Windows 설정에서 히스토리가 꺼져 있다는 뜻입니다.

#### 히스토리 사용 가능 여부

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

#### 히스토리 목록 가져오기

```cpp
const auto accepted = g_session->GetHistory(
    [](Clipboard::RequestId id, Clipboard::Result<std::vector<Clipboard::HistoryItem>> result)
    {
        if (!result.has_value()) return;
        for (const Clipboard::HistoryItem& item : result.value())
        {
            const std::wstring& id = item.id;                    // 복원, 삭제에 사용합니다
            const std::optional<std::wstring>& text = item.text;  // 텍스트가 없는 항목에서는 비어 있습니다
            const std::vector<std::wstring>& types = item.contentTypes;
            const int64_t ticks = item.timestampTicks;
        }
    });
```

#### 히스토리 항목 복원

항목을 클립보드에 되돌립니다. id는 `GetHistory`에서 얻은 값입니다.

완료가 성공이라는 것은 셸이 요청을 받아들였다는 뜻이며, 클립보드가 그 항목이 되었음을 보장하지는 않습니다. 대체할 대상의 내용이 `excludeFromHistory`(`sensitive`가 이를 포함합니다)로 쓰여 있었다면 Windows는 성공을 반환한 채 클립보드를 바꾸지 않으며, 거절했음을 알리는 상태도 반환하지 않습니다. 확실히 해야 한다면 클립보드를 다시 읽거나, 호출 전후로 `GetClipboardSequenceNumber`를 비교해 주세요.

```cpp
const auto accepted = g_session->RestoreHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### 히스토리 항목 삭제

`ErrorCode::ItemDeleted`는 그 항목이 이미 없다는 뜻입니다.

```cpp
const auto accepted = g_session->DeleteHistoryItem(itemId,
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### 고정되지 않은 히스토리 지우기

사용자가 고정하지 않은 항목을 모두 삭제합니다.

```cpp
const auto accepted = g_session->ClearUnpinnedHistory(
    [](Clipboard::RequestId id, Clipboard::Result<void> result) { /* ... */ });
```

#### 요청 취소

완료되지 않은 요청을 취소합니다. 핸들러는 `ErrorCode::Canceled`로 한 번 호출됩니다.

```cpp
if (accepted.has_value())
{
    const auto result = g_session->CancelRequest(accepted.value());
}
```

---

### 에러 처리

동기 작업은 반환된 `Result`로, 비동기 요청은 핸들러가 받는 `Result`로 보고합니다. `Clipboard::Error`는 구분과 OS의 원래 값인 `systemCode`를 가집니다.

```cpp
const auto result = g_session->CopyText(text, Clipboard::WriteOptions{});
if (!result.has_value())
{
    const Clipboard::ErrorCode code = result.error().code;
    const uint32_t systemCode = result.error().systemCode;
}
```

`Clipboard::ErrorCode`(`NativeToolkit::ClipboardError`)입니다. 같은 숫자가 C ABI의 `NTK_CLIPBOARD_ERROR_*`입니다.

| 코드 | 이름 | 발생하는 경우 |
|---|---|---|
| 0 | `None` | 성공 |
| 1 | `InvalidParameter` | 잘못된 인수, 빈 파일 목록, 여러 형식 항목의 중복 또는 불일치, `CF_BITMAP` |
| 2 | `NotInitialized` | `Create` 전 또는 `Close` 후에 사용했습니다 |
| 3 | `Busy` | 클립보드를 열지 못했거나 `Close` 작업이 아직 남아 있습니다(기록 요청의 WinRT 처리나 다른 스레드의 읽기·쓰기) |
| 4 | `Empty` | 형식은 있지만 데이터가 비어 있습니다 |
| 5 | `FormatUnavailable` | 요청한 형식이 클립보드에 없습니다 |
| 6 | `InvalidData` | 구조 검사에 실패했습니다(잘못된 DIB 등) |
| 7 | `BufferTooSmall` | 예약된 값으로 반환되지 않습니다. 1.x C ABI에서 호출자의 버퍼가 작았을 때의 값입니다 |
| 8 | `OutOfMemory` | 할당에 실패했습니다 |
| 9 | `AccessDenied` | 시스템이 작업을 거부했습니다 |
| 10 | `HistoryDisabled` | Windows 설정에서 클립보드 히스토리가 꺼져 있습니다 |
| 11 | `ItemDeleted` | 해당 히스토리 항목이 이미 없습니다 |
| 12 | `MonitorRegisterFailed` | 리스너나 이벤트 토큰을 등록 또는 해제하지 못했습니다 |
| 13 | `PartialState` | 배치에 실패했고 롤백도 실패했습니다. `RecoverDeferredState`를 호출해 주세요 |
| 14 | `WrongThread` | 소유 스레드 전용 작업을 다른 스레드에서 호출했습니다 |
| 15 | `Canceled` | 취소되었거나 `Close`로 정리되었습니다 |
| 16 | `NotSupported` | Windows에 대응하는 기능이 없거나 두 번째 세션입니다 |
| 17 | `NotForeground` | 이 프로세스가 포그라운드가 아닙니다. 콜백으로 보고됩니다 |
| 18 | `WrongApartment` | 호출한 스레드가 STA가 아닙니다 |
| 19 | `Unknown` | 그 밖의 경우 |

### C ABI

- C에서, 그리고 C DLL을 호출할 수 있는 언어에서 같은 클립보드를 사용하기 위한 API입니다.
- 세션은 핸들입니다. 메시지 루프를 도는 STA 스레드에서 `ntk_clipboard_session_create`를 호출하고, 같은 스레드에서 `ntk_clipboard_session_close`를 호출한 뒤 `ntk_clipboard_session_free`합니다.
- `ntk_clipboard_reserve_deferred`는 `user_data`와 `release`를 받습니다. `release`는 호출 결과와 무관하게 반드시 한 번 호출되며, 바인딩이 할당한 것을 여기서 해제합니다. 세션 옵션과 히스토리 핸들러는 `user_data`만 가지며 세션과 같은 기간 동안 유지됩니다.
- 읽기는 핸들로 반환됩니다. `ntk_string`, `ntk_bytes`, `ntk_string_list`가 있으며 각각 대응하는 `_free`로 해제합니다. 핸들에서 꺼낸 포인터는 그 핸들을 해제할 때까지 유효합니다.
- 쓰기 플래그는 `NTK_CLIPBOARD_WRITE_DEFAULT`, `_EXCLUDE_HISTORY`, `_EXCLUDE_ROAMING`, `_SENSITIVE`(두 가지 제외)입니다.

#### 세션, 리스너, 종료

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static void NTK_CALL on_clipboard_changed(void* user_data)
{
    /* 소유 스레드에서 호출되며, 원인이 된 호출 안에서는 호출되지 않습니다.
       이 세션이 직접 한 쓰기는 통지되지 않습니다. */
    (void)user_data;
}

static void NTK_CALL on_history_changed(void* user_data)         { (void)user_data; }
static void NTK_CALL on_history_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }
static void NTK_CALL on_roaming_enabled(void* user_data, int32_t enabled) { (void)user_data; (void)enabled; }

/* 호출하는 스레드는 STA여야 하고 메시지 루프를 돌려야 합니다. */
ntk_clipboard_session_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_clipboard_changed = &on_clipboard_changed;   /* NULL이면 리스너 없음 */
options.user_data = NULL;

ntk_clipboard_session* session = NULL;
ntk_clipboard_error error = ntk_clipboard_session_create(&options, &session);
if (error != NTK_CLIPBOARD_ERROR_NONE) {
    return;   /* STA가 아닌 스레드라면 WRONG_APARTMENT입니다 */
}

/* 히스토리 이벤트입니다. 소유 스레드 전용이며, 0으로 채운 구조체를 전달하면
   세 가지 등록이 모두 해제됩니다. */
ntk_clipboard_history_handlers handlers;
memset(&handlers, 0, sizeof(handlers));
handlers.struct_size = (uint32_t)sizeof(handlers);
handlers.on_history_changed = &on_history_changed;
handlers.on_history_enabled_changed = &on_history_enabled;
handlers.on_roaming_enabled_changed = &on_roaming_enabled;
handlers.user_data = NULL;
error = ntk_clipboard_set_history_handlers(session, &handlers);

/* 닫는 일은 호출하는 쪽의 책임이며 실패할 수 있습니다. 소유 스레드의
   메시지 루프에서(예: 매 프레임) 성공할 때까지 close를 호출합니다.
   WRONG_THREAD 이외의 실패에서는 열린 채로 남으며, 나중에 해소될 수 있습니다. */
error = ntk_clipboard_session_close(session);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_session_free(session);
    session = NULL;
} else if (error != NTK_CLIPBOARD_ERROR_WRONG_THREAD) {
    /* 아직 닫히지 않았습니다(기록 요청의 WinRT 처리나 다른 스레드의
       읽기·쓰기가 남아 있으면 BUSY). 메시지를 처리한 뒤 close를 다시 호출합니다.
       can_close는 기다릴 것이 남아 있는지 알려 줍니다. */
    int32_t nothing_left = ntk_clipboard_session_can_close(session);
    (void)nothing_left;
}
```

#### 쓰기

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* 텍스트입니다. 빈 문자열도 올바른 값입니다. */
ntk_clipboard_error error =
    ntk_clipboard_copy_text(session, "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* SENSITIVE: 히스토리에 남기지 않고 다른 기기로도 동기화하지 않습니다. */
error = ntk_clipboard_copy_text(session, "Sensitive sample value", NTK_CLIPBOARD_WRITE_SENSITIVE);

/* HTML입니다. CF_HTML 헤더는 라이브러리 안에서 만듭니다. 두 번째 문자열은
   함께 쓰는 일반 텍스트 대체본입니다. */
error = ntk_clipboard_copy_html(session, "<b>Hello</b> from native-toolkit",
                                "Hello from native-toolkit", NTK_CLIPBOARD_WRITE_DEFAULT);

/* 파일입니다. 각 경로는 전체 경로이며 목록을 비울 수 없습니다. */
const char* paths[2];
paths[0] = "C:\\temp\\native-toolkit-1.txt";
paths[1] = "C:\\temp\\native-toolkit-2.txt";
error = ntk_clipboard_copy_files(session, paths, 2, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 이미지입니다. 패킹된 DIB이며 헤더는 검사합니다. */
error = ntk_clipboard_copy_dib(session, dib_bytes, dib_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 사용자 정의 형식입니다. 표준 이름이 아니면 Windows에 등록됩니다. */
error = ntk_clipboard_copy_custom(session, "NativeToolkitSample",
                                  payload_bytes, payload_size, NTK_CLIPBOARD_WRITE_DEFAULT);

/* 한 번의 쓰기로 여러 형식을 배치합니다. 목록을 만든 뒤 복사합니다.
   배치 순서는 받는 앱이 보므로 가장 풍부한 형식을 앞에 둡니다. */
ntk_clipboard_items* items = NULL;
if (ntk_clipboard_items_create(&items) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_clipboard_items_add_html(items, "HTML Format", "<b>Hello</b> from native-toolkit");
    ntk_clipboard_items_add_text(items, "CF_UNICODETEXT", "Hello from native-toolkit");
    ntk_clipboard_items_add_bytes(items, "CF_DIB", dib_bytes, dib_size);
    error = ntk_clipboard_copy_multiple(session, items, NTK_CLIPBOARD_WRITE_DEFAULT);
    ntk_clipboard_items_free(items);
}

/* 클립보드를 비웁니다. */
error = ntk_clipboard_clear(session);
```

#### 읽기와 검사

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

/* 텍스트와 HTML은 ntk_string으로 반환됩니다. */
ntk_string* text = NULL;
ntk_clipboard_error error = ntk_clipboard_paste_text(session, &text);
if (error == NTK_CLIPBOARD_ERROR_NONE) {
    const char* utf8 = ntk_string_data(text);   /* ntk_string_free 전까지 유효 */
    size_t size = ntk_string_size(text);
    (void)utf8; (void)size;
    ntk_string_free(text);
} else if (error == NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE) {
    /* 클립보드에 텍스트가 없습니다. */
}

ntk_string* html = NULL;
if (ntk_clipboard_paste_html(session, &html) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_free(html);   /* CF_HTML 헤더를 제거한 조각입니다 */
}

/* 파일은 목록으로 반환됩니다. */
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

/* 이미지와 사용자 정의 형식은 바이트열로 반환됩니다. */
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

/* 클립보드 내용 검사입니다. 특정 형식의 유무, 형식 목록, 우선 형식. */
int32_t present = 0;
error = ntk_clipboard_has_format(session, "CF_UNICODETEXT", &present);

ntk_string_list* formats = NULL;
if (ntk_clipboard_get_formats(session, &formats) == NTK_CLIPBOARD_ERROR_NONE) {
    ntk_string_list_free(formats);
}

ntk_string* preferred = NULL;
if (ntk_clipboard_get_preferred_format(session, &preferred) == NTK_CLIPBOARD_ERROR_NONE) {
    /* 빈 문자열은 후보가 없다는 뜻입니다. */
    ntk_string_free(preferred);
}
```

#### 지연 렌더링

소유 스레드 전용입니다. 제공자는 소유 스레드에서, 데이터를 모으는 메시지 안에서 호출됩니다. 클립보드 함수를 전혀 호출할 수 없고 블로킹해서도 안 되며, 바이트열은 `ntk_clipboard_render_target_set`으로 한 번만 전달합니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Clipboard.h>

static ntk_clipboard_error NTK_CALL render(void* user_data, const char* format_name,
                                           ntk_clipboard_render_target* target)
{
    const uint8_t* bytes = NULL;
    size_t size = 0;
    if (!lookup_payload(user_data, format_name, &bytes, &size)) {
        return NTK_CLIPBOARD_ERROR_FORMAT_UNAVAILABLE;   /* 빈 값으로 전달됩니다 */
    }
    return ntk_clipboard_render_target_set(target, bytes, size);
}

static void NTK_CALL release_payloads(void* user_data)
{
    /* 정확히 한 번 호출됩니다. 예약이 끝날 때(다음 예약, 쓰기, 지우기, 다른
       프로그램이 클립보드를 비웠을 때, 복구, close 성공, free)와, 호출이
       실패했을 때는 반환 전에 호출됩니다. */
    (void)user_data;
}

const char* formats[2];
formats[0] = "HTML Format";
formats[1] = "CF_UNICODETEXT";

ntk_clipboard_error error =
    ntk_clipboard_reserve_deferred(session, formats, 2, &render, payloads, &release_payloads);

/* PARTIAL_STATE 이후에는 실패한 예약이 남긴 것을 정리합니다. */
if (error == NTK_CLIPBOARD_ERROR_PARTIAL_STATE) {
    error = ntk_clipboard_recover_deferred_state(session);
}
```

#### 클립보드 히스토리

다섯 가지 모두 비동기입니다. 호출은 요청이 접수되었는지를 반환하고, 완료는 나중에 소유 스레드에서 정확히 한 번 전달되며, 시작한 호출 안에서는 호출되지 않습니다. `NTK_CLIPBOARD_ERROR_HISTORY_DISABLED`는 사용자가 히스토리를 꺼 두었다는 뜻입니다.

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
        return;   /* 실패일 때는 history가 NULL입니다 */
    }
    /* 이 호출 동안만 유효합니다. */
    size_t count = ntk_clipboard_history_count(history);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* id = ntk_clipboard_history_item_id(history, i, NULL);
        const char* text = ntk_clipboard_history_item_text(history, i, NULL);  /* 없는 항목은 NULL */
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
    /* 취소되었거나 close로 정리되었을 때는 CANCELED입니다. */
    (void)user_data; (void)request_id; (void)error; (void)system_code;
}

uint32_t request = 0;
ntk_clipboard_error error =
    ntk_clipboard_get_history_availability(session, &on_availability, NULL, &request);

error = ntk_clipboard_get_history(session, &on_history, NULL, &request);

/* item_id는 ntk_clipboard_history_item_id의 값을 콜백 안에서 복사해 둔
   것입니다. */
error = ntk_clipboard_restore_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_delete_history_item(session, item_id, &on_done, NULL, &request);
error = ntk_clipboard_clear_unpinned_history(session, &on_done, NULL, &request);

/* 완료되지 않은 요청을 취소합니다. 완료는 CANCELED로 한 번 호출됩니다. */
error = ntk_clipboard_cancel_request(session, request);
```

| C++ API | C ABI |
|---|---|
| `Session::Create` | `ntk_clipboard_session_create` |
| `Session::Close` / 소멸자 | `ntk_clipboard_session_close` / `ntk_clipboard_session_free` |
| `Session::CanClose` | `ntk_clipboard_session_can_close` |
| `Session::SetHistoryHandlers` | `ntk_clipboard_set_history_handlers` |
| `CopyText` / `CopyHtml` / `CopyFiles` / `CopyDib` / `CopyCustom` | `ntk_clipboard_copy_text` / `_copy_html` / `_copy_files` / `_copy_dib` / `_copy_custom` |
| `CopyMultiple`과 `FormatPayload` | `ntk_clipboard_items_create`와 `_add_text` / `_add_html` / `_add_bytes`, 그리고 `ntk_clipboard_copy_multiple` |
| `PasteText` / `PasteHtml` / `PasteFiles` / `PasteDib` / `PasteCustom` | `ntk_clipboard_paste_text` / `_paste_html` / `_paste_files` / `_paste_dib` / `_paste_custom` |
| `HasFormat` / `GetFormats` / `GetPreferredFormat` / `Clear` | `ntk_clipboard_has_format` / `_get_formats` / `_get_preferred_format` / `_clear` |
| `ReserveDeferred` / `RecoverDeferredState` | `ntk_clipboard_reserve_deferred`(`ntk_clipboard_render_target_set`과 함께) / `_recover_deferred_state` |
| `GetHistory` / `RestoreHistoryItem` / `DeleteHistoryItem` / `ClearUnpinnedHistory` / `GetHistoryAvailability` | `ntk_clipboard_get_history` / `_restore_history_item` / `_delete_history_item` / `_clear_unpinned_history` / `_get_history_availability` |
| `HistoryItem` | `ntk_clipboard_history_count` / `_item_id` / `_item_text` / `_item_content_type_at` / `_item_timestamp_unix_ms` |
| `CancelRequest` | `ntk_clipboard_cancel_request` |
| `WriteOptions` | `flags` 인수: `NTK_CLIPBOARD_WRITE_DEFAULT` / `_EXCLUDE_HISTORY` / `_EXCLUDE_ROAMING` / `_SENSITIVE` |
