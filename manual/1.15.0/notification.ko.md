# 알림 기능

언어:

- 日本語: [notification.ja.md](notification.ja.md)
- English: [notification.md](notification.md)
- 한국어（이 페이지）

← [매뉴얼 상단으로 돌아가기](index.ko.md)

---

## 목차

- [Android](#android)
  - [AndroidNotificationManager](#androidnotificationmanager)
  - [1.x에서 바뀐 점](#1x에서-바뀐-점)
  - [설정](#설정)
    - [권한과 컴포넌트](#권한과-컴포넌트)
    - [초기화](#초기화)
    - [매니저 가져오기](#매니저-가져오기)
  - [권한](#권한)
    - [권한 상태 확인](#권한-상태-확인)
    - [권한 요청(콜백)](#권한-요청콜백)
    - [권한 요청(코루틴)](#권한-요청코루틴)
    - [권한 요청 취소](#권한-요청-취소)
    - [설정 화면 열기](#설정-화면-열기)
  - [채널 관리](#채널-관리)
  - [기본 알림 조작](#기본-알림-조작)
  - [알림 스타일](#알림-스타일)
  - [플랫폼 옵션](#플랫폼-옵션)
  - [커스텀 뷰 스타일](#커스텀-뷰-스타일)
  - [그룹 알림](#그룹-알림)
  - [인터랙션](#인터랙션)
    - [이벤트 수신](#이벤트-수신)
    - [본문 탭 이벤트](#본문-탭-이벤트)
    - [액션 버튼](#액션-버튼)
    - [DeleteIntent(닫기 이벤트)](#deleteintent닫기-이벤트)
    - [FullScreenIntent(전체 화면 표시)](#fullscreenintent전체-화면-표시)
  - [진행 상황 알림](#진행-상황-알림)
  - [포어그라운드 서비스 알림](#포어그라운드-서비스-알림)
  - [예약 알림](#예약-알림)
    - [예약 취소](#예약-취소)
    - [예약 여부 확인](#예약-여부-확인)
    - [기기 재부팅 후 복원](#기기-재부팅-후-복원)
    - [1.x가 저장한 예약](#1x가-저장한-예약)
  - [C ABI](#c-abi)
    - [초기화, 권한, 설정](#초기화-권한-설정)
    - [채널과 내용 빌더](#채널과-내용-빌더)
    - [스타일, 탭, 액션](#스타일-탭-액션)
    - [예약과 진행 상황](#예약과-진행-상황)
    - [인터랙션과 표시 이벤트](#인터랙션과-표시-이벤트)
    - [알림 오류](#알림-오류)
- [iOS](#ios)
  - [IosNotificationManager](#iosnotificationmanager)
  - [1.x에서 바뀐 점](#1x에서-바뀐-점-1)
  - [설정](#설정-1)
    - [delegate 설치](#delegate-설치)
    - [실행 시 리스너 등록](#실행-시-리스너-등록)
  - [권한](#권한-1)
    - [알림 권한 요청](#알림-권한-요청)
    - [권한 확인](#권한-확인)
    - [인증 상태 가져오기](#인증-상태-가져오기)
    - [알림 설정 열기](#알림-설정-열기)
  - [알림 표시](#알림-표시)
    - [즉시 표시](#즉시-표시)
    - [첨부 파일 포함 즉시 표시](#첨부-파일-포함-즉시-표시)
    - [시간 간격 트리거](#시간-간격-트리거)
    - [캘린더 트리거](#캘린더-트리거)
    - [위치 정보 트리거](#위치-정보-트리거)
  - [업데이트, 취소, 삭제](#업데이트-취소-삭제)
  - [예약 알림](#예약-알림-1)
    - [예약 취소](#예약-취소-1)
  - [조회](#조회)
  - [배지](#배지)
  - [카테고리와 액션](#카테고리와-액션)
    - [카테고리 등록](#카테고리-등록)
    - [카테고리 삭제](#카테고리-삭제)
  - [알림 이벤트](#알림-이벤트)
    - [리스너 추가와 제거](#리스너-추가와-제거)
    - [실행 시 응답](#실행-시-응답)
    - [다른 알림과 이전 delegate](#다른-알림과-이전-delegate)
  - [오류와 async 형식](#오류와-async-형식)
    - [userInfo 확인](#userinfo-확인)
    - [포어그라운드에서의 권한과 설정](#포어그라운드에서의-권한과-설정)
    - [오류 케이스](#오류-케이스)
  - [C ABI](#c-abi-1)
    - [delegate 설치와 이벤트 수신](#delegate-설치와-이벤트-수신)
    - [권한과 설정](#권한과-설정)
    - [내용 빌더, 표시, 예약](#내용-빌더-표시-예약)
    - [삭제와 목록](#삭제와-목록)
    - [배지와 카테고리](#배지와-카테고리)
    - [오류 값과 Swift API](#오류-값과-swift-api)
- [Windows](#windows)
  - [NativeToolkit::Notification](#nativetoolkitnotification)
  - [설정](#설정-2)
    - [Package.appxmanifest(패키지 앱)](#packageappxmanifest패키지-앱)
    - [Manager 생성 패키지 앱](#manager-생성-패키지-앱)
    - [Manager 생성 비패키지 앱](#manager-생성-비패키지-앱)
    - [종료](#종료)
  - [초기화 / 설정](#초기화--설정)
    - [알림 설정 가져오기](#알림-설정-가져오기)
    - [알림 설정 열기](#알림-설정-열기-1)
  - [알림 표시](#알림-표시-1)
    - [기본](#기본)
    - [버튼 포함](#버튼-포함)
    - [이미지 포함](#이미지-포함)
    - [입력 포함](#입력-포함)
    - [진행률 포함](#진행률-포함)
    - [만료 포함](#만료-포함)
    - [사운드 포함](#사운드-포함)
  - [알림 예약](#알림-예약)
    - [예약 취소](#예약-취소-2)
  - [진행률 갱신](#진행률-갱신)
  - [배지](#배지-1)
  - [삭제 / 조회](#삭제--조회)
    - [전체 알림 가져오기](#전체-알림-가져오기)
    - [ID로 삭제](#id로-삭제)
    - [태그로 삭제](#태그로-삭제)
    - [전체 삭제](#전체-삭제)
  - [활성화 핸들러](#활성화-핸들러)
  - [오류 코드](#오류-코드)
  - [C ABI](#c-abi-2)
    - [런타임, 매니저, 활성화](#런타임-매니저-활성화)
    - [내용 구성, 표시, 예약](#내용-구성-표시-예약)
    - [진행률, 배지, OS 설정](#진행률-배지-os-설정)
    - [목록과 삭제](#목록과-삭제)
- [macOS](#macos)
  - [MacNotificationManager](#macnotificationmanager)
  - [1.x에서 바뀐 점](#1x에서-바뀐-점-2)
  - [설정](#설정-3)
    - [delegate 설치](#delegate-설치-1)
    - [실행 시 리스너 등록](#실행-시-리스너-등록-1)
    - [다른 알림과 이전 delegate](#다른-알림과-이전-delegate-1)
  - [권한](#권한-2)
    - [알림 권한 요청](#알림-권한-요청-1)
    - [권한 확인](#권한-확인-1)
    - [인증 상태 가져오기](#인증-상태-가져오기-1)
    - [알림 설정 열기](#알림-설정-열기-2)
    - [알림 권한 초기화 (macOS 26.3)](#알림-권한-초기화-macos-263)
  - [알림 표시](#알림-표시-2)
    - [즉시 표시](#즉시-표시-1)
    - [시간 간격 트리거](#시간-간격-트리거-1)
    - [캘린더 트리거](#캘린더-트리거-1)
  - [업데이트, 취소, 삭제](#업데이트-취소-삭제-1)
  - [예약 알림](#예약-알림-2)
    - [예약 취소](#예약-취소-3)
  - [조회](#조회-1)
  - [배지](#배지-2)
  - [카테고리와 액션](#카테고리와-액션-1)
    - [카테고리 등록](#카테고리-등록-1)
    - [카테고리 삭제](#카테고리-삭제-1)
  - [알림 이벤트](#알림-이벤트-1)
    - [핸들러 추가와 제거](#핸들러-추가와-제거)
    - [실행 시 응답](#실행-시-응답-1)
  - [오류와 async 형식](#오류와-async-형식-1)
    - [async 형식](#async-형식)
    - [권한 요청 형식](#권한-요청-형식)
    - [오류 케이스](#오류-케이스-1)
  - [C ABI](#c-abi-3)
    - [delegate 설치와 이벤트 수신](#delegate-설치와-이벤트-수신-1)
    - [권한과 설정](#권한과-설정-1)
    - [내용 빌더, 표시, 예약](#내용-빌더-표시-예약-1)
    - [삭제와 목록](#삭제와-목록-1)
    - [배지와 카테고리](#배지와-카테고리-1)
    - [오류 값과 Swift API](#오류-값과-swift-api-1)

---

## Android

Android 12(API 31) 이상의 로컬 알림입니다. Android 라이브러리 2.0.0은 하나의 구현 위에 두 가지 공개 API를 제공하며, 샘플 앱은 Kotlin API를 사용합니다.

| API | 이름 | 패키지 / 헤더 | AAR |
|---|---|---|---|
| Kotlin API | `AndroidNotificationManager` | `com.jonghyunkim.nativetoolkit.notification` | `android-native-toolkit-2.0.0.aar` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `android-native-toolkit-capi-2.0.0.aar` |

C ABI는 이 섹션 끝의 [C ABI](#c-abi)에서 설명합니다. 1.x에서 옮겨 오는 경우 [1.x에서 바뀐 점](#1x에서-바뀐-점)과 [Android 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#android-라이브러리를-200으로-마이그레이션)을 읽어 주십시오.

### AndroidNotificationManager

- `AndroidNotificationManager.getInstance(context)`는 프로세스에 하나뿐인 매니저를 반환합니다. Application Context만 보관하므로 어떤 Context를 전달해도 됩니다.
- 알림을 게시, 변경, 삭제하는 작업은 `Result<Unit>`을 반환합니다. 예외는 진행 상황 포어그라운드 서비스 호출(`startProgress`, `updateProgress`, `completeProgress`, `stopProgress`)로, 이들은 `Unit`을 반환하고 Android가 서비스를 거부하면 예외를 던집니다. 조회(`hasPermission`, `areNotificationsEnabled`, `canScheduleExactAlarms`, `isScheduled`, `getActive`)는 값을 바로 반환합니다. 이 호출들은 동기식이며 어느 스레드에서든 호출할 수 있고, 메인 스레드를 기다리지 않습니다.
- `schedule`, `cancelScheduled`, `cancelAllScheduled`는 저장된 예약을 호출한 스레드에서 파일에 씁니다. 메인 스레드에서 호출하면 그곳에서 디스크에 접근하며, 다른 스레드의 쓰기를 기다릴 수 있습니다.
- `requestPermission`은 비동기입니다. 결과는 메인 스레드로 전달되며, 호출 안에서 전달되는 일은 없습니다.
- `interactions`와 `shown`은 이벤트 허브(`EventHub`)입니다. 리스너의 추가와 제거는 메인 스레드에서만 합니다(그 밖에서는 `IllegalStateException`). 리스너는 메인 스레드에서 호출되며, 리스너가 던진 예외는 잡혀서 로그에 기록됩니다.
- `NotificationUseCases`, `NotificationPermissionHelper`, `ProgressForegroundNotifications`는 1.x의 동작 그대로 공개되어 있습니다. 이 페이지에서는 매니저를 사용합니다.

---

### 1.x에서 바뀐 점

| 1.x | 2.0.0 |
|---|---|
| 패키지 `android.library.notification.*` | 패키지 `com.jonghyunkim.nativetoolkit.notification.*`. 하위 패키지(`domain.model`, `application.model`, `presentation.*`)는 같습니다 |
| `NotificationUseCases(context)` | `AndroidNotificationManager.getInstance(context)`. 작업 이름은 같습니다. `isScheduled(context, id)`는 `isScheduled(id, tag)`가 됩니다 |
| `NotificationPermissionHelper(activity).requestPermission { granted -> }` | `manager.requestPermission { result -> }` 또는 `suspend` 버전. Activity가 필요하지 않습니다 |
| `openNotificationSettings()` / `openExactAlarmSettings()` | `manager.openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity)` / `manager.openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)` |
| `ProgressForegroundNotifications.start(context, command)` 등 | `manager.startProgress(command)` / `updateProgress` / `completeProgress` / `stopProgress` |
| 액션 버튼과 닫기를 위한 자체 `BroadcastReceiver` | `NotificationEventIntents`와 `manager.interactions`([인터랙션](#인터랙션) 참조) |
| 매니페스트에 작성한 라이브러리의 `<service>`와 `<receiver>` | 필요하지 않습니다. AAR이 새 이름으로 선언합니다. 1.x 매뉴얼에 따라 추가한 `android.library.*` 항목은 삭제해 주십시오 |
| 1.x로 예약한 알림 | 앱이 처음 2.0.0으로 실행될 때 한 번 폐기됩니다([1.x가 저장한 예약](#1x가-저장한-예약) 참조) |
| 1.x가 표시했고 아직 화면에 남아 있는 알림 | 업데이트 후에는 탭에도 액션 버튼에도 반응하지 않습니다. 가리키는 리시버의 클래스 이름이 바뀌었기 때문입니다. 필요하면 다시 표시해 주십시오 |

---

### 설정

[매뉴얼 상단](index.ko.md#방법-a-maven-저장소권장)의 설명에 따라 AAR을 앱에 추가합니다.

#### 권한과 컴포넌트

알림에 필요한 것은 모두 AAR이 선언하며, 매니페스트 병합으로 앱에 추가됩니다. 앱 자체의 `AndroidManifest.xml`에 추가할 것은 없습니다.

- 권한: `POST_NOTIFICATIONS`, `RECEIVE_BOOT_COMPLETED`, `SCHEDULE_EXACT_ALARM`, `USE_FULL_SCREEN_INTENT`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_DATA_SYNC`, `FOREGROUND_SERVICE_SPECIAL_USE`
- 컴포넌트: 알림 이벤트와 예약 알림을 위한 리시버(재부팅 후 예약을 복원하는 것을 포함합니다), 알림에서 앱을 여는 보이지 않는 Activity, 필요할 때 권한 대화상자를 띄우는 투명한 Activity, 진행 상황(`dataSync`)과 통화(`specialUse`) 포어그라운드 서비스

앱에서 사용하지 않는 권한을 제거하는 방법은 [앱에 추가되는 권한과 컴포넌트](index.ko.md#앱에-추가되는-권한과-컴포넌트)를 참조해 주십시오.

#### 초기화

라이브러리는 앱이 시작될 때 AndroidX App Startup을 통해 스스로 초기화합니다. App Startup을 비활성화한 앱은 첫 Activity의 `onCreate`에서 `LibraryRuntime.ensureInitialized(activity)`를 직접 호출하고 그 Activity를 전달합니다. 그때까지 권한 요청은 `Failed(NOT_INITIALIZED)`로 완료됩니다. 단, 권한이 이미 허용되어 있거나 기기가 Android 12L(API 32) 이하이면 초기화 전에도 `Granted`로 완료됩니다. 그 밖의 작업은 초기화 없이 동작합니다.

```kotlin
import com.jonghyunkim.nativetoolkit.common.runtime.LibraryRuntime

// App Startup을 비활성화한 경우에만 첫 Activity의 onCreate에서 호출합니다. Activity를 전달합니다.
// 전달한 Activity가 포어그라운드 Activity로 취급됩니다.
when (LibraryRuntime.ensureInitialized(this)) {
    LibraryRuntime.InitState.DONE -> Unit        // 초기화됨(이후의 모든 호출에서도 같음)
    LibraryRuntime.InitState.IN_PROGRESS -> Unit // 다른 스레드가 초기화 중. 나중에 다시 호출합니다
    LibraryRuntime.InitState.ERROR -> Unit       // 이 호출은 실패했고 한 일을 되돌렸습니다. 재시도하려면 다시 호출합니다
}
```

#### 매니저 가져오기

```kotlin
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager

val manager = AndroidNotificationManager.getInstance(activity)
```

---

### 권한

#### 권한 상태 확인

```kotlin
// 런타임 권한이 없는 Android 12L(API 32) 이하에서는 항상 true입니다.
val permissionGranted: Boolean = manager.hasPermission()

// 사용자가 설정에서 앱의 알림을 끄면 false입니다.
val notificationsEnabled: Boolean = manager.areNotificationsEnabled()

// 정확한 알람이 허용되어 있는지("알람 및 리마인더").
val exactAlarmAllowed: Boolean = manager.canScheduleExactAlarms()
```

요청 전에 설명을 보여 줄지 판단하려면 Activity가 필요하므로 이 기능은 `NotificationPermissionHelper`에 남아 있습니다. 헬퍼는 Activity의 `onCreate`에서 생성해 주십시오. 헬퍼는 Activity Result 런처를 등록하는데, Activity는 시작되기 전에만 이를 받아들입니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.presentation.permission.NotificationPermissionHelper

class MainActivity : AppCompatActivity() {

    private lateinit var notificationPermissionHelper: NotificationPermissionHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        notificationPermissionHelper = NotificationPermissionHelper(this)
    }

    fun shouldShowRationale(): Boolean =
        notificationPermissionHelper.shouldShowPermissionRationale()
}
```

#### 권한 요청(콜백)

라이브러리는 앱의 포어그라운드 Activity 위에 시스템 대화상자를 표시합니다. 호출하는 쪽은 Activity를 전달하지 않습니다. 어느 스레드에서든 호출할 수 있으며 요청 ID를 반환합니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.PermissionRequestResult

// 요청은 Activity의 재생성을 넘어 이어지므로, 결과는 요청한 화면의 상태가 아니라
// 결과가 올 때 표시되어 있는 화면에 전달합니다.
val requestId: Long = manager.requestPermission { result ->
    // 메인 스레드에서 정확히 한 번, requestPermission 안이 아닌 곳에서 호출됩니다.
    ScreenResults.notificationStatus.deliver(when (result) {
        PermissionRequestResult.Granted -> "Notification permission granted."
        PermissionRequestResult.Denied ->
            "Notification permission is not granted. Use 'Open Notification Settings' above to enable it."
        is PermissionRequestResult.Canceled -> "Permission request ended: ${result.reason}"
        is PermissionRequestResult.Failed -> "Permission request ended: ${result.reason}"
    })
}
```

| 결과 | 조건 |
|---|---|
| `Granted` | 사용자가 허용함, 이미 허용되어 있었음, 또는 기기가 Android 12L 이하(뒤의 두 경우에는 대화상자를 표시하지 않습니다) |
| `Denied` | 사용자가 거부함, 또는 시스템이 묻지 않고 거부함 |
| `Canceled(CancelReason.REQUESTED)` | `cancelPermissionRequest`가 호출됨 |
| `Canceled(CancelReason.HOST_DESTROYED)` | 대화상자를 표시한 Activity가 소멸됨(구성 변경에 의한 것은 제외) |
| `Failed(UiUnavailableReason.NOT_FOREGROUND)` | 앱의 Activity가 포어그라운드에 없었음 |
| `Failed(UiUnavailableReason.NOT_INITIALIZED)` | 라이브러리가 초기화되지 않았고 권한도 아직 허용되지 않음([초기화](#초기화) 참조) |
| `Failed(UiUnavailableReason.HOST_START_FAILED)` | 라이브러리가 투명한 호스트 Activity를 시작하지 못함 |

`CancelReason`과 `UiUnavailableReason`은 `com.jonghyunkim.nativetoolkit.common.domain`에 있습니다.

- 다른 요청이 대화상자를 기다리는 동안 한 요청은 그 응답을 공유합니다.
- 요청은 Activity의 구성 변경을 넘어 이어지므로, 요청한 Activity가 사라진 뒤에 콜백이 올 수 있습니다. 요청한 화면의 상태에는 쓰지 마십시오. 샘플 앱은 그때 표시되어 있는 화면에 결과를 전달합니다(`ScreenResults.notificationStatus`. 표시 중인 화면이 연결하는 작은 보관 객체입니다).

#### 권한 요청(코루틴)

`suspend` 버전은 권한이 허용되었는지를 반환하며, 응답이 없으면 예외를 던집니다. 코루틴을 취소하면 요청도 취소됩니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.error.PermissionRequestDomainError

scope.launch {
    statusText = try {
        if (manager.requestPermission()) {
            "Notification permission granted (coroutine)."
        } else {
            "Notification permission is not granted (coroutine)."
        }
    } catch (e: PermissionRequestDomainError.Canceled) {
        "Permission request ended: ${e.reason}"
    } catch (e: PermissionRequestDomainError.Unavailable) {
        "Permission request ended: ${e.reason}"
    }
}
```

#### 권한 요청 취소

요청은 아직 결과가 없으면 `Canceled(REQUESTED)`로 완료됩니다. 시스템 대화상자가 표시되어 있으면 다른 요청을 위해 남습니다. 알 수 없는 ID는 무시됩니다.

```kotlin
manager.cancelPermissionRequest(requestId)
```

#### 설정 화면 열기

`openSettings`는 앱의 설정 화면 중 하나를 열고, 요청한 화면을 사용할 수 없으면 앱 정보 화면을 대신 엽니다. 열 때 기준이 되는 Activity를 전달합니다. `null`이면 Application Context에서 새 태스크로 엽니다. 앱이 포어그라운드에 있는지는 확인하지 않습니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsOpenResult
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSettingsTarget

// 앱의 알림 설정.
val opened = manager.openSettings(NotificationSettingsTarget.NOTIFICATIONS, activity) != NotificationSettingsOpenResult.FAILED

// 앱 정보 화면.
manager.openSettings(NotificationSettingsTarget.APP_DETAILS, activity)

// 사용자가 정확한 알람을 허용하는 "알람 및 리마인더".
manager.openSettings(NotificationSettingsTarget.EXACT_ALARM, activity)
```

| `NotificationSettingsOpenResult` | 의미 |
|---|---|
| `OPENED` | 요청한 화면이 열림 |
| `OPENED_FALLBACK` | 요청한 화면을 사용할 수 없어서 앱 정보 화면이 대신 열림 |
| `FAILED` | 어떤 화면도 열 수 없었음 |

---

### 채널 관리

알림은 채널에 게시됩니다. `show`는 내용의 채널이 아직 없으면 생성합니다. 채널 설정이 등록되는 시점을 제어하려면 채널을 미리 생성해 주십시오.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationChannel

val sampleChannel = NotificationChannel(
    id = "native_toolkit_sample",
    name = "Native Toolkit Sample",
    description = "Notification sample channel"
)

// 생성
manager.createChannel(sampleChannel)
    .onFailure { Log.w(TAG, "[ensureChannel] failed: channelId=${sampleChannel.id}", it) }

// 여러 채널을 한 번에 생성
manager.createChannels(listOf(sampleChannel, scheduleSampleChannel))

// 삭제
manager.deleteChannel("native_toolkit_sample")
```

- 여기서의 `NotificationChannel`은 라이브러리의 타입(`com.jonghyunkim.nativetoolkit.notification.domain.model`)이며 `android.app.NotificationChannel`이 아닙니다.
- `importance`에는 `android.app.NotificationManager`의 상수를 지정합니다. 기본값은 `IMPORTANCE_DEFAULT`(3)입니다. `IMPORTANCE_MAX`처럼 라이브러리가 모르는 값은 `IMPORTANCE_DEFAULT`가 됩니다.
- Android는 채널의 중요도, 소리, 진동을 처음 생성했을 때의 값으로 유지하며, 이후에는 사용자가 관리합니다. 바꾸려면 새 채널 ID를 사용해 주십시오.

---

### 기본 알림 조작

#### 표시

알림은 `AndroidNotificationCommand`로 나타냅니다. 내용(`NotificationContent`)과 Android 전용 옵션(`AndroidNotificationPlatformOptions`, [플랫폼 옵션](#플랫폼-옵션) 참조)으로 이루어집니다.

```kotlin
import android.app.PendingIntent
import android.content.Intent
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCommand
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationContent
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationStyle

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1001,
        title = "Native Toolkit",
        message = "Default style notification sample",
        channel = sampleChannel,
        subText = "Default",
        style = NotificationStyle.Default
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // 알림을 탭하면 MainActivity가 열립니다.
        contentIntent = AndroidPendingIntentRequest(
            intent = Intent(activity, MainActivity::class.java).apply {
                action = "native.toolkit.notification.open"
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            requestCode = 1001,
            flags = PendingIntent.FLAG_UPDATE_CURRENT
        )
    )
)

// 권한이 없거나 알림이 꺼져 있으면 show는 아무것도 게시하지 않고 성공합니다.
if (!manager.hasPermission() || !manager.areNotificationsEnabled()) {
    statusText = "Unable to show notifications. Check permissions or notification settings."
    return
}

manager.show(command)
    .onSuccess { statusText = "Displayed Default style notification." }
    .onFailure { throwable ->
        statusText = "Failed to show notification: ${throwable.message ?: throwable::class.java.simpleName}"
    }
```

- `smallIconResId`를 지정하지 않으면 알림은 `android.R.drawable.ic_dialog_info`를 사용합니다.
- `NotificationContent`의 다른 속성(`tag`, `largeIconResId`, `priority`, `autoCancel`, `ongoing`, `showTimestamp`, `timestampMillis`, `soundUri`, `category`, `visibility`, `color`, `number`, `ticker`, `onlyAlertOnce`, `localOnly`, `silent`, `usesChronometer`, `timeoutAfterMillis`, 그리고 아래의 그룹과 진행 상황 속성)은 생략할 수 있습니다.

#### 업데이트

같은 `id`와 `tag`의 커맨드를 전달하면 표시 중인 알림을 교체합니다.

```kotlin
manager.update(updatedCommand)
```

#### 취소

```kotlin
// 알림 하나를 삭제
manager.cancel(command.content.id, command.content.tag)
    .onSuccess { statusText = "Deleted Default Style notification." }

// 앱의 모든 알림을 삭제
manager.cancelAll()
```

#### 활성 알림 가져오기

앱이 현재 표시하고 있는 알림을 반환합니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.ActiveNotification

val activeList: List<ActiveNotification> = manager.getActive()
activeList.forEach { it.id; it.tag; it.channelId; it.title; it.message; it.isOngoing; it.groupKey }
```

---

### 알림 스타일

`NotificationContent`의 `style` 속성에 지정합니다. 아래 값은 샘플 앱의 값입니다.

#### Default

```kotlin
style = NotificationStyle.Default
```

<p align="center">
    <img src="images/android/notification/Example_Default.png" alt="Example_Default" width="400" />
</p>

#### BigText

알림을 펼치면 긴 텍스트를 표시합니다.

```kotlin
style = NotificationStyle.BigText(
    bigText = "This is a BigText notification sample from Native Toolkit Example. Expand the notification to verify the full body text rendering.",
    summaryText = "BigText",
    bigContentTitle = "BigText Style"
)
```

<p align="center">
    <img src="images/android/notification/Example_BigText.png" alt="Example_BigText" width="400" />
</p>

#### Inbox

펼치면 여러 줄을 목록 형식으로 표시합니다.

```kotlin
style = NotificationStyle.Inbox(
    lines = listOf(
        "• Permission status checked",
        "• Channel created successfully",
        "• Immediate notification sent",
        "• Scheduled notification ready"
    ),
    summaryText = "4 sample events",
    bigContentTitle = "Inbox Style"
)
```

<p align="center">
    <img src="images/android/notification/Example_Inbox.png" alt="Example_Inbox" width="400" />
</p>

#### BigPicture

알림을 펼치면 이미지를 표시합니다. 이미지는 `pictureResId` 또는 `pictureUriString`으로 지정합니다.

```kotlin
style = NotificationStyle.BigPicture(
    pictureResId = R.mipmap.ic_launcher,
    summaryText = "Launcher image preview",
    bigContentTitle = "BigPicture Style",
    largeIconResId = R.mipmap.ic_launcher_round  // 펼쳤을 때 표시. hideExpandedLargeIcon = true로 숨김
)
```

<p align="center">
    <img src="images/android/notification/Example_BigPicture.png" alt="Example_BigPicture" width="400" />
</p>

#### Messaging

채팅 기록을 대화 형식으로 표시합니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationMessage

val now = System.currentTimeMillis()

style = NotificationStyle.Messaging(
    userDisplayName = "You",
    conversationTitle = "Native Toolkit Example",
    isGroupConversation = true,
    messages = listOf(
        NotificationMessage(
            text = "Can you verify the notification styles?",
            timestampMillis = now - 120_000L,
            senderName = "Alex"
        ),
        NotificationMessage(
            text = "Sure, BigText / Inbox / BigPicture / Messaging are ready.",
            timestampMillis = now - 60_000L,
            senderName = "Jordan"
        ),
        NotificationMessage(
            text = "Confirmed. This is the Messaging sample.",
            timestampMillis = now,
            senderName = "You"         // null = 기기의 사용자
        )
    )
)
```

<p align="center">
    <img src="images/android/notification/Example_Messaging.png" alt="Example_Messaging" width="400" />
</p>

#### Media

미디어 플레이어 형식으로 표시합니다. `compactActionIndices`에는 접힌 보기에 표시할 액션 버튼을 지정합니다(최대 3개).

```kotlin
import androidx.core.app.NotificationCompat
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationAction
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationEventIntents

// 미디어 버튼은 탭을 이벤트로 알리고 앱을 앞으로 가져옵니다.
fun buildMediaActions(notificationId: Int): List<AndroidNotificationAction> {
    fun action(actionId: String, label: String, iconResId: Int) = AndroidNotificationAction(
        title = label,
        pendingIntent = NotificationEventIntents.action(
            context = activity,
            notificationId = notificationId,
            tag = null,
            actionId = actionId,
            data = mapOf("label" to label),
            launchApp = true
        ),
        iconResId = iconResId
    )
    return listOf(
        action("previous", "Previous", android.R.drawable.ic_media_previous),
        action("play", "Play", android.R.drawable.ic_media_play),
        action("next", "Next", android.R.drawable.ic_media_next)
    )
}

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1006,
        title = "Native Toolkit Player",
        message = "Media style notification sample",
        channel = sampleChannel,
        subText = "Media",
        largeIconResId = R.mipmap.ic_launcher_round,
        category = NotificationCompat.CATEGORY_TRANSPORT,
        priority = NotificationCompat.PRIORITY_LOW,
        ongoing = true,
        autoCancel = false,
        style = NotificationStyle.Media(compactActionIndices = listOf(0, 1, 2))
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // buildActivityPendingIntentRequest: 플랫폼 옵션 참조
        contentIntent = buildActivityPendingIntentRequest(2000, "native.toolkit.media.open"),
        actions = buildMediaActions(1006)
    )
)
```

<p align="center">
    <img src="images/android/notification/Example_Media.png" alt="Example_Media" width="400" />
</p>

`NotificationStyle.Call`(통화 알림)은 [Call Style FGS](#call-style-fgs통화-알림)에서 설명합니다.

---

### 플랫폼 옵션

`AndroidNotificationPlatformOptions`는 Android에만 있는 것을 담습니다. 각 `PendingIntent`는 `AndroidPendingIntentRequest`로 기술하며, 라이브러리가 알림을 게시할 때 `PendingIntent`로 변환합니다.

| 속성 | 타입 | 용도 |
|---|---|---|
| `contentIntent` | `AndroidPendingIntentRequest?` | 알림 본문을 탭했을 때 실행 |
| `deleteIntent` | `AndroidPendingIntentRequest?` | 알림이 닫혔을 때 실행 |
| `fullScreenIntent` | `AndroidPendingIntentRequest?` | 전체 화면 표시([FullScreenIntent](#fullscreenintent전체-화면-표시) 참조) |
| `actions` | `List<AndroidNotificationAction>` | 액션 버튼 |
| `largeIconBitmap` | `Bitmap?` | 비트맵으로 지정하는 큰 아이콘. `NotificationContent.largeIconResId`와 함께 쓰지 마십시오 |
| `callStyleOptions` | `AndroidNotificationCallPlatformOptions?` | `NotificationStyle.Call` 알림의 `answerIntent`, `declineIntent`, `hangUpIntent` |
| `customViewOptions` | `AndroidNotificationCustomViewPlatformOptions?` | 커스텀 뷰의 내용([커스텀 뷰 스타일](#커스텀-뷰-스타일) 참조) |

`AndroidPendingIntentRequest(intent, requestCode, type, flags, mutable)`는 감쌀 `Intent`, 요청 코드, 대상(기본값은 `AndroidPendingIntentType.ACTIVITY`. 그 밖에 `BROADCAST`, `SERVICE`, `FOREGROUND_SERVICE`), 추가 `PendingIntent` 플래그, `PendingIntent`를 변경 가능하게 할지(기본값은 `false`)를 받습니다. 샘플 앱은 Activity용 요청을 헬퍼로 만듭니다.

```kotlin
import android.app.PendingIntent
import android.content.Intent
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidPendingIntentRequest

fun buildActivityPendingIntentRequest(
    targetActivityClass: Class<*>,
    requestCode: Int,
    action: String
): AndroidPendingIntentRequest {
    return AndroidPendingIntentRequest(
        intent = Intent(activity, targetActivityClass).apply {
            this.action = action
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        },
        requestCode = requestCode,
        flags = PendingIntent.FLAG_UPDATE_CURRENT
    )
}

fun buildActivityPendingIntentRequest(requestCode: Int, action: String): AndroidPendingIntentRequest =
    buildActivityPendingIntentRequest(MainActivity::class.java, requestCode, action)
```

본문 탭, 액션 버튼, 닫기를 코드에서 받아야 한다면 대신 `NotificationEventIntents`가 만드는 요청을 사용해 주십시오. 라이브러리가 이를 이벤트로 전달하므로 자체 리시버가 필요하지 않습니다([인터랙션](#인터랙션) 참조).

`AndroidNotificationAction`은 `title`과 `pendingIntent`를 가지며, 선택적으로 `iconResId`, `allowGeneratedReplies`, `semanticAction`(`NotificationCompat.Action`의 상수), `contextual`, `showsUserInterface`를 가집니다.

`NotificationResourceResolver(context)`(`com.jonghyunkim.nativetoolkit.notification.presentation.resource`)는 아이콘이나 레이아웃 이름을 데이터로 가진 앱을 위해 리소스 이름을 ID로 바꿉니다. `resolve(name, type)`은 이름을 `type`(`drawable`, `mipmap`, `layout`, `id`. `null`이면 `drawable`, 다음으로 `mipmap`)으로 찾고, `defaultSmallIcon()`은 앱 아이콘을 반환합니다.

---

### 커스텀 뷰 스타일

자체 레이아웃으로 알림을 표시합니다. `RemoteViewAction`으로 뷰의 내용과 클릭 대상을 설정합니다.

#### DecoratedCustomView

```kotlin
import com.jonghyunkim.nativetoolkit.notification.application.model.AndroidNotificationCustomViewPlatformOptions
import com.jonghyunkim.nativetoolkit.notification.application.model.RemoteViewAction
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationCustomViewStyleData

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1007,
        title = "Native Toolkit",
        message = "Decorated custom view notification sample",
        channel = sampleChannel,
        subText = "DecoratedCustomView",
        style = NotificationStyle.DecoratedCustomView(
            customView = NotificationCustomViewStyleData(
                layoutResId = R.layout.notification_custom_style_sample,             // 접힌 보기
                bigLayoutResId = R.layout.notification_custom_style_sample_expanded  // 펼친 보기(선택)
            )
        )
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(2100, "native.toolkit.custom.open"),
        customViewOptions = AndroidNotificationCustomViewPlatformOptions(
            viewActions = listOf(
                // 텍스트 설정
                RemoteViewAction.SetText(R.id.notification_title, "Native Toolkit"),
                RemoteViewAction.SetText(R.id.notification_message, "Decorated custom view sample"),
                // 이미지 설정
                RemoteViewAction.SetImage(R.id.notification_icon, R.mipmap.ic_launcher_round),
                // 뷰 클릭은 이 액션 ID의 ACTION 이벤트로 전달됩니다
                RemoteViewAction.SetClickIntent(
                    viewId = R.id.notification_btn_dismiss,
                    pendingIntent = NotificationEventIntents.action(
                        context = activity,
                        notificationId = 1007,
                        tag = null,
                        actionId = "custom_view_dismiss",
                        data = mapOf("label" to "Dismiss")
                    )
                )
            )
        )
    )
)

manager.show(command)
```

<p align="center">
    <img src="images/android/notification/Example_DecoratedCustomView.png" alt="Example_DecoratedCustomView" width="400" />
</p>

> **참고:** `RemoteViews`의 제약으로 인해 클릭 가능한 요소에는 `Button` 대신 `LinearLayout` + `TextView`를 사용해 주십시오. 클릭 이벤트는 `setOnClickPendingIntent`로 설정됩니다.

#### DecoratedMediaCustomView

Media 스타일과 커스텀 뷰를 결합합니다.

```kotlin
style = NotificationStyle.DecoratedMediaCustomView(
    customView = NotificationCustomViewStyleData(
        layoutResId = R.layout.notification_media_custom_style_sample,
        bigLayoutResId = R.layout.notification_media_custom_style_sample_expanded
    ),
    compactActionIndices = listOf(0, 1, 2)
)
```

<p align="center">
    <img src="images/android/notification/Example_DecoratedMediaCustomView.png" alt="Example_DecoratedMediaCustomView" width="400" />
</p>

`customViewOptions`는 `DecoratedCustomView`와 같이 동작하며, 미디어 버튼은 [Media](#media)와 같이 `actions`에 지정합니다.

---

### 그룹 알림

여러 알림을 하나로 묶습니다.

```kotlin
val GROUP_SAMPLE_KEY = "native.toolkit.grouping.sample"

// 자식 알림 1
val child1 = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1101,
        title = "Native Toolkit Group",
        message = "Group child notification #1",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "01"
    )
)

// 자식 알림 2
val child2 = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1102,
        title = "Native Toolkit Group",
        message = "Group child notification #2",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "02"
    )
)

// 요약 알림(그룹 헤더)
val summary = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1100,
        title = "Native Toolkit Group Summary",
        message = "2 notifications grouped together",
        channel = interactionGroupingSampleChannel,
        groupKey = GROUP_SAMPLE_KEY,
        isGroupSummary = true,
        groupAlertBehavior = NotificationCompat.GROUP_ALERT_SUMMARY,
        sortKey = "00",
        style = NotificationStyle.Inbox(
            lines = listOf("Group child notification #1", "Group child notification #2"),
            summaryText = "2 grouped notifications",
            bigContentTitle = "Grouping / Summary"
        )
    )
)

runCatching {
    listOf(child1, child2, summary).forEach { manager.show(it).getOrThrow() }
}
```

<p align="center">
    <img src="images/android/notification/Example_Group.png" alt="Example_Group" width="400" />
</p>

> **팁:** `groupAlertBehavior = GROUP_ALERT_SUMMARY`를 설정하면 소리와 진동은 요약 알림에서만 울리고, 자식 알림은 조용합니다.

---

### 인터랙션

2.0.0에서는 라이브러리가 본문 탭, 액션 버튼, 닫기를 이벤트로 코드에 전달합니다. 각각의 `AndroidPendingIntentRequest`는 `NotificationEventIntents`가 만듭니다. 이를 `AndroidNotificationPlatformOptions`에 지정하고 `manager.interactions`에서 수신합니다. 자체 `BroadcastReceiver`는 필요하지 않으며, 이 요청들은 예약 알림에서도 동작합니다.

| 함수 | 지정 위치 | `launchApp`의 기본값 |
|---|---|---|
| `NotificationEventIntents.bodyTap(context, notificationId, tag, data, launchApp)` | `contentIntent` | `true` |
| `NotificationEventIntents.action(context, notificationId, tag, actionId, data, launchApp)` | `AndroidNotificationAction.pendingIntent`, `RemoteViewAction.SetClickIntent` | `false` |
| `NotificationEventIntents.dismiss(context, notificationId, tag, data)` | `deleteIntent` | - |
| `NotificationEventIntents.fullScreenLaunch(context, notificationId, tag)` | `fullScreenIntent` | - |

- `data`는 이벤트와 함께 전달되는 문자열 맵입니다.
- `launchApp = true`이면 탭으로 앱도 열립니다. 라이브러리는 자체의 보이지 않는 Activity를 거쳐 이벤트를 알린 뒤, 런처와 같은 방식으로 앱의 시작 Activity를 실행합니다(실행 중인 앱은 앞으로 나옵니다). 알림에서 보낸 브로드캐스트로 Activity를 시작할 수 없는 Android 12 이상에서도 이 방식으로 동작합니다. `false`이면 이벤트는 브로드캐스트로 전달되고 앱은 그대로 있습니다.
- `fullScreenLaunch`는 앱의 시작 Activity를 전체 화면 인텐트로 엽니다. 시작 Activity가 없는 앱에서는 `null`을 반환합니다. 이벤트는 알리지 않습니다.
- 각 요청은 데이터 URI로 구별되고 요청 코드 0을 사용하므로, 두 알림이 같은 `PendingIntent`를 공유하는 일은 없습니다.

#### 이벤트 수신

`manager.interactions`는 `NotificationInteraction`을 전달합니다. `kind`(`BODY_TAP`, `ACTION`, `DISMISS`), `notificationId`, `tag`, `actionId`(`ACTION`일 때), `data`를 가집니다. `manager.shown`은 예약 알림이 실행되었을 때 `NotificationShown`(`notificationId`, `tag`, `channelId`)을 전달합니다.

샘플 앱은 `MainActivity.onCreate`에서 리스너를 등록하고 `onDestroy`에서 제거합니다.

```kotlin
import com.jonghyunkim.nativetoolkit.common.event.EventHub
import com.jonghyunkim.nativetoolkit.notification.AndroidNotificationManager
import com.jonghyunkim.nativetoolkit.notification.presentation.event.NotificationInteraction

class MainActivity : AppCompatActivity() {

    private var eventRegistrations: List<EventHub.Registration> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val notifications = AndroidNotificationManager.getInstance(this)
        // 리스너가 없는 동안 라이브러리가 보관한 이벤트는 이 호출 안에서 전달됩니다.
        eventRegistrations = listOf(
            notifications.interactions.addListener { event, _ ->
                val label = event.data["label"] ?: "Notification"
                when (event.kind) {
                    NotificationInteraction.Kind.BODY_TAP -> { /* event.notificationId, event.tag */ }
                    NotificationInteraction.Kind.ACTION -> { /* event.actionId, label */ }
                    NotificationInteraction.Kind.DISMISS -> { /* "$label dismissed (deleteIntent)" */ }
                }
            },
            notifications.shown.addListener { event, _ ->
                // 예약 알림이 실행되었습니다: event.notificationId, event.tag, event.channelId
            }
        )
    }

    override fun onDestroy() {
        eventRegistrations.forEach { it.remove() }
        eventRegistrations = emptyList()
        super.onDestroy()
    }
}
```

- `interactions`는 리스너가 없는 동안 이벤트를 최대 32개까지 보관하고(가장 오래된 것부터 버립니다), 다음에 추가되는 리스너에게 `addListener` 안에서 도착한 순서대로 전달합니다. 따라서 앱을 시작시킨 탭은 첫 Activity의 `onCreate`에서 추가한 리스너에 도달합니다. `shown`은 아무것도 보관하지 않습니다.
- `addListener`와 `Registration.remove`는 메인 스레드 전용입니다. 리스너는 자신의 `Registration`을 두 번째 인수로 받으며, 그 안에서 자신을 제거할 수 있습니다.
- `NotificationInteraction.toString()`은 `data`의 값을 숨깁니다.

#### 본문 탭 이벤트

```kotlin
val EVENT_SAMPLE_NOTIFICATION_ID = 1120

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = EVENT_SAMPLE_NOTIFICATION_ID,
        title = "Native Toolkit Event",
        message = "Tap this notification to send a body tap event.",
        channel = interactionGroupingSampleChannel,
        subText = "Interaction / Body Tap Event"
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        // 앱을 열고 BODY_TAP을 알립니다.
        contentIntent = NotificationEventIntents.bodyTap(
            context = activity,
            notificationId = EVENT_SAMPLE_NOTIFICATION_ID,
            tag = null,
            launchApp = true
        )
    )
)
```

#### 액션 버튼

```kotlin
val ACTION_SAMPLE_NOTIFICATION_ID = 1112

fun buildAcceptDeclineActions(): List<AndroidNotificationAction> {
    fun action(actionId: String, label: String, iconResId: Int) = AndroidNotificationAction(
        title = label,
        pendingIntent = NotificationEventIntents.action(
            context = activity,
            notificationId = ACTION_SAMPLE_NOTIFICATION_ID,
            tag = null,
            actionId = actionId,
            data = mapOf("label" to label),
            launchApp = false
        ),
        iconResId = iconResId
    )
    return listOf(
        action("accept", "Accept", android.R.drawable.ic_menu_call),
        action("decline", "Decline", android.R.drawable.ic_menu_close_clear_cancel)
    )
}

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = ACTION_SAMPLE_NOTIFICATION_ID,
        title = "Native Toolkit Action Sample",
        message = "Use Accept / Decline action buttons",
        channel = interactionGroupingSampleChannel,
        autoCancel = false
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(5130, "native.toolkit.notification.grouping.open"),
        actions = buildAcceptDeclineActions()
    )
)

// interactions 리스너 안에서:
// NotificationInteraction.Kind.ACTION -> "Action button pressed: ${event.data["label"]} (id=${event.actionId})"
```

<p align="center">
    <img src="images/android/notification/Example_ActionButtons.png" alt="Example_ActionButtons" width="400" />
</p>

#### DeleteIntent(닫기 이벤트)

사용자가 알림을 스와이프해서 닫으면 `DISMISS`로 알려집니다.

```kotlin
platformOptions = AndroidNotificationPlatformOptions(
    contentIntent = buildActivityPendingIntentRequest(5110, "native.toolkit.notification.grouping.open"),
    deleteIntent = NotificationEventIntents.dismiss(
        context = activity,
        notificationId = 1110,
        tag = null,
        data = mapOf("label" to "DeleteIntent Sample")
    )
)
```

#### FullScreenIntent(전체 화면 표시)

기기가 잠겨 있거나 화면이 꺼져 있을 때 전체 화면 Activity를 실행합니다(알람, 수신 전화 등). 샘플 앱은 자체 Activity를 엽니다.

```kotlin
// 높은 우선순위의 채널과 적절한 category가 필요합니다
val fullScreenSampleChannel = NotificationChannel(
    id = "native_toolkit_fullscreen_sample",
    name = "Native Toolkit FullScreen Sample",
    importance = NotificationManager.IMPORTANCE_HIGH,
    description = "Reference fullScreenIntent notification sample channel"
)

val command = AndroidNotificationCommand(
    content = NotificationContent(
        id = 1111,
        title = "Native Toolkit Alarm Sample",
        message = "Reference fullScreenIntent notification sample",
        channel = fullScreenSampleChannel,
        category = NotificationCompat.CATEGORY_ALARM,
        priority = NotificationCompat.PRIORITY_HIGH
    ),
    platformOptions = AndroidNotificationPlatformOptions(
        contentIntent = buildActivityPendingIntentRequest(5120, "native.toolkit.notification.grouping.open"),
        fullScreenIntent = buildActivityPendingIntentRequest(
            targetActivityClass = NotificationFullScreenSampleActivity::class.java,
            requestCode = 5121,
            action = "native.toolkit.notification.fullscreen.open"
        )
    )
)
```

<p align="center">
    <img src="images/android/notification/Example_FullScreenIntent.png" alt="Example_FullScreenIntent" width="400" />
</p>

대신 앱의 시작 Activity를 열려면 `NotificationEventIntents.fullScreenLaunch(activity, 1111, null)`을 전달합니다.

> **참고:** 기기 상태와 Android 정책에 따라 전체 화면이 아니라 헤드업 알림으로 표시될 수 있습니다.

---

### 진행 상황 알림

다운로드나 오래 걸리는 작업의 진행 상황을 진행률 표시줄로 표시합니다. 같은 `id`로 다시 표시하면 표시줄이 업데이트됩니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationProgress

fun buildProgressCommand(progressValue: Int, max: Int = 100): AndroidNotificationCommand {
    val safeProgress = progressValue.coerceIn(0, max)
    val isComplete = safeProgress >= max
    return AndroidNotificationCommand(
        content = NotificationContent(
            id = 1009,
            title = "Native Toolkit Download",
            message = if (isComplete) "Download completed" else "Downloading sample asset... $safeProgress%",
            channel = sampleChannel,
            subText = "Progress",
            ongoing = !isComplete,
            autoCancel = isComplete,
            progress = NotificationProgress(max = max, current = safeProgress, indeterminate = false)
        )
    )
}

manager.show(buildProgressCommand(progressValue = 50))

// 불확정 진행률 표시줄(max와 current는 무시됩니다)
val indeterminate = NotificationProgress(max = 0, current = 0, indeterminate = true)
```

<p align="center">
    <img src="images/android/notification/Example_Progress.png" alt="Example_Progress" width="400" />
</p>

---

### 포어그라운드 서비스 알림

아래 두 서비스는 AAR이 선언합니다. 매니페스트에 추가할 것은 없습니다.

#### Progress FGS(장시간 백그라운드 처리)

매니저는 `dataSync` 포어그라운드 서비스에 연결된 진행 상황 알림을 표시합니다. 이 호출들은 아무것도 반환하지 않으며, Android가 서비스의 시작이나 연결을 거부하면(예: 백그라운드에서 시작한 경우) 예외를 던지므로 `runCatching` 등으로 감싸 주십시오.

```kotlin
val progressForegroundSampleChannel = NotificationChannel(
    id = "native_toolkit_progress_fgs",
    name = "Native Toolkit Progress FGS",
    importance = NotificationManager.IMPORTANCE_LOW,
    description = "Foreground service progress sample channel"
)

// 포어그라운드 서비스 시작(알림 표시도 겸함)
runCatching { manager.startProgress(buildProgressForegroundCommand(progressValue = 10)) }
    .onFailure { throwable -> statusText = "Failed to start progress foreground service: ${throwable.message}" }

// 진행 상황 업데이트
runCatching { manager.updateProgress(buildProgressForegroundCommand(progressValue = 50)) }

// 완료(서비스를 중지하고 일반 알림을 남김)
runCatching { manager.completeProgress(buildProgressForegroundCompleteCommand()) }

// 강제 중지(알림도 삭제)
runCatching { manager.stopProgress() }
```

`buildProgressForegroundCommand`는 위의 `buildProgressCommand`와 같은 커맨드를 `id = 1011`, `channel = progressForegroundSampleChannel`, `ongoing = true`, `autoCancel = false`로 만듭니다. `buildProgressForegroundCompleteCommand`는 같은 `id`에 `ongoing = false`, `autoCancel = true`, `BigText` 스타일을 사용합니다.

<p align="center">
    <img src="images/android/notification/Example_ProgressForeground.png" alt="Example_ProgressForeground" width="400" />
</p>

#### Call Style FGS(통화 알림)

`CallStyleForegroundService`는 `specialUse` 포어그라운드 서비스에서 `CallStyle` 알림(수신, 통화 중, 스크리닝)을 표시합니다. 표시하는 것은 `CallStyleNotificationFactory`의 고정된 샘플 통화로, 시연용입니다. 실제 통화 앱은 `phoneCall` 포어그라운드 서비스를 사용하며, Android가 통화 앱에 요구하는 요건을 충족해야 합니다.

```kotlin
import androidx.core.content.ContextCompat
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService
import com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleNotificationFactory

// 통화 알림이 사용하는 채널
manager.createChannel(CallStyleNotificationFactory.createChannel())

// 수신 전화 알림 시작
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createIncomingStartIntent(activity))

// 통화 중 알림으로 전환
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createOngoingStartIntent(activity))

// 스크리닝 알림으로 전환
ContextCompat.startForegroundService(activity, CallStyleForegroundService.createScreeningStartIntent(activity))

// 중지
activity.startService(CallStyleForegroundService.createStopIntent(activity))
```

<p align="center">
    <img src="images/android/notification/Example_CallStyle.png" alt="Example_CallStyle" width="400" />
</p>

자체 통화 알림을 게시하려면 `style = NotificationStyle.Call(callType, person, isVideo, verificationText)`를 설정하고 버튼을 `callStyleOptions`에 지정합니다. `INCOMING`에는 `answerIntent`와 `declineIntent`, `ONGOING`에는 `hangUpIntent`, `SCREENING`에는 `hangUpIntent`와 `answerIntent`입니다.

---

### 예약 알림

지정한 시각에 알림을 표시합니다.

```kotlin
import com.jonghyunkim.nativetoolkit.notification.domain.model.NotificationSchedule

manager.createChannel(scheduleSampleChannel)
if (!manager.hasPermission() || !manager.areNotificationsEnabled()) {
    statusText = "Unable to schedule notifications. Check permissions or notification settings."
} else if (!manager.canScheduleExactAlarms()) {
    statusText = "Exact alarms are not allowed. Use 'Open Exact Alarm Settings' above to enable them."
} else {
    val triggerAt = System.currentTimeMillis() + 15_000L // 지금부터 15초 후
    manager.schedule(
        buildScheduledCommand(),
        NotificationSchedule(triggerAtMillis = triggerAt)
    ).onSuccess {
        val command = buildScheduledCommand()
        val scheduled = manager.isScheduled(command.content.id, command.content.tag)
        statusText = "Scheduled a high-priority notification for 15 seconds later. (isScheduled=$scheduled)"
    }.onFailure { throwable ->
        statusText = "Failed to schedule notification: ${throwable.message ?: throwable::class.java.simpleName}"
    }
}
```

<p align="center">
    <img src="images/android/notification/Example_Scheduled.png" alt="Example_Scheduled" width="400" />
</p>

| `NotificationSchedule` 속성 | 기본값 | 의미 |
|---|---|---|
| `triggerAtMillis` | - | Unix 시간(밀리초). 0보다 커야 합니다(그렇지 않으면 `IllegalArgumentException`) |
| `exact` | `true` | 정확한 알람. 정확한 알람 권한이 없으면 라이브러리는 오류 없이 부정확한 알람을 대신 사용합니다 |
| `allowWhileIdle` | `true` | Doze 모드에서도 실행됩니다 |
| `persistAcrossBoot` | `true` | 저장되며, 재부팅이나 앱 업데이트 후 복원됩니다 |
| `alarmType` | `0`(`AlarmManager.RTC_WAKEUP`) | `AlarmManager`의 알람 유형 |

- 이미 지난 시각을 지정하면 알람 없이 바로 알림을 표시합니다. 이 경우 `manager.shown`은 알려지지 않습니다.
- `manager.shown`은 알람이 실행될 때 알려집니다. 권한은 그 시점에 확인합니다. 권한이 없으면 아무것도 표시되지 않지만 `manager.shown`은 알려집니다.
- 저장된 예약은 커맨드를 JSON으로 앱의 파일(`files/ntk/notification_schedules.json`. 자동 백업에 포함됩니다)에 보관합니다. 그 안의 `Intent`(예: `contentIntent` 안의 것)는 URI로 저장됩니다. 따라서 재부팅, 앱 재설치, 기기 이전 후 예약이 복원되면 문자열이나 기본형 값이 아닌 extras(`Parcelable`, 배열, `Bundle`, `Uri` 등)와 `ClipData`는 사라져 있습니다.

#### 예약 취소

```kotlin
// 예약 하나를 취소하고, 이미 실행되었을 경우에 대비해 알림도 삭제합니다.
manager.cancelScheduled(command.content.id, command.content.tag)
    .mapCatching { manager.cancel(command.content.id, command.content.tag).getOrThrow() }

// 저장된 모든 예약 취소
manager.cancelAllScheduled()
```

`cancelAllScheduled`가 취소하는 것은 저장된 예약(`persistAcrossBoot = true`)뿐입니다. 나머지는 ID로 취소해 주십시오.

#### 예약 여부 확인

```kotlin
val isScheduled: Boolean = manager.isScheduled(command.content.id, command.content.tag)
```

`isScheduled`가 보는 것은 저장된 예약(`persistAcrossBoot = true`)뿐입니다.

#### 기기 재부팅 후 복원

라이브러리는 재부팅 후(`BOOT_COMPLETED`, `LOCKED_BOOT_COMPLETED`)와 앱 업데이트 후(`MY_PACKAGE_REPLACED`)에 저장된 예약을 스스로 복원합니다. 리시버는 AAR에 포함되어 있습니다. 다른 시점에 같은 일을 하려면 다음을 호출합니다.

```kotlin
manager.restoreScheduled()
```

#### 1.x가 저장한 예약

2.0.0은 예약을 새 형식으로 저장하며, 1.x가 저장한 것은 읽을 수 없습니다. 앱이 처음 2.0.0으로 실행될 때 라이브러리는 1.x가 저장한 예약의 알람을 취소하고 그 예약을 한 번 삭제합니다. 업데이트 후에 다시 예약해 주십시오. `persistAcrossBoot = false`로 만든 1.x의 예약은 찾을 수 없어서 Android에 남지만, 실행되어도 아무것도 표시하지 않습니다.

1.x가 표시했고 업데이트 후에도 화면에 남아 있는 알림은 탭에도 액션 버튼에도 반응하지 않습니다. 가리키는 리시버의 클래스 이름이 바뀌었기 때문입니다. 아직 필요하다면 2.0.0으로 다시 표시해 주십시오.

---

### C ABI

- C에서, 그리고 C 라이브러리를 호출할 수 있는 언어(C#, Rust, Dart, Go 등)에서 같은 알림을 사용하기 위한 API입니다. 함수는 `android-native-toolkit-capi-2.0.0.aar`의 `libntk.so`에 있으며, 앱에는 `android-native-toolkit-2.0.0.aar`도 필요합니다. 요건을 포함한 설정은 매뉴얼 상단의 [C ABI](index.ko.md#c-abi)에 있습니다.
- `libntk.so`는 64비트 ABI(`arm64-v8a`, `x86_64`)에만 있습니다. 32비트로 설치된 앱에서는 로드에 실패하지만 앱은 계속 실행됩니다.
- CMake를 사용하는 C와 C++는 Prefab을 통해 헤더와 라이브러리를 얻습니다. APK와 CMake 빌드를 모두 64비트 ABI로 제한해 주십시오. Android Gradle Plugin은 CMake가 빌드하는 모든 ABI에 대해 Prefab 패키지를 확인하며, 32비트 ABI에서는 `CXX1210`으로 멈춥니다(매뉴얼 상단의 [C ABI](index.ko.md#c-abi) 참조).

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

- **스레드.** 모든 함수는 어느 스레드에서든 호출할 수 있으며, 메인 스레드를 기다리는 함수는 없습니다. 완료, 이벤트, 받아들여진 등록의 `release`는 Android 메인 스레드에서 호출되며, 그것을 등록한 호출 안에서 호출되는 일은 없습니다. 메인 스레드에서 호출하면 완료는 함수가 반환된 뒤에 옵니다. 다른 스레드에서 호출하면 함수가 반환되기 전에 올 수 있으므로 완료는 `user_data`로 대응시켜 주십시오.
- **`release`.** 등록은 `user_data`와 `release` 콜백을 동반하며, `release`는 정확히 한 번 호출됩니다. 입구에서 거부된 호출(잘못된 인수, 미초기화)은 오류를 반환하고 완료를 호출하지 않으며, 반환하기 전에 호출한 스레드에서 `release`를 호출합니다. 프로세스가 종료되면 완료도 `release`도 호출되지 않습니다.
- **핸들.** 내용과 채널 빌더는 라이브러리의 기본값에서 시작하고, 세터가 받은 것을 복사합니다. 초기화 전에도 사용할 수 있으며 스레드 안전하지 않습니다. `ntk_notification_content_free`와 `ntk_notification_channel_free`로 해제합니다. 콜백에 전달되는 이벤트 핸들은 받는 쪽의 것입니다. 콜백이 반환된 뒤에도 받는 쪽이 해제할 때까지 유효합니다.
- **요청 ID**는 `uint64_t`이며 재사용되지 않습니다. 완료 후나 알 수 없는 ID로 취소하면 아무 일도 하지 않습니다.
- **초기화.** App Startup이 앱 시작 시 C ABI를 초기화합니다. App Startup을 비활성화한 앱이나 기본 프로세스가 아닌 프로세스에서 호출하는 앱은 먼저 `ntk_android_init`을 호출합니다. 초기화 전에는 작업이 `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`를 반환합니다(인수 오류가 먼저 보고되며, 취소는 `NONE`을 반환합니다).
- **포어그라운드.** `ntk_notification_request_permission`(권한이 아직 허용되지 않은 경우)과 `ntk_notification_open_settings_async`는 앱이 포어그라운드에 있어야 합니다. 백그라운드에서 호출하면 받아들여진 뒤 `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND`로 완료됩니다. 반환값이 알려 주는 것은 요청이 받아들여졌는지뿐입니다.
- **콜백은 예외를 던지면 안 됩니다.** 콜백 밖으로 나가는 C++ 예외, C# 예외, Rust의 panic은 프로세스를 종료시킵니다.
- **조용한 보정은 없습니다.** Kotlin API가 값을 조정하는 곳에서 C ABI는 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다. 채널 중요도는 0~4, 잠금 화면 표시와 `visibility`는 -1~1, `priority`는 -2~2, `group_alert_behavior`는 0~2, 타임스탬프와 타임아웃은 0 이상, 확정 진행률 표시줄은 `0 <= current <= max`, `alarm_type`은 0(`RTC_WAKEUP`) 또는 1(`RTC`)입니다. 문자열은 NUL로 끝나는 UTF-8이며, 세터에 `NULL`을 전달하면 그 항목은 기본값으로 돌아갑니다.
- **권한 확인.** Kotlin API가 아무것도 하지 않고 성공하는 곳에서 C ABI는 호출 시점에 먼저 확인합니다. `show`, `update`, 시각이 지난 예약은 권한이 없거나 알림이 꺼져 있으면 `PERMISSION_DENIED`를 반환하고, 미래 시각에 대한 정확한 예약은 정확한 알람 권한이 없으면 `EXACT_ALARM_NOT_ALLOWED`를 반환합니다. 확인 이후의 변화는 잡지 못합니다. 확인과 호출 사이에 알림이 꺼진 경우나, 몇 밀리초 뒤로 잡은 예약이 만들어질 때 이미 지나 있는 경우에는 `NONE`을 반환하고 아무것도 표시하지 않을 수 있습니다.
- **리소스 이름.** 아이콘, BigPicture 이미지, 레이아웃, 뷰 ID는 이름으로 지정하며, 내용이 `ntk_notification_show`, `_update`, `_schedule`, 진행 상황 함수에 전달될 때 찾습니다(아이콘과 이미지는 `drawable`, 다음으로 `mipmap`, 레이아웃은 `layout`, 뷰 ID는 `id`로). 찾지 못한 이름이 있으면 그 함수는 `RESOURCE_NOT_FOUND`를 반환합니다. 세터는 이름을 찾지 않습니다. 리소스 축소는 이름으로만 참조되는 리소스를 제거하므로, 예를 들어 `res/raw/keep.xml`에서 유지해 주십시오.

```xml
<resources xmlns:tools="http://schemas.android.com/tools"
    tools:keep="@drawable/ic_notification,@layout/notification_custom_style_sample" />
```

#### 초기화, 권한, 설정

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Android.h>
#include <NativeToolkitC/Notification.h>

/* App Startup을 비활성화한 앱이나 다른 프로세스에서 호출하는 앱만 사용합니다. env는
   호출한 스레드의 JNIEnv*, context는 아무 Context입니다. Activity가 있으면 Activity를 전달합니다. */
static void initialize_without_startup(void* env, void* context)
{
    ntk_android_error result = ntk_android_init(env, context);
    if (result == NTK_ANDROID_ERROR_IN_PROGRESS || result == NTK_ANDROID_ERROR_JNI_FAILURE) {
        /* 기다리지 않습니다. 나중에 다시 호출합니다. CLASS_NOT_FOUND는 재시도해도 해결되지 않습니다. */
    }
}

static void NTK_CALL on_permission(void* user_data, uint64_t request_id, ntk_notification_error error,
                                   uint32_t system_code, ntk_notification_permission_result result)
{
    /* Android 메인 스레드에서, 받아들여진 요청마다 한 번 호출됩니다. system_code는 항상 0입니다. */
    (void)user_data; (void)request_id; (void)system_code;
    if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_PERMISSION_RESULT_GRANTED) {
        /* 허용됨, 이미 허용되어 있었음, 또는 필요 없음(Android 12L 이하). */
    } else if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_PERMISSION_RESULT_DENIED) {
        /* 거부됨. */
    } else if (error == NTK_NOTIFICATION_ERROR_NOT_FOREGROUND) {
        /* 앱이 백그라운드에 있는 동안 요청함. */
    } else if (error == NTK_NOTIFICATION_ERROR_CANCELED || error == NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM) {
        /* 호출한 쪽이 취소했거나, 대화상자를 표시하던 Activity가 소멸됨. */
    }
}

static void NTK_CALL on_settings(void* user_data, ntk_notification_error error, uint32_t system_code,
                                 ntk_notification_settings_result result)
{
    (void)user_data; (void)system_code;
    if (error == NTK_NOTIFICATION_ERROR_NONE && result == NTK_NOTIFICATION_SETTINGS_RESULT_OPENED_FALLBACK) {
        /* 요청한 화면을 사용할 수 없어서 앱 정보 화면이 열림. */
    } else if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* 어떤 화면도 열 수 없었음. */
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 등록한 호출이 실패했을 때를 포함해, 등록마다 정확히 한 번 호출됩니다. */
    (void)user_data;
}

/* 헤더의 버전과 라이브러리의 버전. */
if (ntk_version() != NTK_VERSION) {
    return;
}
if (!ntk_android_is_initialized()) {
    return;   /* App Startup이 아직 실행되지 않았거나 initialize_without_startup이 필요합니다. */
}

/* 권한 상태. */
int32_t granted = 0;
int32_t enabled = 0;
int32_t exact_alarms = 0;
ntk_notification_error error = ntk_notification_has_permission(&granted);
error = ntk_notification_are_enabled(&enabled);
error = ntk_notification_can_schedule_exact_alarms(&exact_alarms);
uint32_t system_code = ntk_last_system_code();   /* Android에서는 항상 0 */

/* 권한 요청. */
uint64_t request_id = 0;
error = ntk_notification_request_permission(&on_permission, NULL, &release_user_data, &request_id);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 입구에서 거부됨. on_permission은 호출되지 않으며 release_user_data는 이미 호출됨. */
}

/* 결과가 더 이상 필요 없는 경우. 아직 완료되지 않았으면 요청은 CANCELED로 완료됩니다. */
error = ntk_notification_cancel_permission_request(request_id);

/* 설정 화면: NOTIFICATIONS, APP_DETAILS, EXACT_ALARM 중 하나. */
error = ntk_notification_open_settings_async(NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM,
                                             &on_settings, NULL, &release_user_data);
```

#### 채널과 내용 빌더

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 채널: id, 이름, 중요도(0~4. 3은 IMPORTANCE_DEFAULT). */
ntk_notification_channel* channel = NULL;
if (ntk_notification_channel_create("native_toolkit_sample", "Native Toolkit Sample", 3, &channel)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_channel_set_description(channel, "Notification sample channel");
ntk_notification_channel_set_show_badge(channel, 1);
ntk_notification_channel_set_enable_lights(channel, 1);
ntk_notification_channel_set_light_color(channel, 0xFF2196F3u);   /* ARGB */
ntk_notification_channel_set_enable_vibration(channel, 1);
const int64_t pattern[] = { 0, 200, 100, 200 };                    /* 밀리초 */
ntk_notification_channel_set_vibration_pattern(channel, pattern, 4);
ntk_notification_channel_set_sound(channel, NULL);                 /* NULL: 기본 소리 */
ntk_notification_channel_set_lockscreen_visibility(channel, 1);   /* -1~1 */
ntk_notification_channel_set_group(channel, "samples", "Samples");
ntk_notification_error error = ntk_notification_create_channel(channel);

/* 내용: id, 제목, 메시지는 필수입니다. */
ntk_notification_content* content = NULL;
error = ntk_notification_content_create(1001, "Native Toolkit", "Default style notification sample", &content);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_channel_free(channel);
    return;
}
ntk_notification_content_set_channel(content, channel);           /* 복사됩니다 */
ntk_notification_channel_free(channel);

/* 문구와 식별자. 모두 UTF-8이며, NULL은 항목을 기본값으로 되돌립니다. */
ntk_notification_content_set_tag(content, NULL);
ntk_notification_content_set_sub_text(content, "Default");
ntk_notification_content_set_ticker(content, "Native Toolkit");
ntk_notification_content_set_category(content, "status");
ntk_notification_content_set_sound(content, NULL);

/* 아이콘은 리소스 이름으로 지정하며, show, update, schedule, 진행 상황 함수가 찾습니다.
   작은 아이콘이 없으면 앱 아이콘을 사용합니다. */
ntk_notification_content_set_small_icon(content, "ic_notification");
ntk_notification_content_set_large_icon(content, "ic_launcher_round");

/* 숫자. priority는 -2~2, visibility는 -1~1. */
ntk_notification_content_set_priority(content, 0);
ntk_notification_content_set_visibility(content, 1);
ntk_notification_content_set_color(content, 0xFF2196F3u);
ntk_notification_content_set_number(content, 1);
ntk_notification_content_set_timestamp(content, 1760054400000);   /* Unix 밀리초 */
ntk_notification_content_set_timeout_after(content, 600000);      /* 10분 후 삭제 */

/* 플래그. */
ntk_notification_content_set_auto_cancel(content, 1);
ntk_notification_content_set_ongoing(content, 0);
ntk_notification_content_set_show_timestamp(content, 1);
ntk_notification_content_set_only_alert_once(content, 0);
ntk_notification_content_set_local_only(content, 0);
ntk_notification_content_set_silent(content, 0);
ntk_notification_content_set_uses_chronometer(content, 0);

/* 그룹: 키, 요약인지 여부, 어느 알림이 울리는지(0~2), 정렬 순서. */
ntk_notification_content_set_group(content, "native.toolkit.grouping.sample");
ntk_notification_content_set_group_summary(content, 0);
ntk_notification_content_set_group_alert_behavior(content, 1);    /* GROUP_ALERT_SUMMARY */
ntk_notification_content_set_sort_key(content, "01");

/* 진행률 표시줄: max, current, indeterminate. */
ntk_notification_content_set_progress(content, 100, 50, 0);

/* 표시, 교체, 삭제. */
error = ntk_notification_show(content);
if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
    /* 권한이 없거나 앱의 알림이 꺼져 있음. */
} else if (error == NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND) {
    /* 아이콘, 이미지, 레이아웃, 뷰 중 어떤 이름을 찾지 못함. */
}
error = ntk_notification_update(content);
ntk_notification_content_free(content);

error = ntk_notification_remove(1001, NULL);   /* 태그 또는 NULL */
error = ntk_notification_remove_all();
error = ntk_notification_delete_channel("native_toolkit_sample");
```

#### 스타일, 탭, 액션

마지막으로 설정한 스타일이 적용됩니다. `add_message`와 `add_view_click`은 각각의 스타일을 먼저 설정해야 합니다.

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
ntk_notification_error error = ntk_notification_content_create(1002, "Native Toolkit",
                                                               "BigText style notification sample", &content);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* BigText: big_text는 필수입니다. */
ntk_notification_content_set_style_big_text(content,
    "This is a BigText notification sample from Native Toolkit Example.", "BigText", "BigText Style");

/* Inbox. */
const char* const lines[] = { "Permission status checked", "Channel created successfully" };
ntk_notification_content_set_style_inbox(content, lines, 2, "2 sample events", "Inbox Style");

/* BigPicture: 이미지 이름 또는 URI(이름이 우선), 다음으로 펼친 보기의 큰 아이콘. */
ntk_notification_content_set_style_big_picture(content, "ic_launcher", NULL, "Launcher image preview",
                                               "BigPicture Style", "ic_launcher_round", 0);

/* Messaging: group_conversation이 -1이면 설정하지 않은 상태로 둡니다. 보낸 사람이 NULL이면 기기의 사용자입니다. */
ntk_notification_content_set_style_messaging(content, "You", "Native Toolkit Example", 1);
ntk_notification_content_add_message(content, "Can you verify the notification styles?", 1760054280000, "Alex");
ntk_notification_content_add_message(content, "Confirmed. This is the Messaging sample.", 1760054400000, NULL);

/* DecoratedCustomView: 레이아웃 이름, 다음으로 ACTION 이벤트로 전달되는 클릭. */
ntk_notification_content_set_style_custom_view(content, "notification_custom_style_sample",
                                               "notification_custom_style_sample_expanded");
ntk_notification_content_add_view_click(content, "notification_btn_dismiss", "custom_view_dismiss");

/* 본문 탭: OPEN_APP(기본값)은 앱을 열고 BODY_TAP을 보내며,
   EVENT_ONLY는 BODY_TAP만 보내고, NONE은 아무것도 하지 않습니다. */
ntk_notification_content_set_tap(content, NTK_NOTIFICATION_TAP_OPEN_APP);

/* 이 알림의 모든 이벤트(탭, 액션, 클릭, 닫기)와 함께 전달되는 문자열. */
ntk_notification_content_add_data(content, "label", "Sample");

/* DISMISS 이벤트는 기본으로 보내집니다. 0으로 끕니다. */
ntk_notification_content_set_dismiss_event(content, 1);

/* 앱의 시작 Activity를 여는 전체 화면 인텐트. */
ntk_notification_content_set_full_screen(content, 0);

/* 액션 버튼. */
ntk_notification_action accept;
memset(&accept, 0, sizeof(accept));
accept.struct_size = (uint32_t)sizeof(accept);
accept.title = "Accept";
accept.action_id = "accept";        /* ACTION 이벤트로 전달됩니다 */
accept.icon_name = NULL;            /* 또는 drawable / mipmap 이름 */
accept.launch_app = 0;              /* 0이 아니면 앱도 엽니다 */
error = ntk_notification_content_add_action(content, &accept);

error = ntk_notification_show(content);
ntk_notification_content_free(content);
```

#### 예약과 진행 상황

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(1010, "Native Toolkit", "Scheduled notification sample", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* 0으로 채우고 trigger_at_millis를 설정하면: 정확, Doze 중에도 실행, 재부팅 후에도 유지, RTC_WAKEUP. */
const int64_t now_unix_ms = 1760054400000;   /* 현재 시각. 앱의 시계에서 가져옵니다 */
ntk_notification_schedule_options schedule;
memset(&schedule, 0, sizeof(schedule));
schedule.struct_size = (uint32_t)sizeof(schedule);
schedule.trigger_at_millis = now_unix_ms + 15000;

/* 저장된 예약을 호출한 스레드에서 씁니다. */
ntk_notification_error error = ntk_notification_schedule(content, &schedule);
if (error == NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED) {
    /* NTK_NOTIFICATION_SETTINGS_TARGET_EXACT_ALARM으로 사용자에게 요청하거나 inexact를 설정합니다. */
} else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
    /* 예약을 저장하지 못함. */
}
ntk_notification_content_free(content);

/* Kotlin API와 마찬가지로 저장된 예약(not_persist_across_boot == 0)만 대상입니다. */
int32_t scheduled = 0;
error = ntk_notification_is_scheduled(1010, NULL, &scheduled);
error = ntk_notification_cancel_scheduled(1010, NULL);
error = ntk_notification_cancel_all_scheduled();

/* 포어그라운드 서비스의 진행 상황 알림. ongoing, auto cancel, alert once는 라이브러리가
   설정합니다. 진행률 표시줄이 없는 내용은 INVALID_PARAMETER입니다. */
ntk_notification_content* progress = NULL;
if (ntk_notification_content_create(1011, "Native Toolkit Background Sync", "Running background sync... 10%",
                                    &progress) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_progress(progress, 100, 10, 0);
error = ntk_notification_start_progress(progress);
if (error == NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED) {
    /* Android가 서비스 시작을 거부함(예: 백그라운드에서). */
}
ntk_notification_content_set_progress(progress, 100, 50, 0);
error = ntk_notification_update_progress(progress);
error = ntk_notification_complete_progress(progress);   /* 표시줄이 가득 차고 일반 알림이 남습니다 */
ntk_notification_content_free(progress);

error = ntk_notification_stop_progress();               /* 중지하고 알림을 삭제합니다 */
```

진행 상황 함수가 알려 주는 것은 요청이 서비스에 도달했는지입니다. 포어그라운드 서비스 권한이 없는 것처럼 서비스 안에서 일어난 실패는 logcat에만 나타납니다.

#### 인터랙션과 표시 이벤트

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* Android 메인 스레드에서 호출됩니다. 이벤트는 받은 쪽의 것입니다. 지금이든 나중이든 해제합니다. */
    ntk_notification_event_kind kind = ntk_notification_interaction_kind(event);
    int32_t id = ntk_notification_interaction_notification_id(event);
    const char* tag = ntk_notification_interaction_tag(event, NULL);              /* NULL: 태그 없음 */
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);  /* ACTION일 때만 */
    size_t count = ntk_notification_interaction_data_count(event);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_interaction_data_key_at(event, i, NULL);
        const char* value = ntk_notification_interaction_data_value_at(event, i, NULL);
        (void)key; (void)value;
    }
    if (kind == NTK_NOTIFICATION_EVENT_KIND_BODY_TAP) {
        /* 본문이 탭됨. */
    } else if (kind == NTK_NOTIFICATION_EVENT_KIND_ACTION) {
        /* 버튼 또는 커스텀 뷰 클릭: action_id. */
    } else if (kind == NTK_NOTIFICATION_EVENT_KIND_DISMISS) {
        /* 스와이프로 닫힘. */
    }
    (void)user_data; (void)id; (void)tag; (void)action_id;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_shown(void* user_data, ntk_notification_shown* event)
{
    /* 예약 알림이 실행됨. */
    int32_t id = ntk_notification_shown_notification_id(event);
    const char* tag = ntk_notification_shown_tag(event, NULL);
    const char* channel_id = ntk_notification_shown_channel_id(event, NULL);
    (void)user_data; (void)id; (void)tag; (void)channel_id;
    ntk_notification_shown_free(event);
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 리스너가 없는 동안 온 탭, 액션, 닫기(최대 32개)는 처음 추가된 리스너에
   전달됩니다. 표시 이벤트는 보관되지 않습니다. */
ntk_notification_listener* interactions = NULL;
ntk_notification_error error = ntk_notification_add_interaction_listener(&on_interaction, NULL,
                                                                         &release_user_data, &interactions);
ntk_notification_listener* shown = NULL;
error = ntk_notification_add_shown_listener(&on_shown, NULL, &release_user_data, &shown);

/* 메인 스레드에서 호출하면 이것이 반환된 뒤 콜백에 도달하는 이벤트는 없습니다. 다른
   스레드에서 호출하면 release_user_data가 호출될 때까지 이벤트가 올 수 있습니다. 이후
   핸들은 무효입니다. 라이브러리가 스스로 리스너를 제거하는 일은 없습니다. */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(shown);
```

#### 알림 오류

`ntk_notification_error`입니다. 값 0~5는 Android C ABI의 모든 기능에서 같은 의미입니다.

| 값 | 이름 | 조건 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 성공 |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 잘못된 인수: `NULL`, 잘못된 UTF-8, 범위를 벗어난 값, 잘못된 `struct_size` |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | 초기화 전에 호출됨 |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | 이 버전이 모르는 부분에 구조체가 0이 아닌 값을 가지고 있음 |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | 그 밖의 실패 |
| 5 | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` | 메모리가 부족함 |
| 6 | `NTK_NOTIFICATION_ERROR_CANCELED` | 권한 요청이 `ntk_notification_cancel_permission_request`로 취소됨 |
| 7 | `NTK_NOTIFICATION_ERROR_CANCELED_BY_SYSTEM` | 권한 대화상자를 표시하던 Activity가 소멸됨 |
| 8 | `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` | 권한 요청이나 설정 화면을 백그라운드에서 요청함 |
| 9 | `NTK_NOTIFICATION_ERROR_HOST_START_FAILED` | 라이브러리가 투명한 호스트 Activity를 시작하지 못함 |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 권한이 없거나 알림이 꺼진 상태에서의 `show`, `update`, 지난 시각의 `schedule` |
| 11 | `NTK_NOTIFICATION_ERROR_EXACT_ALARM_NOT_ALLOWED` | 정확한 알람 권한이 없는 상태에서 미래 시각에 대한 정확한 `schedule` |
| 12 | `NTK_NOTIFICATION_ERROR_RESOURCE_NOT_FOUND` | 아이콘, 이미지, 레이아웃, 뷰 중 어떤 이름을 찾지 못함 |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | 저장된 예약을 쓰지 못함 |
| 14 | `NTK_NOTIFICATION_ERROR_SERVICE_START_NOT_ALLOWED` | Android가 진행 상황 포어그라운드 서비스의 시작이나 연결을 거부함 |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | 어떤 설정 화면도 열 수 없었음 |

`ntk_android_init`은 `ntk_android_error`를 반환합니다. `NONE`(0), `INVALID_PARAMETER`(1, `env` 또는 `context`가 `NULL`), `CLASS_NOT_FOUND`(2, AAR의 클래스가 없거나 R8이 이름을 바꿈. 재시도해도 해결되지 않습니다), `JNI_FAILURE`(3, 일시적. 나중에 다시 호출합니다. 자세한 내용은 logcat 태그 `ntk`에 있습니다), `IN_PROGRESS`(4, 다른 스레드가 초기화 중. 나중에 다시 호출합니다)입니다.

| Kotlin API | C ABI |
|---|---|
| `AndroidNotificationManager.getInstance` | -(함수는 매니저가 필요 없습니다) |
| `LibraryRuntime.ensureInitialized` | `ntk_android_init` / `ntk_android_is_initialized` |
| `NotificationChannel` | `ntk_notification_channel_create`와 9개의 세터 |
| `AndroidNotificationCommand` | `ntk_notification_content_create`와 그 세터 |
| `NotificationEventIntents` | `ntk_notification_content_set_tap` / `_add_action` / `_add_view_click` / `_set_dismiss_event` / `_set_full_screen` / `_add_data` |
| `show` / `update` | `ntk_notification_show` / `ntk_notification_update` |
| `cancel` / `cancelAll` | `ntk_notification_remove` / `ntk_notification_remove_all` |
| `createChannel` / `deleteChannel` | `ntk_notification_create_channel` / `ntk_notification_delete_channel` |
| `schedule` / `cancelScheduled` / `cancelAllScheduled` / `isScheduled` | `ntk_notification_schedule` / `_cancel_scheduled` / `_cancel_all_scheduled` / `_is_scheduled` |
| `startProgress` / `updateProgress` / `completeProgress` / `stopProgress` | `ntk_notification_start_progress` / `_update_progress` / `_complete_progress` / `_stop_progress` |
| `hasPermission` / `areNotificationsEnabled` / `canScheduleExactAlarms` | `ntk_notification_has_permission` / `_are_enabled` / `_can_schedule_exact_alarms` |
| `requestPermission` / `cancelPermissionRequest` | `ntk_notification_request_permission` / `ntk_notification_cancel_permission_request` |
| `openSettings` | `ntk_notification_open_settings_async`(포어그라운드 Activity에서) |
| `interactions` / `shown` | `ntk_notification_add_interaction_listener` / `ntk_notification_add_shown_listener` |
| `EventHub.Registration.remove` | `ntk_notification_listener_remove` |

C ABI에 없는 것: `createChannels`, `getActive`, `restoreScheduled`, Media·DecoratedMediaCustomView·Call 스타일, `largeIconBitmap`, 자체 `PendingIntent`, 통화 포어그라운드 서비스입니다.

---

## iOS

iOS 18.0 이상의 로컬 알림입니다. iOS 라이브러리 2.0.0은 하나의 구현 위에 두 가지 공개 API를 제공하며, 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | 산출물 |
|---|---|---|---|
| Swift API | `IosNotificationManager` | `import IosLibrary` | `ios-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `ios-native-toolkit-capi-2.0.0.xcframework`(`ios-native-toolkit-2.0.0.xcframework`와 함께 사용) |

C ABI는 이 섹션 끝의 [C ABI](#c-abi-1)에서 설명합니다. 1.x에서 옮겨 오는 경우 [1.x에서 바뀐 점](#1x에서-바뀐-점-1)과 [iOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#ios-라이브러리를-200으로-마이그레이션)을 읽어 주십시오.

### IosNotificationManager

- `IosNotificationManager.shared`는 프로세스에 하나뿐인 매니저입니다. `Sendable`이며, 따로 적혀 있지 않은 한 모든 메서드는 어느 스레드에서든 호출할 수 있습니다.
- 이벤트(탭, 액션 버튼, 답장)와 앱이 포어그라운드에 있는 동안의 알림 표시는 시스템의 알림 delegate를 통해 전달됩니다. 따라서 앱 실행 시 `IosNotificationManager.installDelegate()`가 필요합니다([설정](#설정-1) 참조). 표시, 예약, 목록, 삭제, 배지, 카테고리, 권한은 delegate 없이도 동작합니다.
- 모든 `completion`은 메인 스레드에서 정확히 한 번 호출되며, 호출 안에서 호출되는 일은 없습니다. completion 타입은 `@MainActor @Sendable`이므로 SwiftUI 뷰에 작성한 클로저에서 뷰의 상태를 그대로 사용할 수 있습니다.
- 각 작업은 `(isSuccess, errorMessage)`와 같은 1.x의 콜백 형식을 유지합니다. `errorMessage`는 `NotificationError`의 고정된 영어 설명입니다. 각 작업에는 같은 이름의 `async` 형식도 있습니다. `show`, `update`, `schedule`, `setBadgeCount`, `requestPermission(options:presenter:)`, `openNotificationSettings(presenter:)`는 `async throws`입니다. `getScheduled`, `getDelivered`, `hasPermission`, `authorizationStatus`, `registerCategory`, `removeCategory`는 `async`이며 오류를 던지지 않습니다.
- 라이브러리는 자신이 추가하는 모든 알림의 userInfo에 키 `com.jonghyunkim.nativetoolkit`을 넣어 자신의 알림을 다른 알림과 구별합니다. 이 키를 사용하는 앱의 userInfo는 거부되며(`reservedUserInfoKey`), 라이브러리가 돌려주는 모든 userInfo에서 이 키는 제거됩니다.
- 알림 권한이 없으면 시스템은 `show`, `update`, `schedule`에 성공을 보고하지만 아무것도 보관하지 않습니다. 대기 중인 요청은 남지 않으며, 권한이 허용되기 전에 예약한 알림이 나중에 발생하지도 않습니다. 먼저 `authorizationStatus` 또는 `hasPermission`을 확인해 주십시오. 샘플 앱은 이 호출들 전에 매번 `hasPermission`을 확인합니다. C ABI는 이 확인을 스스로 합니다([C ABI](#c-abi-1) 참조).
- `setup()`, `onActionReceived`, `onTextInputActionReceived`, `NotificationPermissionHelper`는 동작이 그대로 남아 있지만 사용 중단(deprecated)되었습니다. 이 페이지에서는 각각을 대신하는 API를 사용합니다.

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager.png" alt="Example_IosNotificationManager" width="400" />
</p>

---

### 1.x에서 바뀐 점

| 1.x | 2.0.0 |
|---|---|
| `IosNotificationManager.setup()` | 메인 스레드에서, 실행이 끝나기 전에 `IosNotificationManager.installDelegate()`를 호출합니다. `setup()`은 사용 중단되었으며 이를 호출합니다. 다른 스레드에서는 아무것도 설치하지 않습니다 |
| 매니저가 `UNUserNotificationCenterDelegate`였고 앱의 delegate를 대체했음 | 내부 delegate가 그보다 먼저 설정된 delegate를 보관하고, 라이브러리의 것이 아닌 알림을 그 delegate로 전달합니다([다른 알림과 이전 delegate](#다른-알림과-이전-delegate) 참조) |
| `onActionReceived` / `onTextInputActionReceived` | `responses`의 리스너([알림 이벤트](#알림-이벤트) 참조). 기존 리시버도 리스너와 함께 호출됩니다. 둘 중 하나만 사용해 주십시오 |
| `openSettingsFor`가 설정 앱의 앱 페이지를 열었음 | 요청은 `settingsRequests`로 전달됩니다. 라이브러리는 아무것도 열지 않습니다 |
| 어떤 userInfo든 그대로 전달되었음 | 키 `com.jonghyunkim.nativetoolkit`은 예약되어 있으며, 모든 값은 속성 목록(property list) 값이어야 합니다([userInfo 확인](#userinfo-확인) 참조) |
| `NotificationError`의 케이스가 시스템 `Error`를 가지고 있었음 | 안정된 케이스가 되었습니다. 시스템 실패는 `FailureDetail`(도메인과 코드)을 가집니다. `attachmentLoadFailed(_:)`는 `attachmentLoadFailed(identifier:detail:)`가 되었고, `addRequestFailed(_:)`와 `setBadgeCountFailed(_:)`는 `FailureDetail`을 가집니다. 삭제: `permissionNotDetermined`, `attachmentInvalidURL`, `unknown(_:)`. 추가: `authorizationFailed(_:)`, `reservedUserInfoKey`, `invalidUserInfo`, `invalidTrigger`, `notForeground`, `openSettingsFailed`, `delegateNotInstalled`([오류 케이스](#오류-케이스) 참조) |
| `registerCategory(_:)`가 카테고리가 등록되기 전에 반환되었음 | 변경은 호출 순서대로 적용되며, 같은 식별자의 카테고리는 대체됩니다. 선택적인 `completion`은 변경 후에 옵니다 |
| 1.x가 예약하거나 표시한 알림 | 이전처럼 목록에 나오고 취소할 수 있으며, userInfo도 바뀌지 않습니다. 탭은 `responses`로 전달됩니다. 단, `installDelegate()` 전에 설정된 delegate가 `didReceive`를 구현하고 있으면 그 delegate로 전달됩니다 |

iOS 라이브러리 2.0.0의 그 밖의 변경(`async` 컨텍스트에서 `await`가 필요해지는 호출 등)은 [iOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#ios-라이브러리를-200으로-마이그레이션)에 있습니다.

---

### 설정

`ios-native-toolkit-2.0.0.xcframework`를 앱 타깃에 추가하고(Embed & Sign) `import IosLibrary`를 작성합니다. Xcode 26.3 이상으로 빌드해 주십시오.

#### delegate 설치

`installDelegate()`는 라이브러리의 `UNUserNotificationCenter` delegate를 설치합니다. 라이브러리는 앱이 포어그라운드에 있는 동안 자신의 알림을 표시하고 사용자의 응답을 받기 위해 이 delegate가 필요합니다.

- **메인 스레드 전용입니다.** 다른 스레드에서는 `.notMainThread`를 반환하고 아무것도 바꾸지 않습니다. 동기식이며 기다리지 않고, `.installed`를 반환합니다(delegate가 이미 설치되어 있던 경우도 마찬가지입니다).
- **실행이 끝나기 전에 호출합니다.** `application(_:didFinishLaunchingWithOptions:)`가 반환되기 전이나 `scene(_:willConnectTo:options:)` 안에서 호출해 주십시오. SwiftUI 앱에서는 `App.init`과 `UIApplicationDelegateAdaptor`의 `application(_:didFinishLaunchingWithOptions:)` 모두 사용할 수 있습니다. 시스템은 앱을 실행한 응답(콜드 스타트 시의 탭)을 실행 처리가 반환되는 시점에 설정된 delegate에만 전달합니다. 나중에 설치해도 라이브러리는 동작하지만 그 응답은 잃게 됩니다.
- **설치하지 않으면** 앱이 포어그라운드에 있는 동안 라이브러리의 알림이 표시되지 않고, 이벤트도 전달되지 않습니다. `responses.addListener`, `settingsRequests.addListener`, `launchResponse()`는 `NotificationError.delegateNotInstalled`를 던집니다.
- **그보다 먼저 설정된 delegate**(앱 자신의 것이나 다른 컴포넌트의 것)는 이전 delegate가 되며, 라이브러리의 것이 아닌 알림을 받습니다([다른 알림과 이전 delegate](#다른-알림과-이전-delegate) 참조). 앱 자신의 delegate는 `installDelegate()`를 호출하기 전에 설정해 주십시오. `UNUserNotificationCenter`가 delegate를 보관하는 것과 마찬가지로 라이브러리는 이전 delegate를 약한 참조로 보관합니다. 앱에서 그 delegate에 대한 강한 참조를 유지해 주십시오. 유지하지 않으면 해제되며, 그 delegate가 받아야 할 알림은 라이브러리가 처리합니다.
- **나중에 `UNUserNotificationCenter.current().delegate`를 바꾸지 마십시오.** 라이브러리는 경고를 로그에 남길 뿐이며, 이벤트와 포어그라운드 표시는 멈춥니다. `installDelegate()`를 다시 호출하면 복구되며, 바꾼 객체가 유일한 이전 delegate가 됩니다. 이 일이 실행 후에 일어나면 콜드 스타트 시의 탭은 잃게 됩니다. 바꾼 객체가 라이브러리로 비동기로 전달하는 경우에는 `installDelegate()`를 다시 호출하지 마십시오(약속의 범위 밖입니다).
- `IosNotificationManager.isDelegateInstalled`는 이 프로세스에서 delegate가 설치되었는지를 알려 줍니다.

샘플 앱은 애플리케이션 delegate에서 설치합니다.

```swift
import IosLibrary
import SwiftUI
import UIKit

@main
struct MyApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate {
    private var responseRegistration: NotificationEventRegistration?
    private var settingsRegistration: NotificationEventRegistration?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        // 메인 스레드에서, 실행 처리가 반환되기 전에 호출합니다.
        IosNotificationManager.installDelegate()   // .installed. 메인 스레드가 아니면 .notMainThread
        // 앱을 실행한 응답이 리스너에 전달되도록 리스너도 여기서 추가합니다.
        addListeners()
        return true
    }
}
```

#### 실행 시 리스너 등록

`responses`는 본문 탭, 액션 버튼, 텍스트 입력 답장, 사용자 지정 닫기 액션(`.customDismissAction`을 가진 카테고리)에 대해 `NotificationResponseEvent`를 전달합니다. `settingsRequests`는 시스템이 앱 자체의 알림 설정을 표시하도록 요청할 때 `NotificationSettingsRequest`를 전달합니다([포어그라운드에서의 권한과 설정](#포어그라운드에서의-권한과-설정) 참조).

```swift
extension AppDelegate {
    func addListeners() {
        do {
            responseRegistration = try IosNotificationManager.shared.responses.addListener { event, _ in
                // event.notificationIdentifier, event.actionIdentifier, event.categoryIdentifier,
                // event.userText(답장 또는 nil), event.userInfo, event.isLaunchResponse
                if event.userText != nil {
                    // 텍스트 입력 답장.
                } else if event.actionIdentifier == UNNotificationDefaultActionIdentifier {
                    // 본문 탭.
                } else if event.actionIdentifier == UNNotificationDismissActionIdentifier {
                    // 닫힘(.customDismissAction을 가진 카테고리).
                } else {
                    // 액션 버튼: 샘플의 카테고리에서는 "open" 또는 "delete".
                }
            }
            settingsRegistration = try IosNotificationManager.shared.settingsRequests.addListener { request, _ in
                // 앱 자체의 알림 설정 화면을 표시합니다.
                // 설정 앱에서 온 요청이면 request.notificationIdentifier는 nil입니다.
            }
        } catch {
            // NotificationError.delegateNotInstalled: installDelegate()가 delegate를 설치하지 않았습니다.
        }
    }
}
```

`UNNotificationDefaultActionIdentifier`와 `UNNotificationDismissActionIdentifier`는 `import UserNotifications`로 사용할 수 있습니다.

- 리스너의 추가와 제거는 메인 액터에서 합니다. 리스너는 메인 액터에서 호출됩니다. 호출되는 시점은 시스템의 delegate 호출이 반환된 뒤, 라이브러리가 시스템의 완료 핸들러를 호출하기 전입니다.
- 모든 리스너가 모든 이벤트를 받습니다. 허브에 리스너가 없는 동안 허브는 최대 32개의 이벤트를 보관하며(오래된 것부터 버리고, 프로세스가 살아 있는 동안 보관합니다), 다음 리스너에게 `addListener` 안에서 도착한 순서대로 전달합니다. 따라서 실행 시 추가한 리스너는 앱을 실행한 탭을 받습니다.
- `event.userInfo`는 라이브러리의 키를 뺀 `[String: NotificationUserInfoValue]` 트리입니다. 이벤트의 설명(description)에는 답장의 길이와 userInfo 키의 개수만 표시됩니다.

---

### 권한

#### 알림 권한 요청

```swift
IosNotificationManager.shared.requestPermission { isSuccess, errorMessage in
    if isSuccess {
        // 허용됨
    } else {
        // 거부됨. errorMessage는 "Notification permission was denied."입니다. 대화상자는
        // 다시 표시되지 않으며, 사용자가 설정 앱에서 알림을 켭니다.
    }
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RequestPermission.png" alt="Example_IosNotificationManager_RequestPermission" width="400" />
</p>

이 형식은 1.x와 마찬가지로 앱이 포어그라운드에 있는지 확인하지 않고 `[.alert, .sound, .badge]`를 요청합니다. 거부와 실패를 구별하는 결과가 필요하거나 포어그라운드를 확인하려면 [포어그라운드에서의 권한과 설정](#포어그라운드에서의-권한과-설정)을 참조해 주십시오.

#### 권한 확인

```swift
IosNotificationManager.shared.hasPermission { hasPermission in
    // authorized와 provisional이면 true, 그 밖에는(ephemeral 포함) false
}
```

#### 인증 상태 가져오기

```swift
IosNotificationManager.shared.authorizationStatus { status in
    // .notDetermined / .denied / .authorized / .provisional / .ephemeral / .unknown
}
```

#### 알림 설정 열기

```swift
IosNotificationManager.shared.openNotificationSettings()
```

설정 앱에서 앱의 알림 설정 페이지를 열며, 열렸는지는 보고하지 않습니다. 보고가 필요하면 `openNotificationSettings(presenter:completion:)`를 사용합니다.

---

### 알림 표시

`NotificationContent`를 만들고 `show(content:trigger:completion:)`를 호출합니다. 트리거가 없으면 알림은 바로 전달됩니다. 요청의 식별자는 `content.id`이며, 같은 식별자의 새 요청은 이전 요청을 대체합니다.

#### 즉시 표시

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Immediate Notification",
    body: "Displayed now",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(content: content) { isSuccess, errorMessage in
    // errorMessage는 nil이거나 NotificationError의 고정된 영어 텍스트
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_ShowImmediate.png" alt="Example_IosNotificationManager_ShowImmediate" width="400" />
</p>

`content`는 `sending` 매개변수입니다. 호출 후에 사용하지 않는 값을 전달해 주십시오.

#### 첨부 파일 포함 즉시 표시

앱에 번들로 포함한 이미지 파일을 첨부합니다. 알림을 펼치면(길게 누르면) 보입니다.

```swift
guard let imageURL = Bundle.main.url(forResource: "app-icon-attachment", withExtension: "png") else { return }

let attachment = NotificationAttachment(identifier: "app-icon", fileURL: imageURL)
let content = NotificationContent(
    id: "sample-notification",
    title: "Immediate Notification with Attachment",
    body: "Displayed with app icon attachment",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"],
    attachments: [attachment]
)

IosNotificationManager.shared.show(content: content) { isSuccess, errorMessage in
    // 존재하지 않는 파일은 attachmentLoadFailed로 실패하며, 아무것도 추가되지 않습니다.
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_ShowImmediateWithAttachment.png" alt="Example_IosNotificationManager_ShowImmediateWithAttachment" width="400" />
</p>

이미지, 오디오, 동영상을 첨부할 수 있습니다. 라이브러리는 요청을 추가하기 전에 파일 URL의 파일이 존재하는지 확인합니다.

#### 시간 간격 트리거

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "5s Notification",
    body: "Will be shown after 5 seconds",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(5.0, repeats: false)
) { isSuccess, errorMessage in
    // ...
}
```

간격은 0보다 커야 하며, 반복할 때는 60초 이상이어야 합니다. 그 밖의 간격은 `invalidTrigger`로 실패하고 아무것도 추가되지 않습니다(그대로 전달하면 시스템이 프로세스를 종료시키기 때문입니다). `NotificationTrigger.isValid`로 미리 확인할 수 있습니다.

#### 캘린더 트리거

샘플 앱은 지금부터 1분 뒤에 알림을 발생시킵니다.

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Calendar Notification",
    body: "Will be shown in one minute",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)
let nextDate = Calendar.current.date(byAdding: .minute, value: 1, to: Date()) ?? Date()
let components = Calendar.current.dateComponents([.year, .month, .day, .hour, .minute, .second], from: nextDate)

IosNotificationManager.shared.show(
    content: content,
    trigger: .calendar(components, repeats: false)
) { isSuccess, errorMessage in
    // ...
}
```

#### 위치 정보 트리거

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Location Notification",
    body: "You arrived at Tokyo Station",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.show(
    content: content,
    trigger: .location(
        identifier: "tokyo-station",
        latitude: 35.6812,
        longitude: 139.7671,
        radius: 100,
        notifyOnEntry: true,
        notifyOnExit: false
    )
) { isSuccess, errorMessage in
    // 등록됨. 기기가 영역에 들어가면 알림이 발생합니다.
}
```

위치 트리거에는 위치 권한과 `Info.plist`의 위치 사용 설명이 필요합니다. 라이브러리는 위치 권한을 요청하지 않습니다.

---

### 업데이트, 취소, 삭제

```swift
let updated = NotificationContent(
    id: "sample-notification",
    title: "Updated Notification",
    body: "This content was updated",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "sample-notification"]
)

IosNotificationManager.shared.update(
    identifier: "sample-notification",
    content: updated,
    trigger: nil
) { isSuccess, errorMessage in
    // ...
}

// 대기 중인(예약된) 알림 취소
IosNotificationManager.shared.cancel(identifier: "sample-notification")

// 대기 중인 알림 전체 취소
IosNotificationManager.shared.cancelAll()

// 전달된 알림을 알림 센터에서 삭제
IosNotificationManager.shared.removeDelivered(identifier: "sample-notification")

// 전달된 알림을 알림 센터에서 전체 삭제
IosNotificationManager.shared.removeAllDelivered()
```

- `update`는 `identifier`의 대기 중인 요청을 삭제하고, 새 내용을 그 식별자로 추가합니다(대기 중인 것이 없었던 경우도 마찬가지입니다). `content.id`는 사용되지 않습니다. 검사에서 거부된 내용(userInfo, 트리거, 존재하지 않는 첨부 파일)이면 대기 중인 요청은 그대로 남습니다. 검사 후 시스템이 새 요청을 추가하지 않은 경우(`addRequestFailed`)에는 이전 요청이 이미 사라진 상태입니다.
- `cancel`과 `cancelScheduled`는 같은 작업입니다. 대기 중인 요청을 삭제하며, 전달된 알림은 그대로 둡니다. `cancelAll`과 `cancelAllScheduled`도 같습니다.
- `cancelAll`, `cancelAllScheduled`, `removeAllDelivered`는 앱의 다른 부분(다른 컴포넌트나 앱 자신의 코드)이 추가한 것도 삭제합니다.
- 삭제는 비동기로 실행됩니다. `removeDelivered`, `removeAllDelivered`, `cancelScheduled`, `cancelAllScheduled`는 선택적인 `completion`을 받습니다. 삭제 후에 알림을 추가하려면 그 `completion`에서 추가해 주십시오.

---

### 예약 알림

```swift
let content = NotificationContent(
    id: "scheduled-notification",
    title: "Scheduled Notification",
    body: "Scheduled in 10 seconds",
    categoryIdentifier: "sample-category",
    userInfo: ["source": "IosLibraryExample", "id": "scheduled-notification"]
)

IosNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(10.0, repeats: false),
    identifier: "scheduled-notification"
) { isSuccess, errorMessage in
    // ...
}
```

트리거는 필수이며, [알림 표시](#알림-표시)에서 보인 세 가지 중 어느 것이든 사용할 수 있습니다. 요청의 식별자는 `identifier`이며, `content.id`는 사용되지 않습니다.

#### 예약 취소

```swift
// 특정 예약 취소
IosNotificationManager.shared.cancelScheduled(identifier: "scheduled-notification")

// 모든 예약 취소
IosNotificationManager.shared.cancelAllScheduled()
```

---

### 조회

```swift
// 대기 중인(아직 전달되지 않은) 알림 요청
IosNotificationManager.shared.getScheduled { requests in
    let ids = requests.map { $0.identifier }.joined(separator: ", ")
}

// 알림 센터에 표시된 알림
IosNotificationManager.shared.getDelivered { notifications in
    let ids = notifications.map { $0.identifier }.joined(separator: ", ")
}
```

`ScheduledNotification`과 `ActiveNotification`은 식별자, 제목, 부제목, 본문, 카테고리 식별자를 가집니다(`ActiveNotification`은 전달 시각 `date`도 가집니다). 라이브러리의 키를 뺀 userInfo는 트리로 `userInfoValues`에 있으며, `userInfo`는 여기에서 1.x와 같이 읽을 수 있는 Foundation 딕셔너리를 만듭니다.

---

### 배지

```swift
// 배지 수 설정
IosNotificationManager.shared.setBadgeCount(1) { isSuccess, errorMessage in
    // ...
}

// 0이면 배지를 지움
IosNotificationManager.shared.setBadgeCount(0) { isSuccess, errorMessage in
    // ...
}
```

---

### 카테고리와 액션

카테고리는 `categoryIdentifier`로 그 카테고리를 지정한 알림에 액션 버튼과 텍스트 입력을 추가합니다.

#### 카테고리 등록

```swift
let category = NotificationCategory(
    identifier: "sample-category",
    actions: [
        NotificationAction(
            identifier: "open",
            title: "Open",
            options: [.foreground]
        ),
        NotificationAction(
            identifier: "delete",
            title: "Delete",
            options: [.destructive]
        )
    ],
    textInputActions: [
        TextInputNotificationAction(
            identifier: "reply",
            title: "Reply",
            buttonTitle: "Send",
            textInputPlaceholder: "IosLibraryExample reply"
        )
    ],
    options: [.customDismissAction]
)

IosNotificationManager.shared.registerCategory(category)
```

`categoryIdentifier: "sample-category"`를 지정한 알림을 표시하고 길게 누르면 액션이 보입니다.

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_Category.png" alt="Example_IosNotificationManager_Category" width="400" />
</p>

- 액션 탭과 답장은 이벤트로 전달됩니다([실행 시 리스너 등록](#실행-시-리스너-등록) 참조). `actionIdentifier`는 `"open"`, `"delete"`, `"reply"` 중 하나이며, 답장은 `userText`를 가집니다.
- 카테고리 변경은 호출 순서대로 하나씩 적용됩니다. 카테고리를 등록하면 같은 식별자의 카테고리가 대체됩니다.
- `NotificationCategoryOptions.allowAnnouncement`는 사용 중단되었으며 효과가 없습니다(iOS 15부터 시스템이 무시합니다).

등록 직후에 그 카테고리를 사용하는 알림을 보내려면, 카테고리가 등록된 뒤에 호출되는 `completion`에서 보내 주십시오.

```swift
IosNotificationManager.shared.registerCategory(category) {
    // 등록됨. 이제부터 보내는 알림에는 액션이 표시됩니다.
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RegisterCategoryWithCompletion.png" alt="Example_IosNotificationManager_RegisterCategoryWithCompletion" width="400" />
</p>

#### 카테고리 삭제

```swift
IosNotificationManager.shared.removeCategory(identifier: "sample-category")
```

`removeCategory`도 선택적인 `completion`을 받습니다.

---

### 알림 이벤트

샘플 앱의 "Swift API (2.0.0)" 섹션에서 이벤트 허브를 시험할 수 있습니다. 리스너 자체는 실행 시 추가합니다([실행 시 리스너 등록](#실행-시-리스너-등록) 참조).

#### 리스너 추가와 제거

허브에는 리스너를 몇 개든 등록할 수 있습니다. 나중에 리스너를 제거하려면 `NotificationEventRegistration`을 보관해 주십시오. 버려도 리스너는 제거되지 않습니다.

```swift
// 메인 액터에서.
do {
    secondRegistration = try IosNotificationManager.shared.responses.addListener { event, registration in
        // 첫 번째 리스너와 마찬가지로 모든 응답에서 호출됩니다.
        // 여기서 registration.remove()를 호출하면 이 리스너를 그 안에서 멈출 수 있습니다.
    }
} catch {
    // NotificationError.delegateNotInstalled
}

// 나중에:
secondRegistration?.remove()   // 바로 제거됩니다. 두 번째 호출은 아무것도 하지 않습니다
secondRegistration = nil
```

보관된 이벤트는 리스너가 없는 동안 처음 추가된 리스너에게 한 번만 전달됩니다. 다른 리스너가 등록되어 있는 동안 추가한 리스너는 추가된 뒤에 도착한 이벤트만 받습니다.

#### 실행 시 응답

`launchResponse()`는 앱을 실행한 응답을 `isLaunchResponse`를 설정해 반환하며, 없으면 `nil`을 반환합니다.

```swift
// 메인 액터에서.
do {
    if let event = try IosNotificationManager.shared.launchResponse() {
        // event.notificationIdentifier, event.actionIdentifier, event.isLaunchResponse == true
    } else {
        // (아직) 없음
    }
} catch {
    // NotificationError.delegateNotInstalled
}
```

- 실행 시 응답이란 앱을 포어그라운드로 가져오는, 프로세스의 첫 번째 응답(본문 탭 또는 `.foreground`를 가진 액션) 중 앱이 처음 활성화되기 전에 도착하여 라이브러리가 처리한 것입니다. 이전 delegate로 전달된 응답은 실행 시 응답이 되지 않습니다.
- 앱이 처음 활성화될 때까지는 `nil`이 나중에 응답으로 바뀔 수 있습니다. 그 뒤로는 결과가 바뀌지 않습니다. 앱이 이미 활성화된 상태에서 delegate가 처음 설치된 경우에는 `nil`입니다.
- 같은 응답은 `isLaunchResponse`가 설정된 상태로 `responses`의 리스너에도 전달됩니다. 처리는 한 곳에서만 해 주십시오. 확실한 쪽은 리스너입니다.
- 백그라운드 액션으로 앱이 실행된 직후 사용자가 앱을 포어그라운드로 가져오면, 그 액션이 실행 시 응답으로 취급될 수 있습니다.

#### 다른 알림과 이전 delegate

라이브러리는 자신의 알림(userInfo에 라이브러리의 키가 있는 것)을 직접 처리하며, 이전 delegate에 보여 주지 않습니다. 키가 없는 알림(앱 자신의 것, 다른 컴포넌트의 것, 푸시 알림, 라이브러리의 1.x가 추가한 것)은 이전 delegate가 해당 delegate 메서드를 구현하고 있으면 그 delegate로 갑니다. 구현하지 않았으면 라이브러리가 자신의 알림과 같이 처리합니다.

| delegate 메서드 | 이전 delegate가 구현함 | 이전 delegate가 없거나 구현하지 않음 |
|---|---|---|
| `willPresent` | 표시 방법은 이전 delegate가 정합니다 | `foregroundPresentationOptions`(기본값 `[.banner, .list, .sound, .badge]`)로 표시됩니다 |
| `didReceive` | 이전 delegate로 갑니다. 라이브러리 이벤트는 없습니다 | `responses`로 전달됩니다 |
| `openSettingsFor` | 이전 delegate로 갑니다(설정 앱에서 온 요청도 마찬가지입니다) | `settingsRequests`로 전달됩니다 |

따라서 자체 delegate가 없는 앱에서는 업데이트 전에 1.x가 예약한 알림과 앱 자신의 알림이 1.x와 마찬가지로 포어그라운드에서 표시되고, 그 탭은 `responses`로 전달됩니다. 자체 delegate가 `didReceive`를 구현하는 앱에서는 그 탭이 그 delegate로 갑니다.

`IosNotificationManager.shared.foregroundPresentationOptions`는 라이브러리가 처리하는 알림을 앱이 포어그라운드에 있는 동안 어떻게 표시할지 설정합니다.

---

### 오류와 async 형식

#### userInfo 확인

`show`, `update`, `schedule`은 먼저 userInfo를 확인합니다. 예약된 키를 사용하거나 속성 목록 값(문자열, 숫자, 불리언, 날짜, 데이터, 배열, 문자열 키 딕셔너리)이 아닌 값을 담고 있으면 아무것도 추가하지 않습니다(`update`는 아무것도 삭제하지 않습니다). 샘플 앱은 `async` 형식으로 이를 보여 줍니다.

```swift
let content = NotificationContent(
    id: "sample-notification",
    title: "Reserved Key",
    body: "Never shown",
    categoryIdentifier: "sample-category",
    userInfo: ["com.jonghyunkim.nativetoolkit": 1]
)

Task {
    do {
        try await IosNotificationManager.shared.show(content: content, trigger: nil)
    } catch let error as NotificationError {
        // 여기서는 .reservedUserInfoKey. URL(string: "https://example.com")! 같은 값은
        // .invalidUserInfo로 실패합니다.
    } catch {
        // 여기에는 오지 않습니다. IosNotificationManager가 던지는 것은 NotificationError뿐입니다. 형식을
        // 지정하지 않은 throws인 것은 유스케이스가 앱 자체의 NotificationRepository도 받기 때문입니다.
    }
}
```

`async` 형식은 던지는 오류의 타입을 지정하지 않고 `async throws`로 선언되어 있지만, 라이브러리가 던지는 것은 `NotificationError`뿐입니다. 트리거 없이 `async` 형식을 선택하려면 `trigger: nil`을 작성합니다. `show(content:)`만 쓰면 콜백 형식이 됩니다.

#### 포어그라운드에서의 권한과 설정

`requestPermission(options:presenter:completion:)`과 `openNotificationSettings(presenter:completion:)`는 `PresenterSelection`을 받으며, 타입이 있는 결과를 보고합니다.

| `presenter` | `requestPermission` | `openNotificationSettings` |
|---|---|---|
| `.firstActiveScene` | 1.x 형식과 마찬가지로 바로 요청합니다 | 1.x 형식과 마찬가지로 바로 엽니다 |
| `.foreground`, `.viewController(_:)` | 먼저 상태를 읽습니다. 상태가 정해져 있으면 아무것도 요청하지 않고 그 상태로 응답합니다(`authorized`, `provisional`, `ephemeral`은 `true`). `notDetermined`이면 앱이 포어그라운드에 없는 동안에는 `notForeground`로 실패하고(대화상자는 표시되지 않습니다), 그 밖에는 요청합니다 | 앱이 포어그라운드에 없는 동안에는 `notForeground`로 실패하고, 그 밖에는 엽니다 |

```swift
// async 형식: 허용되면 true, 거부되면 false(거부는 오류가 아닙니다).
Task {
    do {
        let granted = try await IosNotificationManager.shared.requestPermission(
            options: [.alert, .sound, .badge, .providesAppNotificationSettings],
            presenter: .foreground
        )
    } catch let error as NotificationError {
        // .notForeground, 또는 요청 자체가 실패했을 때는 .authorizationFailed(detail)
    } catch {
    }
}

// C ABI가 사용하는 것과 같은 콜백 형식.
IosNotificationManager.shared.openNotificationSettings(presenter: .foreground) { result in
    // 시스템이 페이지를 열면 .success(()). 그 밖에는 .failure(.notForeground) 또는
    // .failure(.openSettingsFailed). 보통 앱이 백그라운드로 옮겨진 뒤에 옵니다.
}
```

<p align="center">
    <img src="images/ios/notification/Example_IosNotificationManager_RequestPermissionWithAppSettings.png" alt="Example_IosNotificationManager_RequestPermissionWithAppSettings" width="400" />
</p>

- 시스템이 앱 자체의 알림 설정을 표시하라는 요청(`settingsRequests`)을 보내는 것은 `.providesAppNotificationSettings`를 요청한 앱뿐입니다. 이때 설정 앱은 알림 페이지에 앱 설정으로 가는 링크를 표시합니다.
- `.foreground`나 `.viewController(_:)`에서는 권한이 이미 정해진 앱에 다시 요청하지 않으므로, 나중에 추가한 옵션(`.providesAppNotificationSettings` 등)은 요청되지 않습니다. 모든 옵션을 첫 요청에 넣거나 `.firstActiveScene`으로 요청해 주십시오.
- `.viewController { [weak self] in self }`는 포어그라운드 씬을 찾는 대신 앱의 뷰 컨트롤러를 확인합니다.

#### 오류 케이스

`NotificationError`의 케이스입니다. `errorDescription`은 고정된 영어 문장이며, 콜백 형식의 `errorMessage`로도 전달됩니다.

| 케이스 | 조건 |
|---|---|
| `permissionDenied` | `requestPermission`의 1.x 콜백 형식이 거부를 이 텍스트로 보고합니다. 던지는 것은 사용 중단된 `NotificationPermissionHelper`뿐입니다 |
| `attachmentLoadFailed(identifier:detail:)` | 첨부 파일을 만들 수 없었거나 그 파일이 존재하지 않음(`NSCocoaErrorDomain`, `NSFileReadNoSuchFileError`) |
| `addRequestFailed(_:)` | 시스템이 요청을 추가하지 않음(`show`, `update`, `schedule`) |
| `setBadgeCountFailed(_:)` | 시스템이 배지 수를 설정하지 않음 |
| `authorizationFailed(_:)` | 권한 요청 자체가 실패함(거부가 아님) |
| `reservedUserInfoKey` | userInfo가 키 `com.jonghyunkim.nativetoolkit`을 사용함 |
| `invalidUserInfo` | userInfo에 속성 목록 값이 아닌 값이 있음 |
| `invalidTrigger` | 시간 간격이 0 이하이거나, 반복 시 60 미만 |
| `notForeground` | 앱이 포어그라운드에 없는 동안의 `.foreground` 또는 `.viewController(_:)` |
| `openSettingsFailed` | 시스템이 설정 페이지를 열지 않음 |
| `delegateNotInstalled` | `installDelegate()` 전의 리스너 또는 `launchResponse()` |

`FailureDetail`은 시스템이 보고한 `NSError`의 도메인과 코드를 가집니다. 라이브러리는 라이브러리 에볼루션을 켜고 빌드되어 케이스가 추가될 수 있습니다. `NotificationError`에 대한 `switch`에는 `@unknown default`를 작성해 주십시오.

---

### C ABI

- C에서, 그리고 C 라이브러리를 호출할 수 있는 언어(C#, Rust, Dart, Go 등)에서 같은 알림을 사용하기 위한 API입니다. 함수는 `ios-native-toolkit-capi-2.0.0.xcframework`의 `IosLibraryCApi.framework`에 있으며, Swift API를 호출합니다. `ios-native-toolkit-capi-2.0.0.xcframework`와 `ios-native-toolkit-2.0.0.xcframework`를 모두 앱 타깃에 추가해 주십시오(Embed & Sign). 헤더는 `<NativeToolkitC/Common.h>`와 `<NativeToolkitC/Notification.h>`입니다(프레임워크에서는 `<IosLibraryCApi/NativeToolkitC/Notification.h>`. `dist/1.15.0/ios/include/NativeToolkitC/`에도 있습니다). Objective-C는 `@import IosLibraryCApi;`로 프레임워크의 모듈을 가져올 수 있습니다. 요건과 XCFramework를 추가하는 절차는 매뉴얼 상단의 [지원 플랫폼: iOS](index.ko.md#지원-플랫폼-ios실기기-arm64--simulator-arm64-x86_64)에, 모든 기능에 공통되는 규칙은 마찬가지로 매뉴얼 상단의 [C ABI](index.ko.md#c-abi-1)에 있습니다.
- **delegate.** 이벤트와 포어그라운드 표시에는 `ntk_notification_install`이 필요합니다. [delegate 설치](#delegate-설치)의 `installDelegate()`와 마찬가지로, 호스트의 네이티브 코드(애플리케이션 delegate, 또는 `scene:willConnectToSession:options:`의 씬 delegate)가 실행이 끝나기 전에 메인 스레드에서 호출합니다. 메인 스레드에서 호출해야 하는 함수는 이것뿐입니다. 다른 스레드에서는 바로 `NTK_NOTIFICATION_ERROR_WRONG_THREAD`를 반환하고 아무것도 하지 않습니다. `UIApplicationMain` 전에 호출하는 것은 계약 범위 밖입니다. C ABI와 Swift API는 같은 delegate를 설치하므로 어느 쪽을 호출해도, 둘 다 호출해도 됩니다. 설치될 때까지 두 `_add_*_listener` 함수와 `ntk_notification_get_launch_response_async`는 `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`를 반환합니다. 다른 함수는 동작합니다. 이전 delegate의 규칙은 [다른 알림과 이전 delegate](#다른-알림과-이전-delegate)와 같습니다.
- **스레드.** 그 밖의 모든 함수는 어느 스레드에서든 호출할 수 있으며, 메인 스레드를 기다리는 함수는 없습니다. 완료, 이벤트, 받아들여진 호출의 `release`는 메인 스레드에서 호출되며, 호출을 메인 스레드에서 한 경우 그 호출 안에서 호출되는 일은 없습니다. 다른 스레드에서 호출하면 완료가 함수가 반환되기 전에 올 수 있으므로 완료는 `user_data`로 대응시켜 주십시오.
- **`release`.** 콜백을 받는 함수가 `NTK_NOTIFICATION_ERROR_NONE`을 반환하면 받아들여졌다는 뜻입니다. 그러면 콜백은 프로세스가 살아 있는 동안 정확히 한 번 오고, 그 뒤에 `release`(`NULL`이 아니면)가 옵니다. 그 밖의 값은 거부를 뜻합니다. 콜백은 호출되지 않으며, `release`는 함수가 반환되기 전에 호출한 스레드에서 이미 호출되었습니다. `NULL` 콜백은 거부됩니다.
- **내용 빌더**(`ntk_notification_content`)는 Swift API의 기본값(기본 사운드, 배지 없음)에서 시작하고, 세터가 받은 것을 복사합니다. 스레드 안전하지 않습니다. 세터에 `NULL` 문자열을 전달하면 기본값으로 돌아갑니다. 작업은 내용을 복사하므로 호출이 반환된 뒤에 내용을 해제하거나 바꿔도 됩니다. `_free(NULL)`은 아무것도 하지 않습니다.
- **구조체.** 0으로 채우고 `struct_size`에 구조체의 `sizeof`를 설정한 것이 기본값이며, `reserved` 필드는 0이어야 합니다. `ntk_notification_trigger`에서 0은 반복하지 않는 `TIME_INTERVAL` 트리거로, 영역에 들어갈 때 알리고(`not_notify_on_entry`가 0) 나갈 때는 알리지 않습니다(`notify_on_exit`가 0). 다만 `interval_seconds`의 0은 거부되므로 사용하는 종류의 필드를 설정해 주십시오. `ntk_notification_action`에서 0은 SF Symbol 없음, 옵션 없음입니다. `ntk_notification_category`에서는 옵션 없음, 액션 없음, 텍스트 입력 액션 없음입니다. 식별자와 제목, 텍스트 입력 액션의 버튼 제목과 플레이스홀더는 필수입니다. `NULL`은 거부되지만 제목은 빈 문자열이어도 됩니다. 범위를 벗어난 값, 알 수 없는 비트, 필요한 곳의 빈 식별자, 잘못된 `struct_size`는 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다. 불리언은 `int32_t`입니다.
- **문자열**은 NUL로 끝나는 UTF-8이며 엄격하게 확인됩니다. 잘못된 UTF-8은 `INVALID_PARAMETER`입니다. 반환되는 텍스트는 UTF-8이며, 잘못된 서로게이트와 U+0000은 U+FFFD로 바뀌고, 핸들이 해제될 때까지 유효합니다. `out_size`는 `NULL`이어도 됩니다.
- **권한 확인.** Swift API와 달리 `ntk_notification_show_async`, `_update_async`, `_schedule_async`는 먼저 권한을 읽습니다. 상태가 authorized, provisional, ephemeral 중 어느 것도 아니면 `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED`로 완료되며 아무것도 추가하지 않습니다. 확인 직후에 바뀐 상태는 잡지 못합니다.
- **포어그라운드.** `ntk_notification_request_permission_async`(상태가 정해지지 않은 동안)와 `ntk_notification_open_settings_async`는 앱이 포어그라운드에 있어야 합니다. 백그라운드에서 호출하면 받아들여진 뒤 `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND`로 완료됩니다. 이 함수들은 [포어그라운드에서의 권한과 설정](#포어그라운드에서의-권한과-설정)의 `.foreground` 형식과 같이 동작합니다.
- **`system_code`**와 `ntk_last_system_code()`는 iOS에서 항상 0입니다.
- **콜백은 예외를 던지면 안 됩니다**(C++나 C#의 예외, Rust의 panic이 콜백 밖으로 나가면 안 됩니다). 또한 메인 스레드를 오래 막으면 안 됩니다. 열거형은 값이 늘어날 수 있으므로 `default` 분기를 작성해 주십시오.

#### delegate 설치와 이벤트 수신

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* 메인 스레드에서 호출됩니다. 이벤트는 받는 쪽의 것입니다. 지금이든 나중이든 해제합니다. */
    ntk_notification_event_kind kind = ntk_notification_interaction_kind(event);
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* category_id = ntk_notification_interaction_category_id(event, NULL);   /* 카테고리가 없으면 "" */
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* TEXT_INPUT이 아니면 NULL */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* JSON 객체 */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    switch (kind) {
    case NTK_NOTIFICATION_EVENT_KIND_BODY_TAP:
        break;   /* action_id는 시스템의 기본 액션 식별자 */
    case NTK_NOTIFICATION_EVENT_KIND_ACTION:
        break;   /* 카테고리의 버튼: "open" 또는 "delete" */
    case NTK_NOTIFICATION_EVENT_KIND_DISMISS:
        break;   /* 닫힘(CUSTOM_DISMISS_ACTION을 가진 카테고리) */
    case NTK_NOTIFICATION_EVENT_KIND_TEXT_INPUT:
        break;   /* 답장: user_text(빈 답장이면 "") */
    default:
        break;
    }
    (void)user_data; (void)notification_id; (void)action_id; (void)category_id;
    (void)user_text; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* 시스템이 앱 자체의 알림 설정을 표시하도록 요청함. */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* 설정 앱에서 온 요청. */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* 지금은 없으면 NULL. 앱이 처음 활성화될 때까지는 나중에 나타날 수 있습니다. */
    if (error == NTK_NOTIFICATION_ERROR_NONE && response != NULL) {
        /* 같은 응답은 is_launch가 설정된 상태로 인터랙션 리스너에도 전달됩니다. */
    }
    (void)user_data; (void)system_code;
    ntk_notification_interaction_free(response);   /* NULL이면 아무것도 하지 않습니다 */
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 받아들여진 등록마다 마지막 콜백 뒤에 정확히 한 번 호출됩니다. */
    (void)user_data;
}

/* 호스트의 실행 코드에서, 메인 스레드에서 호출합니다: application:willFinishLaunchingWithOptions:,
   또는 반환되기 전의 application:didFinishLaunchingWithOptions:. */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* 메인 스레드가 아님. 아무것도 설치되지 않았습니다. */
}

/* 리스너도 실행 중에 추가합니다. 리스너가 없는 동안 도착한 최대 32개의 이벤트(앱을
   실행한 탭 포함)는 다음에 추가된 리스너에게 전달됩니다. */
ntk_notification_listener* interactions = NULL;
error = ntk_notification_add_interaction_listener(&on_interaction, NULL, &release_user_data, &interactions);
ntk_notification_listener* settings_requests = NULL;
error = ntk_notification_add_settings_request_listener(&on_settings_request, NULL, &release_user_data,
                                                       &settings_requests);
if (error == NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) {
    /* ntk_notification_install이 delegate를 설치하지 않았음. */
}

/* 아직 리스너를 등록할 수 없는 곳에서는 대신 실행 시 응답을 요청합니다. */
error = ntk_notification_get_launch_response_async(&on_launch_response, NULL, &release_user_data);

/* 더 이상 필요 없는 경우. 메인 스레드에서라면 이후 이벤트는 콜백에 전달되지 않습니다. 다른
   스레드에서라면 release_user_data까지 이벤트가 올 수 있습니다. 핸들은 이제 무효입니다. */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(settings_requests);
```

`action_id`는 원래의 식별자입니다. 카테고리 액션의 식별자이거나, `BODY_TAP`과 `DISMISS`에서는 시스템의 `com.apple.UNNotificationDefaultActionIdentifier`와 `com.apple.UNNotificationDismissActionIdentifier`입니다. userInfo JSON은 날짜를 ISO 8601 문자열로, 데이터를 Base64로, 유한하지 않은 값을 `null`로 담습니다. 라이브러리의 키는 제거됩니다.

#### 권한과 설정

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted는 1 또는 0. 거부는 NONE에 0입니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_NOT_FOREGROUND) {
        /* 아직 정해지지 않았고 앱이 포어그라운드에 없었음. 아무것도 표시되지 않았습니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* 요청 자체가 실패함. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_EPHEMERAL:
    case NTK_NOTIFICATION_STATUS_UNKNOWN:
    default:
        break;
    }
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_settings_opened(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* 시스템이 페이지를 열지 않음. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0은 ALERT, SOUND, BADGE를 요청합니다. 모든 옵션을 첫 요청에 넣어 주십시오. 상태가
   정해지면 시스템에 다시 요청하지 않으며, 요청은 현재 상태를 보고합니다
   (authorized, provisional, ephemeral은 1). */
uint32_t options = NTK_NOTIFICATION_AUTH_ALERT | NTK_NOTIFICATION_AUTH_SOUND | NTK_NOTIFICATION_AUTH_BADGE
                 | NTK_NOTIFICATION_AUTH_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 거부됨(알 수 없는 비트). on_permission은 호출되지 않으며, release_user_data는 이미 호출되었습니다. */
}

/* authorized와 provisional이면 1, 그 밖에는(ephemeral 포함) 0. */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* 설정 앱의 앱 페이지. 포어그라운드가 필요합니다. */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* iOS에서는 항상 0 */
```

설정 요청 리스너가 요청을 받는 것은 앱이 `NTK_NOTIFICATION_AUTH_PROVIDES_APP_SETTINGS`를 요청한 경우뿐입니다. 상태가 이미 정해진 앱(1.x에서 업데이트한 앱 등)은 이 함수로 이 옵션을 추가할 수 없습니다. 그런 경우 앱의 네이티브 코드가 `UNUserNotificationCenter`의 `requestAuthorization`을 직접 호출합니다.

#### 내용 빌더, 표시, 예약

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* 권한이 없음. 아무것도 추가되지 않았습니다(update는 아무것도 삭제하지 않았습니다). */
    } else if (error == NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED) {
        /* 첨부 파일을 만들 수 없었거나 그 파일이 존재하지 않음. */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* 시스템이 요청을 추가하지 않음. update 후에는 이전 요청이 사라진 상태입니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 내용: id(비어 있지 않은 것)와 제목은 필수입니다. */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, NULL);               /* NULL: 기본값(없음) */
ntk_notification_content_set_category(content, "sample-category");
/* null도 키 "com.jonghyunkim.nativetoolkit"도 포함하지 않는 JSON 객체. */
ntk_notification_content_set_user_info_json(content, "{\"source\":\"IosLibraryExample\",\"id\":\"sample-notification\"}");
ntk_notification_content_set_badge(content, -1);                    /* 0 이상. -1: 설정하지 않음 */
ntk_notification_content_set_sound(content, NTK_NOTIFICATION_SOUND_DEFAULT, NULL);  /* NAMED는 이름을 받습니다 */
ntk_notification_content_set_interruption_level(content, NTK_NOTIFICATION_INTERRUPTION_ACTIVE);
ntk_notification_content_set_thread(content, NULL);
ntk_notification_content_set_target_content(content, NULL);
ntk_notification_content_set_relevance_score(content, 0.5);         /* 0.0~1.0 */
ntk_notification_content_set_filter_criteria(content, NULL);

/* 지금: 트리거 없음. 요청의 식별자는 내용의 id입니다. */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* 5초 뒤. 0보다 크고, 반복할 때는 60 이상. */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.interval_seconds = 5.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);

/* 매일 9:00. 비트가 설정된 필드만 읽습니다. */
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_HOUR | NTK_NOTIFICATION_CALENDAR_MINUTE;
trigger.hour = 9;
trigger.minute = 0;
trigger.repeats = 1;
/* schedule: 식별자는 첫 번째 인수이며(내용의 id는 사용되지 않습니다), 트리거는 필수입니다. */
error = ntk_notification_schedule_async("scheduled-notification", content, &trigger, &on_done, NULL,
                                        &release_user_data);

/* 영역에 들어갈 때. 위치 권한과 Info.plist의 설명 문구가 필요합니다. */
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_LOCATION;
trigger.location_identifier = "tokyo-station";
trigger.latitude = 35.6812;
trigger.longitude = 139.7671;
trigger.radius = 100.0;
trigger.not_notify_on_entry = 0;   /* 0: 들어갈 때 알림 */
trigger.notify_on_exit = 0;
/* 다른 식별자를 사용합니다. 같은 식별자의 요청은 대기 중인 요청(위의 캘린더 요청)을 대체합니다. */
error = ntk_notification_schedule_async("scheduled-location", content, &trigger, &on_done, NULL,
                                        &release_user_data);
ntk_notification_content_free(content);

/* 대기 중인 요청 "sample-notification"을 대체합니다(없으면 추가합니다). NULL 트리거는 지금. */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}

/* 첨부 파일: file:// URL. 알림이 추가될 때 시스템이 파일을 옮기므로, 첨부 파일을
   가진 빌더는 한 번의 작업에만 쓸 수 있습니다. 두 번째 작업은
   ATTACHMENT_LOAD_FAILED로 실패합니다. */
ntk_notification_content* with_image = NULL;
if (ntk_notification_content_create("sample-notification", "Immediate Notification with Attachment", &with_image)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_add_attachment(with_image, "app-icon", "file:///path/to/app-icon-attachment.png");
    error = ntk_notification_show_async(with_image, NULL, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(with_image);
}
```

Swift API의 검사는 입구에서의 확인이 됩니다. 예약된 키, JSON `null`, 범위를 벗어난 시간 간격, 필드가 없는 캘린더 트리거, 잘못된 위치, `file://`이 아닌 첨부 파일 URL은 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다. 존재하지 않는 파일은 `NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED`로 완료됩니다.

#### 삭제와 목록

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* error가 NONE이 아니면 list는 NULL. 목록은 받는 쪽의 것입니다. 해제합니다. */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);        /* ""일 수 있음 */
        const char* subtitle = ntk_notification_list_subtitle_at(list, i, NULL);  /* NULL: 없음 */
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: 없음 */
        const char* category = ntk_notification_list_category_at(list, i, NULL);  /* ""일 수 있음 */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* 예약된 알림이면 0 */
        (void)identifier; (void)title; (void)subtitle; (void)body; (void)category; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* 삭제에는 실패 값이 없습니다. 삭제 후에 요청을 추가하려면 여기서 추가합니다. */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 대기 중인 요청과 전달된 알림. userInfo와 트리거는 포함하지 않습니다. */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* ""는 아무것도 삭제하지 않고 NONE으로 완료됩니다. */
error = ntk_notification_cancel_scheduled_async("scheduled-notification", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_async("sample-notification", &on_removed, NULL, &release_user_data);

/* 이 함수들은 호스트 앱이 직접 예약하거나 전달한 것도 삭제합니다. */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_async(&on_removed, NULL, &release_user_data);
```

#### 배지와 카테고리

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* 시스템이 배지 수를 설정하지 않음. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0이면 배지를 지움. 음수는 INVALID_PARAMETER. */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* 샘플의 카테고리: Open(포어그라운드), Delete(파괴적), Reply(텍스트 입력)와
   사용자 지정 닫기 액션. 배열의 모든 요소는 같은 struct_size를 가집니다. */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].identifier = "open";
actions[0].title = "Open";
actions[0].options = NTK_NOTIFICATION_ACTION_FOREGROUND;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].identifier = "delete";
actions[1].title = "Delete";
actions[1].sf_symbol_name = NULL;                 /* SF Symbol 이름 또는 NULL */
actions[1].options = NTK_NOTIFICATION_ACTION_DESTRUCTIVE;

ntk_notification_text_input_action reply;
memset(&reply, 0, sizeof reply);
reply.struct_size = (uint32_t)sizeof reply;
reply.identifier = "reply";
reply.title = "Reply";
reply.button_title = "Send";
reply.placeholder = "IosLibraryExample reply";

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.identifier = "sample-category";
category.options = NTK_NOTIFICATION_CATEGORY_CUSTOM_DISMISS_ACTION;
category.actions = actions;
category.action_count = 2;
category.text_input_actions = &reply;
category.text_input_action_count = 1;

/* 호출 순서대로 적용되며, 같은 식별자의 카테고리를 대체합니다. 콜백은 등록된 뒤에
   옵니다. 그 카테고리를 사용하는 알림은 거기서 보냅니다. */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* ""는 아무것도 삭제하지 않고 NONE으로 완료됩니다. */
error = ntk_notification_remove_category_async("sample-category", &on_done, NULL, &release_user_data);
```

`NTK_NOTIFICATION_CATEGORY_ALLOW_ANNOUNCEMENT`는 받아들여지지만, Swift API의 `allowAnnouncement`와 마찬가지로 효과가 없습니다.

#### 오류 값과 Swift API

`ntk_notification_error`입니다. 값 0~5는 iOS C ABI의 모든 기능에서 같은 의미입니다. 표에 없는 번호는 iOS에서 선언되지 않습니다.

| 값 | 이름 | 조건 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 성공. 콜백을 받는 함수에서는 받아들여짐 |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 잘못된 인수: `NULL`, 잘못된 UTF-8, 빈 식별자, 범위를 벗어난 값, 알 수 없는 비트, 잘못된 `struct_size` 또는 0이 아닌 `reserved`, JSON `null` 또는 예약된 키, `file://`이 아닌 첨부 파일 URL, 잘못된 트리거 |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | `ntk_notification_install`(또는 `installDelegate()`) 전의 리스너 또는 실행 시 응답 |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | 이 버전이 모르는 부분에 구조체가 0이 아닌 값을 가지고 있음 |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | 그 밖의 실패(자세한 내용은 로그에 있음) |
| 5 | `NTK_NOTIFICATION_ERROR_OUT_OF_MEMORY` | 모든 OS에서 선언됨. iOS에서는 반환되지 않음 |
| 8 | `NTK_NOTIFICATION_ERROR_NOT_FOREGROUND` | 앱이 포어그라운드에 없는 동안의 권한 요청(정해지지 않은 동안) 또는 설정 페이지 |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 권한이 없는 상태에서의 `show`, `update`, `schedule` |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | 시스템이 설정 페이지를 열지 않음 |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | 메인 스레드가 아닌 곳에서의 `ntk_notification_install`(그 반환값으로만) |
| 17 | `NTK_NOTIFICATION_ERROR_ATTACHMENT_LOAD_FAILED` | 첨부 파일을 만들 수 없었거나 그 파일이 존재하지 않음 |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | 시스템이 요청을 추가하지 않음 |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | 시스템이 배지 수를 설정하지 않음 |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | 권한 요청 자체가 실패함(거부가 아님) |

| Swift API | C ABI |
|---|---|
| `IosNotificationManager.shared` | -(함수는 매니저가 필요 없습니다) |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install` / - |
| `NotificationContent` | `ntk_notification_content_create`와 그 세터 |
| `NotificationTrigger` | `ntk_notification_trigger` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async` |
| `cancel`, `cancelScheduled` / `cancelAll`, `cancelAllScheduled` | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered` | `ntk_notification_remove_async` / `_remove_all_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async`(userInfo 없음) |
| `hasPermission` / `authorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .foreground)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings(presenter: .foreground)` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `responses` / `settingsRequests` | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `NotificationEventRegistration.remove()` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

C ABI에 없는 것: `foregroundPresentationOptions`, 권한 옵션 `.provisional`(그리고 `NTK_NOTIFICATION_AUTH_*` 비트에 없는 그 밖의 `UNAuthorizationOptions`), 연·월·일·시·분·초 이외의 `DateComponents` 필드(`weekday`나 `timeZone` 등)를 사용하는 캘린더 트리거, 권한 요청과 설정 페이지의 1.x 콜백 형식, `.firstActiveScene`과 `.viewController(_:)`, 목록으로 얻은 알림의 userInfo, 사용 중단된 리시버입니다.

---

## Windows

**패키지 앱**(MSIX)과 **비패키지 앱**(일반 Win32)을 모두 지원하는 토스트 알림입니다. Windows 11 이상이 필요합니다. Windows 라이브러리는 하나의 구현을 두 가지 공개 API로 제공하며, 샘플 앱은 C++ API를 사용합니다.

| API | 이름 | 헤더 | NuGet 패키지 |
|---|---|---|---|
| C++ API | `NativeToolkit::Notification` | `<NativeToolkit/Notification.h>` | `NativeToolkit` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `NativeToolkit.CApi` |

### NativeToolkit::Notification

- `Notification::Manager`는 프로세스의 알림 서비스입니다. Windows는 프로세스마다 활성화 핸들러를 하나만 등록하므로 `Manager`도 한 번에 하나만 존재합니다. 두 번째 `Create`는 `ErrorCode::NotSupported`로 실패합니다.
- 모든 작업은 동기이며 호출한 스레드를 블로킹합니다.
- 반환값은 `Notification::Result<T>`입니다. `has_value()`로 성공과 실패를 구분하고, 실패 시 `error()`는 `Notification::ErrorCode`와 OS의 원래 값인 `systemCode`를 가집니다.
- `Manager::Create`는 호출한 스레드를 MTA(다중 스레드 아파트먼트)로 만듭니다. MTA가 된 스레드에서는 STA가 필요한 `Clipboard::Session`을 만들 수 없으므로, 같은 스레드에서 둘 다 사용한다면 먼저 그 스레드를 STA로 초기화해 주세요.
- 비패키지 앱에서는 `SetBadge`, `RemoveById`, `GetAll`이 `ErrorCode::NotSupported`가 됩니다. 플랫폼이 패키지 앱에만 제공하는 기능이기 때문입니다.

---

### 설정

#### Package.appxmanifest(패키지 앱)

토스트 활성화를 사용하려면 `<Application>` 요소 안에 다음 확장을 추가합니다.

```xml
<Extensions>
  <com:Extension Category="windows.comServer">
    <com:ComServer>
      <com:ExeServer Executable="YourApp.exe"
                     DisplayName="Native Toolkit Notification Activator"
                     Arguments="----AppNotificationActivated:">
        <com:Class Id="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"
                   DisplayName="Toast Activator"/>
      </com:ExeServer>
    </com:ComServer>
  </com:Extension>
  <desktop:Extension Category="windows.toastNotificationActivation">
    <desktop:ToastNotificationActivation
        ToastActivatorCLSID="5F6A1B27-7C0B-4E1B-9070-6F1966502BAF"/>
  </desktop:Extension>
</Extensions>
```

CLSID는 사용하시는 매니페스트에 등록한 값으로 바꿔 주세요. 샘플 앱은 `5F6A1B27-7C0B-4E1B-9070-6F1966502BAF`를 사용합니다.

#### Manager 생성 패키지 앱

```cpp
#include <NativeToolkit/Notification.h>

#include <optional>

namespace Notification = NativeToolkit::Notification;

// 이 프로세스의 유일한 Manager입니다. 이동 전용이므로
// 생성한 화면보다 오래 사는 위치에 둡니다.
std::optional<Notification::Manager> g_manager;

void OnNotificationInvoked(Notification::ActivationArgs const& args)
{
    // OS가 고른 스레드에서 호출됩니다. UI를 다루기 전에 UI 스레드로 옮겨 주세요.
    // 아래 "활성화 핸들러"를 참고해 주세요.
}

Notification::ManagerOptions options;
// 사용자가 알림을 조작했을 때 호출됩니다. 비워 두면 활성화가 버려집니다.
options.onInvoked = &OnNotificationInvoked;
// 패키지(MSIX) 앱은 표시 이름과 아이콘이 필요하지 않습니다.
options.isPackaged = true;

auto created = Notification::Manager::Create(options);
if (created.has_value())
{
    g_manager.emplace(std::move(created).value());
}
else
{
    // NotSupported: 이 프로세스에 이미 Manager가 있습니다.
    const Notification::ErrorCode code = created.error().code;
}
```

#### Manager 생성 비패키지 앱

패키지 식별자가 없는 앱은 먼저 Windows App SDK 런타임을 로드하고, 알림을 사용하는 동안 그 토큰을 유지합니다.

```cpp
#include <NativeToolkit/Notification.h>

namespace Notification = NativeToolkit::Notification;

// 1단계: Windows App SDK 런타임을 로드합니다. 0x00010007은 1.7입니다.
auto runtime = Notification::Runtime::Initialize(Notification::RuntimeVersion{ 0x00010007 });
if (!runtime.has_value())
{
    // HResultFailure: systemCode에 부트스트래퍼의 HRESULT가 들어갑니다.
    return;
}
// 파괴하면 런타임이 내려가므로 값을 계속 유지합니다.
Notification::Runtime held = std::move(runtime).value();

// 2단계: 표시 이름과 아이콘(둘 다 필수)을 지정해 Manager를 만듭니다.
Notification::ManagerOptions options;
options.onInvoked = &OnNotificationInvoked;
options.isPackaged = false;
options.displayName = L"MyApp";
options.iconUri = L"C:\\path\\to\\app-icon.png";

auto created = Notification::Manager::Create(options);
```

여기서 `displayName`은 표시 이름에 그치지 않고 앱의 AppUserModelID(AUMID)가 됩니다. `Create`는 이 이름으로 시작 메뉴 바로 가기를 만들고, 활성화 CLSID를 이 이름에서 도출하며, `HKCU\Software\Classes\AppUserModelId\<displayName>`을 기록합니다. 여기에는 실행 중인 프로세스로 활성화를 전달하는 `CustomActivator`도 포함됩니다. 기록은 덮어쓰기이므로 앱마다 다른 이름을 사용해 주세요. 같은 `displayName`을 사용하는 두 앱은 서로의 활성화를 가로챕니다. C ABI의 `display_name`도 마찬가지입니다.

#### 종료

```cpp
// 등록을 해제하고 활성화를 멈춥니다. 두 번 호출해도 아무 일도 일어나지 않습니다.
g_manager->Close();
g_manager.reset();
```

---

### 초기화 / 설정

#### 알림 설정 가져오기

```cpp
const auto setting = g_manager->GetSetting();
if (setting.has_value())
{
    switch (setting.value())
    {
    case Notification::NotificationSetting::Enabled:                break; // 0
    case Notification::NotificationSetting::DisabledForApplication: break; // 1
    case Notification::NotificationSetting::DisabledForUser:        break; // 2
    case Notification::NotificationSetting::DisabledByGroupPolicy:  break; // 3
    case Notification::NotificationSetting::DisabledByManifest:     break; // 4
    }
}
```

#### 알림 설정 열기

Windows 알림 설정 화면을 엽니다. `GetSetting`이 `Enabled` 외의 값을 반환했을 때 사용자가 알림을 다시 켜도록 안내할 때 사용합니다.

```cpp
const auto result = g_manager->OpenSettings();
```

---

### 알림 표시

토스트에 담을 수 있는 내용은 모두 `NotificationContent`에 있습니다. 샘플은 제목, 본문, 태그를 넣고 거기에서 하나씩 추가합니다.

```cpp
Notification::NotificationContent MakeContent(std::wstring title, std::wstring body, std::wstring tag)
{
    Notification::NotificationContent content;
    content.title = std::move(title);
    content.body = std::move(body);
    content.tag = std::move(tag);
    return content;
}
```

#### 기본

```cpp
const auto content = MakeContent(L"Hello", L"Basic toast", L"sample");
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowBasic.png" alt="Example_WindowsNotificationManager_ShowBasic" width="800" />
</p>

#### 버튼 포함

버튼은 자신의 인수를 가지며, 눌리면 활성화 핸들러로 전달됩니다. 버튼은 최대 5개입니다.

```cpp
Notification::Button MakeButton(std::wstring label, std::wstring action)
{
    Notification::Button button;
    button.label = std::move(label);
    // 키는 자유롭게 정할 수 있습니다. ActivationArgs::values로 돌아옵니다.
    button.args = Notification::ArgumentPairs{ { L"action", std::move(action) } };
    return button;
}

auto content = MakeContent(L"Actionable", L"Toast with buttons", L"sample");
content.buttons = { MakeButton(L"Open", L"open"), MakeButton(L"Dismiss", L"dismiss") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithButtons.png" alt="Example_WindowsNotificationManager_ShowWithButtons" width="800" />
</p>

#### 이미지 포함

```cpp
auto content = MakeContent(L"With Image", L"Toast with hero image", L"sample");
// 패키지 앱에서는 ms-appx:///를 사용할 수 있습니다. file:///이나 http(s):// 도 됩니다.
content.heroImage = L"ms-appx:///Assets/StoreLogo.png";
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithImage.png" alt="Example_WindowsNotificationManager_ShowWithImage" width="800" />
</p>

#### 입력 포함

사용자가 입력하거나 선택한 값은 필드 id를 키로 하여 활성화 핸들러로 전달됩니다.

```cpp
auto content = MakeContent(L"Reply", L"Type a reply and pick an option", L"sample");

Notification::TextInput reply;
reply.id = L"reply";
reply.placeholder = L"Type a message";
content.textInputs = { reply };

Notification::ComboInput status;
status.id = L"opt";
status.title = L"Status";
// items와 대조하지 않습니다. 없는 id를 지정하면 선택되지 않은 상태가 됩니다.
status.defaultSelection = L"busy";
status.items = { { L"free", L"Free" }, { L"busy", L"Busy" } };
content.comboInputs = { status };

content.buttons = { MakeButton(L"Send", L"send") };
const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithInput.png" alt="Example_WindowsNotificationManager_ShowWithInput" width="800" />
</p>

#### 진행률 포함

진행률 표시줄을 보여 줍니다. 이후 같은 태그로 `UpdateProgress`를 호출하면 갱신할 수 있습니다.

```cpp
auto content = MakeContent(L"Downloading", L"In progress", L"progress-sample");

Notification::ProgressSpec progress;
progress.title = L"Toolkit.zip";
// 0.0 ~ 1.0입니다. 여기서는 범위를 검사하지 않습니다.
progress.value = 0.3;
progress.valueStr = L"30%";
progress.status = L"Downloading";
content.progress = progress;

const auto result = g_manager->Show(content);
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_ShowWithProgress.png" alt="Example_WindowsNotificationManager_ShowWithProgress" width="800" />
</p>

#### 만료 포함

지정한 시간이 지나면 알림이 알림 센터에서 사라집니다. 전달 시점 기준의 상대 시간이며, `Schedule`에서는 무시됩니다.

```cpp
auto content = MakeContent(L"Expires", L"This toast expires in 10 seconds", L"sample");
content.expiration = std::chrono::seconds(10);
const auto result = g_manager->Show(content);
```

#### 사운드 포함

```cpp
auto content = MakeContent(L"Reminder", L"Toast with reminder sound", L"sample");

Notification::AudioSpec audio;
// Event: 이름이 있는 시스템 사운드. Mute: 무음. Uri: audio.uri의 사운드.
audio.kind = Notification::AudioKind::Event;
audio.eventName = L"reminder";
content.audio = audio;

const auto result = g_manager->Show(content);
```

---

### 알림 예약

`Schedule`은 절대 시각을 `std::chrono::system_clock::time_point`로 받습니다. 예약에서는 `expiration`과 `progress`가 무시됩니다.

```cpp
#include <chrono>

const auto when = std::chrono::system_clock::now() + std::chrono::seconds(60);
const auto content = MakeContent(L"Scheduled", L"Fires in ~1 minute", L"scheduled");
const auto result = g_manager->Schedule(content, when);
```

> **참고:** 5분 이상 과거로 예약된 알림은 전달 시각에 앱이 실행 중이 아니었다면 OS가 버릴 수 있습니다.

#### 예약 취소

```cpp
// 예약한 알림의 태그와 그룹을 지정합니다.
const auto result = g_manager->CancelScheduled(L"scheduled", L"");
```

---

### 진행률 갱신

진행률 표시줄이 있는 알림을 갱신합니다. `ErrorCode::ProgressNotFound`는 해당 알림이 알림 센터에 없거나 시퀀스 번호가 오래되었다는 뜻입니다.

```cpp
Notification::ProgressUpdate update;
// Show에 전달한 태그, 그룹과 일치해야 합니다.
update.tag = L"progress-sample";
update.group = L"";
update.value = 0.6;
update.valueString = L"60%";
update.status = L"Downloading";
// 호출하는 쪽에서 증가시킵니다. 뒤로 간 갱신은 OS가 버립니다.
update.sequenceNumber = seq++;

const auto result = g_manager->UpdateProgress(update);
if (!result.has_value() && result.error().code == Notification::ErrorCode::ProgressNotFound)
{
    // 갱신할 대상이 없습니다. 먼저 진행률이 있는 알림을 표시해 주세요.
}
```

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_UpdateProgress.png" alt="Example_WindowsNotificationManager_UpdateProgress" width="800" />
</p>

---

### 배지

작업 표시줄 아이콘에 배지를 표시합니다. 패키지 앱 전용이며, 비패키지 앱에서는 `ErrorCode::NotSupported`가 됩니다.

```cpp
g_manager->SetBadge(5);   // 숫자 배지
g_manager->SetBadge(-1);  // 글리프: alert
g_manager->SetBadge(0);   // 배지 지우기
```

**글리프 값:** `-1`=alert, `-2`=activity, `-3`=newMessage, `-4`=available, `-5`=busy, `-6`=away. -6보다 작은 값은 `ErrorCode::InvalidParameter`입니다.

<p align="center">
    <img src="images/windows/notification/Example_WindowsNotificationManager_Badge.png" alt="Example_WindowsNotificationManager_Badge" width="800" />
</p>

---

### 삭제 / 조회

#### 전체 알림 가져오기

알림 센터에 있는 알림을 나열합니다. 패키지 앱 전용입니다.

```cpp
const auto result = g_manager->GetAll();
if (result.has_value())
{
    for (const Notification::NotificationRef& notification : result.value())
    {
        const uint32_t id = notification.id;
        const std::wstring& tag = notification.tag;
        const std::wstring& group = notification.group;
    }
}
```

#### ID로 삭제

`GetAll`이 알려 준 id로 한 건만 삭제합니다. 패키지 앱 전용입니다.

```cpp
const auto result = g_manager->RemoveById(notificationId);
```

#### 태그로 삭제

```cpp
const auto result = g_manager->RemoveByTag(L"sample", L"");
```

#### 전체 삭제

```cpp
const auto result = g_manager->RemoveAll();
```

---

### 활성화 핸들러

핸들러는 OS가 활성화를 전달한 스레드에서 실행되며, 호출하는 쪽의 스레드로 옮겨지지 않습니다. `ActivationArgs::values`에는 눌린 버튼의 인수와 모든 텍스트 필드, 선택 필드의 내용이 id를 키로 하여 함께 담깁니다. `rawArguments`는 가공하지 않은 인수 문자열입니다.

비패키지 앱이 토스트 클릭으로 시작된 경우(콜드 스타트)에도, 그 활성화는 다른 활성화와 같은 경로로 한 번만 전달됩니다. `Manager::Create`가 반환되기 전에 전달될 수 있으며, 호출한 스레드가 STA일 때는 `Create` 안에서 그 스레드로 전달되는 것을 확인했습니다. 따라서 핸들러는 자신이 속한 Manager가 이미 존재한다고 가정해서는 안 됩니다. 프로세스의 명령줄에는 COM이 시작했다는 표시(`-ToastActivated -Embedding`)만 있고, 토스트의 내용은 들어 있지 않습니다.

샘플 앱은 생성 시 핸들러를 한 번만 등록하고, 그때 화면에 있는 페이지로 전달합니다.

```cpp
namespace
{
    std::function<void(winrt::hstring)> g_notificationHandler;

    void OnNotificationInvoked(Notification::ActivationArgs const& args)
    {
        if (g_notificationHandler)
        {
            g_notificationHandler(winrt::hstring{ args.rawArguments });
        }
    }
}

// OnNavigatedTo에서 등록하고 UI 스레드로 옮깁니다.
auto weakText = winrt::make_weak(ResultTextBlock());
auto dq = DispatcherQueue();
g_notificationHandler = [weakText, dq](winrt::hstring args)
{
    dq.TryEnqueue([weakText, args]()
    {
        if (auto text = weakText.get())
            text.Text(L"\U0001F514 Notification invoked:\n" + args);
    });
};

// OnNavigatedFrom에서 해제합니다.
g_notificationHandler = nullptr;
```

---

### 오류 코드

`Notification::ErrorCode`(`NativeToolkit::NotificationError`)입니다. 같은 숫자가 C ABI의 `NTK_NOTIFICATION_ERROR_*`입니다.

| 코드 | 이름 | 설명 |
|---|---|---|
| 0 | `None` | 성공 |
| 1 | `NotInitialized` | `Create` 전 또는 `Close` 후에 사용했습니다 |
| 2 | `Disabled` | 이 앱 또는 사용자에 대해 알림이 꺼져 있습니다 |
| 3 | `InvalidPayload` | 예약된 값으로 반환되지 않습니다. 1.x C ABI에서 JSON을 해석하지 못했을 때의 값입니다 |
| 4 | `ProgressNotFound` | 갱신할 알림이 없거나 시퀀스 번호가 오래되었습니다 |
| 5 | `HResultFailure` | 등록, 바로 가기, 또는 런타임 로드에 실패했습니다 |
| 6 | `BadgeFailed` | 배지 갱신에 실패했습니다 |
| 7 | `InvalidParameter` | 인수가 잘못되었습니다(-6보다 작은 배지 값 등) |
| 8 | `NotSupported` | 이 앱 종류에서는 사용할 수 없거나(비패키지 앱의 `SetBadge` / `RemoveById` / `GetAll`), 두 번째 Manager입니다 |

### C ABI

- C에서, 그리고 C DLL을 호출할 수 있는 언어에서 같은 알림을 사용하기 위한 API입니다.
- 내용은 구조체가 아니라 핸들로 구성합니다. 세터를 하나씩 호출하고 `ntk_notification_content_free`로 해제합니다.
- 등록은 `user_data`와 `release`를 동반합니다. `release`는 등록마다 정확히 한 번 호출되며(등록 함수가 실패했을 때도 호출됩니다), 바인딩이 할당한 것을 여기서 해제합니다.
- 핸들은 `ntk_notification_manager_free`, `ntk_notification_runtime_free`, `ntk_notification_list_free`로 해제합니다.
- 모든 함수는 어느 스레드에서든 호출할 수 있습니다. 활성화는 OS가 고른 스레드로 전달되며, 거기서 받는 것은 그 호출 동안만 유효합니다.

#### 런타임, 매니저, 활성화

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

static void NTK_CALL on_invoked(void* user_data, const ntk_notification_activation* activation)
{
    /* OS가 고른 스레드에서 호출됩니다. 여기서 읽은 것은 호출 밖에서 쓸 수 없습니다. */
    size_t size = 0;
    const char* raw = ntk_notification_activation_raw_arguments(activation, &size);
    (void)raw; (void)user_data;

    /* 눌린 버튼의 인수와 사용자의 입력이 id를 키로 하여 함께 담겨 있습니다. */
    size_t count = ntk_notification_activation_value_count(activation);
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* key = ntk_notification_activation_key_at(activation, i, NULL);
        const char* value = ntk_notification_activation_value_at(activation, i, NULL);
        (void)key; (void)value;
    }
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 등록 함수가 실패했을 때를 포함해 정확히 한 번 호출됩니다. */
    (void)user_data;
}

/* 패키지 식별자가 없는 앱은 먼저 Windows App SDK 런타임을 로드하고, 알림을
   사용하는 동안 핸들을 유지합니다. 0x00010007은 1.7입니다.
   패키지 앱에서는 필요하지 않습니다. */
ntk_notification_runtime* runtime = NULL;
ntk_notification_error error = ntk_notification_runtime_initialize(0x00010007u, &runtime);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

ntk_notification_manager_options options;
memset(&options, 0, sizeof(options));
options.struct_size = (uint32_t)sizeof(options);
options.on_invoked = &on_invoked;
options.user_data = NULL;
options.release = &release_user_data;
options.is_unpackaged = 1;                 /* 패키지(MSIX) 앱이면 0 */
options.display_name = "MyApp";            /* 비패키지일 때는 필수 */
options.icon_uri = "C:\\path\\to\\app-icon.png";

ntk_notification_manager* manager = NULL;
error = ntk_notification_manager_create(&options, &manager);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_runtime_free(runtime);
    return;
}

/* 나중에 핸들러를 교체하는 경우입니다. 이전 등록의 release는 그 등록으로
   실행 중이던 활성화가 모두 끝난 뒤에 호출됩니다. */
error = ntk_notification_manager_set_invoked_handler(manager, &on_invoked, NULL, &release_user_data);

/* 종료할 때는 close → 매니저 해제 → 런타임 해제 순서입니다. */
ntk_notification_manager_close(manager);
ntk_notification_manager_free(manager);
ntk_notification_runtime_free(runtime);
```

#### 내용 구성, 표시, 예약

OS가 필수로 요구하는 것 외에 세터는 모두 선택입니다. `add_button`과 `add_combo`는 추가한 항목의 인덱스를 돌려주고, 인수와 항목 세터는 그 인덱스를 지정합니다.

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

ntk_notification_content* content = NULL;
if (ntk_notification_content_create(&content) != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}

/* 문구와 식별자입니다. 모두 UTF-8입니다. */
ntk_notification_content_set_title(content, "Hello");
ntk_notification_content_set_body(content, "Basic toast");
ntk_notification_content_set_tag(content, "sample");
ntk_notification_content_set_group(content, "");
ntk_notification_content_set_attribution(content, "native-toolkit");
ntk_notification_content_set_scenario(content, NTK_NOTIFICATION_SCENARIO_DEFAULT);
ntk_notification_content_set_duration(content, NTK_NOTIFICATION_DURATION_SHORT);

/* 이미지입니다. */
ntk_notification_content_set_hero_image(content, "ms-appx:///Assets/StoreLogo.png");
ntk_notification_content_set_inline_image(content, NULL);   /* NULL이면 해제 */
ntk_notification_content_set_app_logo(content, "ms-appx:///Assets/StoreLogo.png",
                                      NTK_NOTIFICATION_LOGO_CROP_CIRCLE);

/* 사운드입니다. 이름이 있는 시스템 사운드이며 반복하지 않습니다. */
ntk_notification_content_set_audio(content, NTK_NOTIFICATION_AUDIO_KIND_EVENT,
                                   "reminder", NULL, 0);

/* 버튼입니다. with_arguments를 0이 아닌 값으로 주면 인수 목록이 준비됩니다. */
size_t button = 0;
ntk_notification_content_add_button(content, "Open", NULL, 1, &button);
ntk_notification_content_add_button_argument(content, button, "action", "open");

/* 텍스트 필드와 선택 필드입니다. */
ntk_notification_content_add_text_input(content, "reply", "Type a message", NULL);

size_t combo = 0;
ntk_notification_content_add_combo(content, "opt", "Status", "busy", &combo);
ntk_notification_content_add_combo_item(content, combo, "free", "Free");
ntk_notification_content_add_combo_item(content, combo, "busy", "Busy");

/* 진행률 표시줄과 시각입니다. 둘 다 예약에서는 무시됩니다. */
ntk_notification_content_set_progress(content, "Toolkit.zip", 0.3, "30%", "Downloading");
ntk_notification_content_set_expiration(content, 10);            /* 전달 후 초 */
ntk_notification_content_set_expires_on_reboot(content, 0);      /* 패키지 앱 전용 */
ntk_notification_content_set_timestamp(content, 1758585600000);  /* Unix 밀리초 */

/* 지금 표시하는 경우입니다. */
ntk_notification_error error = ntk_notification_show(manager, content);

/* 절대 시각으로 예약하는 경우입니다. 시각은 Unix 밀리초입니다. */
error = ntk_notification_schedule(manager, content, 1758585660000);

ntk_notification_content_free(content);

/* 예약한 알림은 태그와 그룹으로 취소합니다. */
error = ntk_notification_cancel_scheduled(manager, "scheduled", "");
```

#### 진행률, 배지, OS 설정

```c
#include <string.h>
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 진행률 표시줄이 있는 알림을 갱신합니다. */
ntk_notification_progress_update update;
memset(&update, 0, sizeof(update));
update.struct_size = (uint32_t)sizeof(update);
update.tag = "progress-sample";      /* ntk_notification_show에 전달한 값 */
update.group = "";
update.value = 0.6;
update.value_string = "60%";
update.status = "Downloading";
update.sequence_number = 2;          /* 호출하는 쪽에서 증가시킵니다 */

ntk_notification_error error = ntk_notification_update_progress(manager, &update);
if (error == NTK_NOTIFICATION_ERROR_PROGRESS_NOT_FOUND) {
    /* 갱신할 대상이 없거나 시퀀스 번호가 오래되었습니다. */
}

/* 작업 표시줄 아이콘의 배지입니다. 패키지 앱 전용이며 그 외에는
   NOT_SUPPORTED입니다. 5는 숫자, -1은 alert 글리프, 0은 지우기입니다. */
error = ntk_notification_set_badge(manager, 5);

/* OS 설정 상태와, 그것을 바꾸는 화면입니다. */
ntk_notification_setting setting = NTK_NOTIFICATION_SETTING_ENABLED;
error = ntk_notification_get_setting(manager, &setting);
if (setting != NTK_NOTIFICATION_SETTING_ENABLED) {
    error = ntk_notification_open_settings(manager);
}
```

#### 목록과 삭제

```c
#include <NativeToolkitC/Common.h>
#include <NativeToolkitC/Notification.h>

/* 알림 센터에 있는 것들입니다. 패키지 앱 전용입니다. */
ntk_notification_list* list = NULL;
ntk_notification_error error = ntk_notification_get_all(manager, &list);
if (error == NTK_NOTIFICATION_ERROR_NONE) {
    size_t count = ntk_notification_list_count(list);
    size_t i;
    for (i = 0; i < count; ++i) {
        uint32_t id = ntk_notification_list_id_at(list, i);
        const char* tag = ntk_notification_list_tag_at(list, i, NULL);
        const char* group = ntk_notification_list_group_at(list, i, NULL);
        (void)id; (void)tag; (void)group;
    }
    /* 위의 포인터는 이 호출 전까지 유효합니다. */
    ntk_notification_list_free(list);
}

/* 삭제는 get_all이 알려 준 id(패키지 앱 전용), 태그와 그룹, 또는 이 앱이
   올린 것 전부의 세 가지입니다. */
error = ntk_notification_remove_by_id(manager, 1u);
error = ntk_notification_remove_by_tag(manager, "sample", "");
error = ntk_notification_remove_all(manager);
```

| C++ API | C ABI |
|---|---|
| `Runtime::Initialize` / 소멸자 | `ntk_notification_runtime_initialize` / `ntk_notification_runtime_free` |
| `Manager::Create` | `ntk_notification_manager_create` |
| `Manager::SetInvokedHandler` | `ntk_notification_manager_set_invoked_handler` |
| `Manager::Close` | `ntk_notification_manager_close` / `ntk_notification_manager_free` |
| `NotificationContent` | `ntk_notification_content_create`와 22개의 세터 |
| `ActivationArgs` | `ntk_notification_activation_raw_arguments` / `_value_count` / `_key_at` / `_value_at` |
| `Manager::Show` | `ntk_notification_show` |
| `Manager::Schedule` | `ntk_notification_schedule`(시각은 Unix 밀리초) |
| `Manager::CancelScheduled` | `ntk_notification_cancel_scheduled` |
| `Manager::UpdateProgress` | `ntk_notification_update_progress` |
| `Manager::SetBadge` | `ntk_notification_set_badge` |
| `Manager::GetAll` | `ntk_notification_get_all`과 `ntk_notification_list_*` |
| `Manager::RemoveById` / `RemoveByTag` / `RemoveAll` | `ntk_notification_remove_by_id` / `_by_tag` / `_all` |
| `Manager::GetSetting` | `ntk_notification_get_setting` |
| `Manager::OpenSettings` | `ntk_notification_open_settings` |

---

## macOS

macOS 15.0 이상의 로컬 알림입니다. macOS 라이브러리 2.0.0은 하나의 구현 위에 두 가지 공개 API로 이를 제공하며, 샘플 앱은 Swift API를 사용합니다.

| API | 이름 | 모듈 / 헤더 | XCFramework |
|---|---|---|---|
| Swift API | `MacNotificationManager` | `import MacLibrary` | `mac-native-toolkit-2.0.0.xcframework` |
| C ABI | `ntk_notification_*` | `<NativeToolkitC/Notification.h>` | `mac-native-toolkit-capi-2.0.0.xcframework`(`mac-native-toolkit-2.0.0.xcframework`와 함께 사용) |

- macOS 15.0 이상. Swift API는 Xcode 26.3 이상으로 빌드합니다.
- C ABI는 이 섹션 끝의 [C ABI](#c-abi-3)에서 설명합니다.
- 1.x에서 옮겨 오는 경우 [1.x에서 바뀐 점](#1x에서-바뀐-점-2)과 [macOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#macos-라이브러리를-200으로-마이그레이션)을 읽어 주십시오.

### MacNotificationManager

- `MacNotificationManager.shared`는 프로세스에 하나뿐인 매니저입니다. `Sendable`이며, `@MainActor`인 `installDelegate()`, `events`, `launchResponse()`를 제외한 모든 메서드는 어느 스레드에서든 호출할 수 있습니다.
- 이벤트(알림 클릭, 액션 버튼, 답장)와 앱이 활성 상태인 동안의 알림 표시는 시스템의 알림 delegate를 통해 전달되므로, 앱 실행 시 `installDelegate()`가 필요합니다([설정](#설정-3) 참조). 표시, 예약, 목록, 삭제, 배지, 카테고리, 권한은 delegate 없이도 동작합니다.
- 모든 `completion`은 메인 큐에서 정확히 한 번 호출되며, 호출 안에서 호출되는 일은 없습니다. completion 타입은 `@MainActor @Sendable`이므로 SwiftUI 뷰에 작성한 클로저에서 뷰의 상태를 그대로 사용할 수 있습니다.
- completion을 받는 작업은 1.x의 형식을 유지하며 `Result<_, NotificationDomainError>`를 보고합니다. `openNotificationSettings`를 제외한 각 작업에는 같은 이름의 `async` 형식도 있으며, 이는 `NotificationDomainError`를 던집니다(typed throws). `requestPermission(options:presenter:)`, `getAuthorizationStatus()`, `hasPermission()`, `show`, `update`, `schedule`, `getScheduled()`, `getDelivered()`, `registerCategory`, `removeCategory(identifier:)`, `setBadgeCount`입니다.
- 라이브러리는 자신이 추가하는 모든 알림의 userInfo에 키 `com.jonghyunkim.nativetoolkit`을 넣어 자신의 알림을 다른 알림과 구별합니다. 이 키를 사용하는 앱의 userInfo는 거부되며(`invalidUserInfo`), 라이브러리가 돌려주는 모든 userInfo에서 이 키는 제거됩니다.
- 알림 권한이 없으면 시스템은 `show`, `update`, `schedule`에 성공을 보고하지만 아무것도 표시하지 않습니다. 먼저 `getAuthorizationStatus` 또는 `hasPermission`을 확인해 주십시오. 샘플 앱은 이 호출들 전에 매번 상태를 확인하고, 권한이 없으면 권한을 요청합니다. C ABI는 이 확인을 스스로 합니다([C ABI](#c-abi-3) 참조).
- 앱 번들이 없는 프로세스(명령줄 도구)에서는 라이브러리가 알림 센터에 접근하지 않습니다. `installDelegate()`는 `.unavailable`을 반환하고, completion을 받는 작업은 `unavailableInProcess`로 실패하며, completion이 없는 삭제는 아무것도 하지 않습니다.
- `setup()`, `onActionReceived`, `onTextInputActionReceived`, `setActionReceivedHandler(_:)`, `setTextInputActionReceivedHandler(_:)`, `NotificationPermissionHelper`, 유스케이스 타입, `NotificationRepositoryImpl(center:)`는 동작이 그대로 남아 있지만 사용 중단(deprecated)되었습니다. 이 페이지에서는 각각을 대신하는 API를 사용합니다.

---

### 1.x에서 바뀐 점

| 1.x | 2.0.0 |
|---|---|
| `MacNotificationManager.shared.setup()`이 매니저를 `UNUserNotificationCenterDelegate`로 만들어 앱의 delegate를 대체했음 | `main` 안이나 `applicationWillFinishLaunching(_:)`까지 메인 액터에서 `installDelegate()`를 호출합니다. 내부 delegate가 그보다 먼저 설정된 delegate를 보관하고, 라이브러리의 것이 아닌 알림을 그 delegate로 전달합니다([다른 알림과 이전 delegate](#다른-알림과-이전-delegate-1) 참조). `setup()`은 사용 중단되었으며 이를 호출합니다(다른 스레드에서는 나중의 메인 큐 블록에서 호출합니다) |
| `setActionReceivedHandler(_:)` / `setTextInputActionReceivedHandler(_:)`(`onActionReceived` / `onTextInputActionReceived`) | `events`의 핸들러([알림 이벤트](#알림-이벤트-1) 참조). 기존 리시버도 핸들러와 함께 호출됩니다. 둘 중 하나만 사용해 주십시오 |
| - | 앱 자체의 알림 설정을 표시하라는 시스템의 요청은 `NotificationEvent.openSettings`로 전달됩니다. 라이브러리는 아무것도 열지 않습니다 |
| 어떤 userInfo든 그대로 전달되었음 | 키 `com.jonghyunkim.nativetoolkit`은 예약되어 있습니다(`invalidUserInfo`, 1105) |
| `registerCategory(_:)`가 알림 센터의 카테고리를 라이브러리가 등록한 카테고리로 설정했음 | 라이브러리는 알림 센터의 카테고리를 읽고, 지정된 카테고리만 바꾼 뒤 다시 씁니다. 호스트 앱의 카테고리는 남습니다. 변경은 호출 순서대로 적용되며, completion은 변경을 다시 읽어 확인한 뒤에 옵니다 |
| `cancelScheduled`, `cancelAllScheduled`, `removeDelivered`, `removeAllDelivered`에 completion이 없었음 | 그 형식은 그대로입니다. `completion`을 받는 두 번째 형식은 시스템의 삭제 호출이 반환된 시점을 알려 줍니다 |
| `NotificationDomainError`의 케이스가 시스템 `Error`를 가지고 있었음 | 시스템 실패는 `FailureDetail`(도메인과 코드)을 가집니다. 삭제: `notificationNotFound`(1104), `removeFailed`(1202), `queryFailed`(1203), `unknown`(1999). 추가: `delegateNotInstalled`(1006), `unavailableInProcess`(1007), `notForeground`(1008), `invalidUserInfo`(1105)([오류 케이스](#오류-케이스-1) 참조) |
| `requestPermission`이 거부를 `permissionDenied`로 보고했음 | 바뀌지 않았습니다. `requestPermission(options:presenter:completion:)`과 그 `async` 형식은 거부를 `false`로 보고합니다([권한 요청 형식](#권한-요청-형식) 참조) |
| 1.x가 예약하거나 표시한 알림 | 이전처럼 목록에 나오고 취소할 수 있습니다. 그 응답은 `events`로 전달됩니다. 단, `installDelegate()` 전에 설정된 delegate가 `didReceive`를 구현하고 있으면 그 delegate로 전달됩니다 |

`async` 컨텍스트에서 `await`가 필요한 호출 등, macOS 라이브러리의 그 밖의 2.0.0 변경 사항은 [macOS 라이브러리를 2.0.0으로 마이그레이션](index.ko.md#macos-라이브러리를-200으로-마이그레이션)에 있습니다.

---

### 설정

`mac-native-toolkit-2.0.0.xcframework`를 앱 타깃에 추가하고(Embed & Sign) `import MacLibrary`를 작성합니다. Xcode 26.3 이상으로 빌드해 주십시오.

#### delegate 설치

`installDelegate()`는 라이브러리의 `UNUserNotificationCenter` delegate를 설치합니다. 라이브러리는 앱이 활성 상태인 동안 자신의 알림을 표시하고 사용자의 응답을 받기 위해 이 delegate가 필요합니다.

- **메인 액터에서 호출합니다.** 동기식이며 기다리지 않고, `NSApp`이 필요하지 않으며, 여러 번 호출해도 됩니다. 처음에는 `.installed`, 바뀐 것이 없으면 `.alreadyInstalled`, 다른 객체가 라이브러리의 delegate를 대체한 경우에는 `.reinstalled`, 앱 번들이 없는 프로세스에서는 `.unavailable`을 반환합니다.
- **실행이 끝나기 전에 호출합니다.** `main` 안, SwiftUI의 `App.init` 안, 또는 애플리케이션 delegate(`@NSApplicationDelegateAdaptor`로 지정한 것도 포함)의 `applicationWillFinishLaunching(_:)`까지 호출해 주십시오. 그러면 앱을 실행한 응답이 실행 시 응답으로 분류됩니다([실행 시 응답](#실행-시-응답-1) 참조). `applicationDidFinishLaunching(_:)` 안이나 그보다 나중에 설치해도 응답은 전달되지만, 어느 것도 실행 시 응답이 되지 않습니다.
- **설치하지 않으면** 이벤트가 전달되지 않습니다. `events.add(_:)`와 `launchResponse()`는 `NotificationDomainError.delegateNotInstalled`를 던집니다.
- **앱이 활성 상태인 동안** 라이브러리는 자신이 처리하는 알림을 `[.list, .banner, .sound, .badge]`로 표시합니다.
- **그보다 먼저 설정된 delegate**(앱 자신의 것이나 다른 컴포넌트의 것)는 이전 delegate가 되며, 라이브러리의 것이 아닌 알림을 받습니다([다른 알림과 이전 delegate](#다른-알림과-이전-delegate-1) 참조). 앱 자신의 delegate는 `installDelegate()`를 호출하기 전에 설정해 주십시오. `UNUserNotificationCenter`가 delegate를 보관하는 것과 마찬가지로 라이브러리는 이전 delegate를 약한 참조로 보관합니다. 앱에서 그 delegate에 대한 강한 참조를 유지해 주십시오.
- **나중에 `UNUserNotificationCenter.current().delegate`를 바꾸지 마십시오.** 라이브러리는 이를 감지해 경고를 로그에 남기며, 이벤트와 표시가 멈춥니다. `installDelegate()`를 다시 호출하면 `.reinstalled`를 반환하고 라이브러리의 delegate를 대체한 객체 앞에 라이브러리를 다시 두며, 그 객체가 유일한 이전 delegate가 됩니다.
- `MacNotificationManager.isDelegateInstalled`는 이 프로세스에서 delegate가 설치되었는지를 어느 스레드에서든 알려 줍니다.

샘플 앱은 앱 자신의 delegate를 설정한 뒤 `App.init`에서 설치합니다.

```swift
import MacLibrary
import SwiftUI
import UserNotifications
import os

private let logger = Logger(subsystem: Bundle.main.bundleIdentifier ?? "", category: "MacLibraryExampleApp")

@main
struct MacLibraryExampleApp: App {
    init() {
        // 앱 자체의 delegate를 먼저 설정합니다. 라이브러리는 이를 보관하고,
        // 라이브러리가 만들지 않은 알림을 그쪽으로 전달합니다.
        UNUserNotificationCenter.current().delegate = SampleHostNotificationDelegate.shared
        // 메인 액터에서, 앱 시작이 끝나기 전에.
        let installed = MacNotificationManager.shared.installDelegate()
        logger.debug("[init] installDelegate: \(String(describing: installed), privacy: .public)")
        // 앱을 실행한 응답이 도착하도록 여기서도 이벤트 핸들러를 추가합니다.
        addEventHandler()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
        }
    }
}
```

AppKit 앱은 애플리케이션 delegate에서 호출합니다.

```swift
import AppKit
import MacLibrary

final class AppDelegate: NSObject, NSApplicationDelegate {
    func applicationWillFinishLaunching(_ notification: Notification) {
        _ = MacNotificationManager.shared.installDelegate()
    }
}
```

#### 실행 시 리스너 등록

`events`는 본문 클릭, 액션 버튼, 텍스트 입력 답장에 대해 `NotificationEvent.response`를, 시스템이 앱 자체의 알림 설정을 표시하도록 요청할 때 `NotificationEvent.openSettings`를 전달합니다.

```swift
extension MacLibraryExampleApp {
    func addEventHandler() {
        do {
            _ = try MacNotificationManager.shared.events.add { event in
                switch event {
                case .response(let response):
                    // response.notificationIdentifier, response.actionIdentifier,
                    // response.userText(답장, 또는 nil), response.userInfo, response.isLaunchResponse
                    if response.userText != nil {
                        // 텍스트 입력 답장: 샘플 카테고리의 "reply".
                    } else if response.actionIdentifier == UNNotificationDefaultActionIdentifier {
                        // 본문 클릭.
                    } else {
                        // 액션 버튼: 샘플 카테고리의 "open".
                    }
                case .openSettings(let notificationIdentifier):
                    // 앱 자체의 알림 설정 화면을 표시합니다. 요청이 알림에서 온 것이 아니면
                    // notificationIdentifier는 nil입니다.
                    logger.debug("[event] openSettings: \(notificationIdentifier ?? "-", privacy: .private)")
                @unknown default:
                    break
                }
            }
        } catch {
            // NotificationDomainError.delegateNotInstalled: installDelegate()가 delegate를 설치하지 않았습니다.
            logger.error("[init] events.add failed: \(String(describing: error), privacy: .public)")
        }
    }
}
```

`UNNotificationDefaultActionIdentifier`는 `import UserNotifications`에서 제공됩니다.

- 핸들러의 추가와 제거는 메인 액터에서 합니다. 핸들러는 시스템의 delegate 호출이 반환된 뒤, 라이브러리가 시스템의 completion handler를 호출하기 전에 메인 액터에서 호출됩니다.
- 모든 핸들러가 모든 이벤트를 받습니다. 핸들러가 없는 동안 라이브러리는 이벤트를 최대 32개까지 보관하며(가장 오래된 것부터 버리고, 프로세스가 살아 있는 동안만 보관하며 디스크에는 저장하지 않습니다), 다음 핸들러에 `add(_:)` 안에서 도착한 순서대로 넘겨줍니다. 따라서 실행 시 추가한 핸들러는 앱을 실행한 클릭을 받습니다.
- `response.userInfo`는 라이브러리의 키를 뺀 `[String: String]`입니다. 문자열이 아닌 값(라이브러리가 만들지 않은 알림에만 있을 수 있습니다)은 빠집니다. 라이브러리는 답장이나 userInfo의 값을 로그에 남기지 않습니다.

#### 다른 알림과 이전 delegate

라이브러리는 자신의 알림(userInfo에 라이브러리의 키가 있는 알림)을 직접 처리하며, 이전 delegate에는 보여 주지 않습니다. 키가 없는 알림(앱 자신의 것, 다른 컴포넌트의 것, 라이브러리 1.x가 추가한 것)은 이전 delegate가 해당 delegate 메서드를 구현하고 있으면 그 delegate로 전달되고, 그렇지 않으면 라이브러리가 자신의 알림처럼 처리합니다. 푸시 알림은 라이브러리의 것이 되지 않습니다.

| delegate 메서드 | 이전 delegate가 구현하고 있음 | 이전 delegate가 없거나 구현하고 있지 않음 |
|---|---|---|
| `willPresent` | 표시 방법은 이전 delegate가 정합니다 | `[.list, .banner, .sound, .badge]`로 표시됩니다 |
| `didReceive` | 이전 delegate로 전달됩니다. 라이브러리 이벤트는 없습니다 | `events`에 `.response`로 전달됩니다 |
| `openSettingsFor` | 이전 delegate로 전달됩니다 | `events`에 `.openSettings`로 전달됩니다 |

샘플 앱 자신의 delegate는 자신의 알림을 `[.banner, .list]`로 표시하고 그 응답을 기록합니다. 샘플 앱의 **ShowHostNotification** 버튼은 라이브러리를 거치지 않고 알림을 게시하며, 이 알림은 그 delegate가 받습니다.

```swift
let content = UNMutableNotificationContent()
content.title = "Host Notification"
content.subtitle = "MacLibraryExample"
content.body = "Posted without the library"
content.userInfo = ["source": "host"]
let request = UNNotificationRequest(identifier: "mac-sample-host", content: content, trigger: nil)
UNUserNotificationCenter.current().add(request) { error in
    // 샘플 앱의 delegate가 표시하고 응답을 받습니다. 라이브러리의 이벤트는 없습니다.
}
```

---

### 권한

#### 알림 권한 요청

1.x 형식은 거부를 실패로 보고합니다. `permissionDenied`(1002), 또는 시스템이 거부를 오류(`UNError.notificationsNotAllowed`)로 보고한 경우에는 `permissionRequestFailed`(1003)입니다. 샘플 앱처럼 둘 다 거부로 취급해 주십시오.

```swift
MacNotificationManager.shared.requestPermission { result in
    switch result {
    case .success:
        logger.debug("[requestPermission] granted")
    case .failure(let error):
        if error.errorCode == 1002 || error.errorCode == 1003 {
            // 거부됨. 다이얼로그는 다시 표시되지 않으므로, 사용자가 시스템 설정에서 알림을 켜야 합니다.
        } else {
            logger.error("[requestPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_RequestPermission.png" alt="Example_MacNotificationManager_RequestPermission" width="400" />
</p>

- `options`의 기본값은 `[.alert, .sound, .badge]`입니다.
- 시스템은 알림 센터에서 묻습니다. 앱이 백그라운드에 있는 동안에도 마찬가지입니다.
- 거부를 오류 대신 `false`로 받으려면 `requestPermission(options:presenter:completion:)` 또는 그 `async` 형식을 사용해 주십시오([권한 요청 형식](#권한-요청-형식) 참조).

#### 권한 확인

샘플 앱은 상태를 읽고 `authorized`와 `provisional`을 허용으로 취급합니다.

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        let has = status == .authorized || status == .provisional
        logger.debug("[hasPermission] \(has, privacy: .public)")
    case .failure(let error):
        logger.error("[hasPermission] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

`hasPermission(completion:)`은 같은 답을 `Result<Bool, NotificationDomainError>`로 돌려줍니다.

#### 인증 상태 가져오기

```swift
MacNotificationManager.shared.getAuthorizationStatus { result in
    switch result {
    case .success(let status):
        switch status {
        case .notDetermined, .denied, .authorized, .provisional, .unsupported:
            logger.debug("[authorizationStatus] \(String(describing: status), privacy: .public)")
        @unknown default:
            logger.debug("[authorizationStatus] unknown")
        }
    case .failure(let error):
        logger.error("[authorizationStatus] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

#### 알림 설정 열기

시스템 설정의 알림 페이지를 엽니다.

```swift
MacNotificationManager.shared.openNotificationSettings { result in
    if case .failure(let error) = result {
        // 시스템이 페이지를 열지 않았으면 .openSettingsFailed입니다.
        logger.error("[openNotificationSettings] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

#### 알림 권한 초기화 (macOS 26.3)

개발 중에 거부한 권한을 초기화하려면 다음 절차를 사용합니다.

1. **시스템 설정** → **알림**을 엽니다.
2. 목록에서 앱을 **우클릭**합니다.
3. **"알림 재설정..."**을 선택합니다.
4. 확인 다이얼로그에서 **"알림 재설정"**을 누릅니다.
5. 다음 요청 시 권한 다이얼로그가 다시 표시됩니다.

---

### 알림 표시

`NotificationContent`를 만들고 `show`를 호출합니다. 요청의 식별자는 `content.id`입니다.

| 필드 | 규칙 |
|---|---|
| `id` | `A-Z`, `a-z`, `0-9`, `-`, `_`로 이루어진 1~128자 |
| `title` | 1~128자 |
| `body` | 최대 1024자(선택) |
| `subtitle`, `categoryIdentifier` | 선택 |
| `userInfo` | 키 `com.jonghyunkim.nativetoolkit`이 없는 `[String: String]`(선택) |
| `badge` | 알림이 앱 아이콘에 표시하는 배지. `nil`이면 바꾸지 않습니다 |

샘플 앱은 모든 내용을 같은 도우미 함수로 만듭니다.

```swift
NotificationContent(
    id: id,
    title: title,
    body: body,
    subtitle: "MacLibraryExample",
    categoryIdentifier: categoryId,
    userInfo: ["source": "MacLibraryExample", "id": id],
    badge: nil
)
```

`notificationId`는 `"mac-sample-notification"`, `scheduledId`는 `"mac-sample-scheduled"`, `categoryId`는 `"mac-sample-category"`입니다.

#### 즉시 표시

`trigger`의 기본값은 `.immediate`입니다.

```swift
let immediateId = "\(notificationId)-\(Int(Date().timeIntervalSince1970))"
let content = makeContent(id: immediateId, title: "Immediate Notification", body: "Displayed now")
MacNotificationManager.shared.show(content: content) { result in
    // 시스템이 요청을 추가하면 .success(())가 옵니다.
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_ShowImmediate.png" alt="Example_MacNotificationManager_ShowImmediate" width="400" />
</p>

#### 시간 간격 트리거

```swift
let content = makeContent(id: notificationId, title: "10s Notification", body: "Will be shown after 10 seconds")
MacNotificationManager.shared.show(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
    // 1초 미만의 시간 간격, 또는 반복할 때 60초 미만이면 .failure(.invalidTrigger)입니다.
}
```

`NotificationTrigger.isValid`는 0보다 크지 않은 시간 간격(NaN 포함)이나, 반복할 때 60초 미만인 시간 간격에 대해 `false`입니다. `show`, `update`, `schedule`은 이런 트리거를 `invalidTrigger`로 보고하고 아무것도 추가하지 않습니다. `show`와 `schedule`은 1초 미만의 시간 간격도 거부합니다. `update`는 거부하지 않습니다.

#### 캘린더 트리거

```swift
let content = makeContent(id: notificationId, title: "Calendar Notification", body: "Will be shown in one minute")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.show(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

샘플 앱의 `calendarComponents(afterMinutes:)`는 지금부터 1분 뒤의 연, 월, 일, 시, 분을 `second`를 0으로 설정해 반환합니다. 구성 요소가 없는 캘린더 트리거는 받아들여지지만 발생하지 않습니다.

---

### 업데이트, 취소, 삭제

`update`는 같은 식별자의 요청을 추가하며, 이 요청이 대기 중인 요청과 전달된 알림을 대체합니다. 요청의 식별자는 `content.id`이므로 `identifier`에 같은 값을 전달해 주십시오.

```swift
let content = makeContent(id: notificationId, title: "Updated Notification", body: "This content was updated")
MacNotificationManager.shared.update(
    identifier: notificationId,
    content: content,
    trigger: .immediate
) { result in
}
```

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_UpdateById.png" alt="Example_MacNotificationManager_UpdateById" width="400" />
</p>

삭제는 completion 없이 바로 반환됩니다.

```swift
// 대기 중인 요청 하나, 그리고 대기 중인 모든 요청.
MacNotificationManager.shared.cancelScheduled(identifier: notificationId)
MacNotificationManager.shared.cancelAllScheduled()

// 전달된 알림 하나, 그리고 전달된 모든 알림.
MacNotificationManager.shared.removeDelivered(identifier: notificationId)
MacNotificationManager.shared.removeAllDelivered()
```

- `cancelAllScheduled`와 `removeAllDelivered`는 호스트 앱이 직접 예약하거나 전달한 것도 삭제합니다.
- 각 삭제에는 `completion`을 받는 형식도 있으며, 시스템의 삭제 호출이 반환된 뒤에 호출됩니다. 이는 호출의 순서를 알려 줄 뿐, 시스템이 삭제를 적용했다는 뜻은 아닙니다. 삭제 후에 요청을 추가하려면 completion에서 추가해 주십시오. 앱 번들이 없으면 `unavailableInProcess`를 보고합니다.

```swift
MacNotificationManager.shared.cancelScheduled(identifier: notificationId) { result in
    // 제거 호출 뒤에 .success(())가 옵니다. 다음 요청은 여기서 추가해 주십시오.
}
```

---

### 예약 알림

`schedule`은 `.timeInterval` 또는 `.calendar` 트리거를 받습니다. `.immediate`는 `invalidTrigger`로 실패합니다.

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Notification", body: "Scheduled in 10 seconds")
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .timeInterval(seconds: 10, repeats: false)
) { result in
}
```

```swift
let content = makeContent(id: scheduledId, title: "Scheduled Calendar", body: "Scheduled by calendar")
let components = calendarComponents(afterMinutes: 1)
MacNotificationManager.shared.schedule(
    content: content,
    trigger: .calendar(dateComponents: components, repeats: false)
) { result in
}
```

대기 중인 요청과 같은 식별자의 요청은 그 요청을 대체합니다.

#### 예약 취소

```swift
MacNotificationManager.shared.cancelScheduled(identifier: scheduledId)
MacNotificationManager.shared.cancelAllScheduled()
```

---

### 조회

```swift
MacNotificationManager.shared.getScheduled { result in
    switch result {
    case .success(let items):
        // ScheduledNotification: identifier, title, body, trigger
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getScheduled] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getScheduled] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}

MacNotificationManager.shared.getDelivered { result in
    switch result {
    case .success(let items):
        // ActiveNotification: identifier, title, body, date
        let ids = items.map { $0.identifier }.joined(separator: ", ")
        logger.debug("[getDelivered] count=\(items.count), ids=[\(ids, privacy: .private)]")
    case .failure(let error):
        logger.error("[getDelivered] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

---

### 배지

```swift
MacNotificationManager.shared.setBadgeCount(1) { result in
    // 시스템이 설정하지 않았으면 .failure(.setBadgeFailed)입니다.
}

// 0이면 배지가 사라집니다.
MacNotificationManager.shared.setBadgeCount(0) { result in
}
```

샘플 앱은 `show` 전과 마찬가지로 두 호출 전에 권한을 확인합니다.

---

### 카테고리와 액션

#### 카테고리 등록

카테고리는 알림에 액션 버튼을 부여합니다. `isForeground: true`는 앱을 앞으로 가져오고, `isTextInput: true`는 `textInputPlaceholder`와 함께 답장을 요청합니다.

```swift
let category = NotificationCategory(
    id: categoryId,
    actions: [
        NotificationAction(id: "open", title: "Open", isForeground: true),
        NotificationAction(id: "reply", title: "Reply", isTextInput: true, textInputPlaceholder: "MacLibraryExample reply")
    ]
)
MacNotificationManager.shared.registerCategory(category) { result in
    switch result {
    case .success:
        // 등록되었습니다. 알림을 보내고 배너 위에 포인터를 올린 뒤 Options(▼)를 클릭하면 Open / Reply가 표시됩니다.
        break
    case .failure(let error):
        // .invalidCategory: 1~64자가 아닌 id, 또는 카테고리를 다시 읽었을 때 변경이
        // 보이지 않은 경우입니다(error.isCategoryNotReadBack. 그래도 반영될 수 있습니다).
        logger.error("[registerCategory] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
    }
}
```

알림은 `categoryIdentifier`로 지정한 카테고리의 액션을 표시합니다. 샘플 앱의 모든 내용은 `"mac-sample-category"`를 사용합니다.

<p align="center">
    <img src="images/mac/notification/Example_MacNotificationManager_RegisterCategory.png" alt="Example_MacNotificationManager_RegisterCategory" width="400" />
</p>

- 같은 식별자의 카테고리는 대체됩니다. 다른 카테고리는 호스트 앱의 것을 포함해 남습니다.
- 변경은 호출 순서대로 적용됩니다. completion은 카테고리를 다시 읽어 확인한 뒤에 옵니다. 그 카테고리를 사용하는 알림은 completion에서 게시해 주십시오.

#### 카테고리 삭제

```swift
MacNotificationManager.shared.removeCategory(identifier: categoryId) { result in
    // 빈 식별자는 .failure(.invalidCategory)입니다.
}
```

---

### 알림 이벤트

#### 핸들러 추가와 제거

`MacNotificationManager.shared.events`는 `NotificationEventHub`입니다([실행 시 리스너 등록](#실행-시-리스너-등록-1) 참조). `add(_:)`는 `NotificationEventRegistration`을 반환합니다. 핸들러가 더 이상 필요 없으면 이를 `remove(_:)`에 전달합니다.

```swift
@MainActor
final class NotificationEventObserver {
    private var registration: NotificationEventRegistration?

    func start() throws(NotificationDomainError) {
        registration = try MacNotificationManager.shared.events.add { event in
            // 메인 액터에서.
        }
    }

    func stop() {
        if let registration {
            // 즉시: 핸들러는 더 이상 이벤트를 받지 않으며, 지금 전달 중인 이벤트도 받지 않습니다.
            MacNotificationManager.shared.events.remove(registration)
        }
        registration = nil
    }
}
```

- 같은 등록에 대한 두 번째 `remove(_:)`는 아무것도 하지 않습니다.
- 보관된 이벤트를 넘겨받는 도중에 자신을 제거한 핸들러는 나머지 이벤트를 남아 있는 핸들러 중 가장 오래된 것에 넘깁니다. 남은 핸들러가 없으면 그 이벤트는 다시 보관됩니다.
- 사용 중단된 리시버(`onActionReceived`, `onTextInputActionReceived`)는 핸들러가 아닙니다. 보관된 이벤트를 받지도 않고, 라이브러리가 이벤트를 보관하는 것을 막지도 않습니다. 둘 다 사용하면 이벤트가 두 번 도착합니다.

#### 실행 시 응답

`launchResponse()`는 앱을 실행한 응답을 반환하거나 `nil`을 반환합니다.

```swift
do throws(NotificationDomainError) {
    if let response = try MacNotificationManager.shared.launchResponse() {
        // 같은 응답이 isLaunchResponse가 true인 채로 events에도 전달됩니다.
        logger.debug("[launchResponse] actionId: \(response.actionIdentifier, privacy: .public)")
    }
} catch {
    // installDelegate() 전에는 .delegateNotInstalled입니다.
}
```

- 실행 시 응답은 프로세스의 첫 번째 응답으로, 앱이 처음 활성화되기 전에 도착했고 (이전 delegate가 아니라) 라이브러리가 처리한 응답입니다.
- `installDelegate()`를 `main` 안이나 `applicationWillFinishLaunching(_:)`까지 호출한 경우에만 분류됩니다. 그 밖의 경우 `launchResponse()`는 항상 `nil`입니다. 실행 직후에는 응답이 아직 도착하지 않아 `nil`일 수 있으므로, `events`의 핸들러와 `isLaunchResponse`를 기준으로 처리해 주십시오.

---

### 오류와 async 형식

#### async 형식

`async` 형식은 `NotificationDomainError`만 던지므로(typed throws), `catch`에서 케이스로 분기할 수 있습니다.

```swift
Task {
    do throws(NotificationDomainError) {
        let content = makeContent(id: notificationId, title: "Immediate Notification", body: "Displayed now")
        try await MacNotificationManager.shared.show(content: content, trigger: .immediate)
        let scheduled = try await MacNotificationManager.shared.getScheduled()
        logger.debug("[getScheduled] count=\(scheduled.count)")
    } catch {
        switch error {
        case .invalidContent, .invalidTrigger, .invalidUserInfo:
            // 콘텐츠 또는 트리거: 아무것도 추가되지 않았습니다.
            break
        case .addFailed(let detail):
            // 시스템이 요청을 추가하지 않았습니다(detail.domain, detail.code).
            logger.error("[show] addFailed: \(detail.domain, privacy: .public) \(detail.code)")
        case .unavailableInProcess:
            // 앱 번들이 없는 프로세스.
            break
        default:
            logger.error("[show] errorCode=\(error.errorCode), errorMessage=\(error.errorMessage, privacy: .public)")
        }
    }
}
```

`openNotificationSettings`에는 `async` 형식이 없습니다. completion이 없는 삭제에도 없습니다.

#### 권한 요청 형식

| 형식 | 거부 | 포그라운드 |
|---|---|---|
| `requestPermission(options:completion:)`(1.x) | `.failure(.permissionDenied)`, 또는 시스템이 거부를 오류로 보고한 경우 `.failure(.permissionRequestFailed)` | 확인하지 않음 |
| `requestPermission(options:presenter:completion:)`과 그 `async` 형식 | `.success(false)` / `false` | `presenter: .foreground`인 경우에만 확인하며, 앱이 활성 상태가 아닌 동안에는 `notForeground`로 실패함 |

```swift
Task {
    do throws(NotificationDomainError) {
        let granted = try await MacNotificationManager.shared.requestPermission(options: [.alert, .sound, .badge], presenter: .applicationModal)
        logger.debug("[requestPermission] granted: \(granted, privacy: .public)")
    } catch {
        // 요청 자체가 실패하면(거부가 아니라) .permissionRequestFailed(underlying:)입니다.
    }
}
```

- 사용자가 이미 결정한 경우에도 요청은 항상 시스템에 전달됩니다. 나중에 추가한 옵션을 요청할 수 있도록 하기 위해서이며, 결과는 시스템의 답입니다.
- 시스템은 `.providesAppNotificationSettings`를 요청한 앱에만 `.openSettings` 이벤트를 보냅니다.

#### 오류 케이스

`NotificationDomainError`(`errorCode`는 아래 번호이고, `errorMessage`는 고정된 영어 문장입니다):

| 코드 | 케이스 | 조건 |
|---|---|---|
| 1001 | `unsupportedOS(minimum:)` | OS가 macOS 15.0보다 오래됨 |
| 1002 | `permissionDenied` | 1.x의 `requestPermission`이 오류 없이 온 거부를 보고함 |
| 1003 | `permissionRequestFailed(underlying:)` | 권한 요청이 시스템 오류로 실패함. 시스템은 거부도 이 방식(`UNError.notificationsNotAllowed`)으로 보고하며, 1.x의 `requestPermission`은 이를 1003으로 그대로 전달함 |
| 1006 | `delegateNotInstalled` | `installDelegate()` 전의 `events.add(_:)` 또는 `launchResponse()` |
| 1007 | `unavailableInProcess` | 앱 번들이 없는 프로세스. 알림 센터에는 접근하지 않았음 |
| 1008 | `notForeground` | 앱이 활성 상태가 아닌 동안의 `presenter: .foreground` |
| 1101 | `invalidContent(reason:)` | [알림 표시](#알림-표시-2)의 규칙을 벗어난 `id`, `title`, `body` |
| 1102 | `invalidTrigger(reason:)` | 0보다 크지 않거나, 반복할 때 60 미만인 시간 간격. `show`와 `schedule`에서는 1초 미만. `schedule`에서의 `.immediate` |
| 1103 | `invalidCategory(reason:)` | 1~64자가 아닌 카테고리 id, `removeCategory`의 빈 식별자, 또는 카테고리를 다시 읽었을 때 보이지 않은 변경(`isCategoryNotReadBack`) |
| 1105 | `invalidUserInfo` | userInfo가 키 `com.jonghyunkim.nativetoolkit`을 사용함 |
| 1201 | `addFailed(underlying:)` | 시스템이 요청을 추가하지 않음(`show`, `update`, `schedule`) |
| 1204 | `setBadgeFailed(underlying:)` | 시스템이 배지 수를 설정하지 않음 |
| 1205 | `openSettingsFailed(underlying:)` | 시스템이 설정 페이지를 열지 않음 |

`FailureDetail`은 시스템이 보고한 `NSError`의 도메인과 코드를 가집니다. 이후 버전에서 케이스가 추가될 수 있습니다. 라이브러리는 library evolution으로 빌드되어 있으므로, 라이브러리의 열거형에 대한 `switch`는 모든 케이스를 나열하더라도 `@unknown default` 분기가 필요합니다.

---

### C ABI

- C에서, 그리고 C 라이브러리를 호출할 수 있는 언어(C#, Rust, Dart, Go 등)에서 같은 알림을 사용하기 위한 API입니다. 함수는 `mac-native-toolkit-capi-2.0.0.xcframework`의 `MacLibraryCApi.framework`에 있으며, Swift API를 호출합니다. 같은 버전의 `mac-native-toolkit-capi-2.0.0.xcframework`와 `mac-native-toolkit-2.0.0.xcframework`를 모두 앱 타깃에 추가해 주십시오(Embed & Sign). 헤더는 `<NativeToolkitC/Common.h>`와 `<NativeToolkitC/Notification.h>`입니다(프레임워크에서는 `<MacLibraryCApi/NativeToolkitC/Notification.h>`. `dist/1.15.0/mac/include/NativeToolkitC/`에도 있습니다). 요건과 XCFramework를 추가하는 절차는 매뉴얼 상단의 [지원 플랫폼: macOS](index.ko.md#지원-플랫폼-macos-arm64-x86_64)에, 모든 기능에 공통되는 규칙은 마찬가지로 매뉴얼 상단의 [C ABI](index.ko.md#c-abi-2)에 있습니다.
- **delegate.** 이벤트와 앱이 활성 상태인 동안의 표시에는 `ntk_notification_install`이 필요합니다. [delegate 설치](#delegate-설치-1)의 `installDelegate()`와 마찬가지로, 호스트의 네이티브 코드가 실행이 끝나기 전에 메인 스레드에서 호출합니다. `main` 안이나 `applicationWillFinishLaunching:`까지 호출해 주십시오. `NSApp`은 필요하지 않습니다. 메인 스레드에서 호출해야 하는 함수는 이것뿐이며, 이 함수는 먼저 스레드를 확인합니다. 다른 스레드에서는 앱 번들이 없는 프로세스에서도 바로 `NTK_NOTIFICATION_ERROR_WRONG_THREAD`를 반환하고 아무것도 하지 않습니다. 앱 번들이 없는 프로세스의 메인 스레드에서는 `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`를 반환합니다. C ABI와 Swift API는 같은 delegate를 설치하므로 어느 쪽을 호출해도, 둘 다 호출해도 됩니다. 설치될 때까지 두 `_add_*_listener` 함수와 `ntk_notification_get_launch_response_async`는 `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED`를 반환합니다. 다른 함수는 동작합니다. 이전 delegate의 규칙은 [다른 알림과 이전 delegate](#다른-알림과-이전-delegate-1)와 같습니다.
- **스레드.** 그 밖의 모든 함수는 어느 스레드에서든 호출할 수 있으며, 메인 스레드를 기다리는 함수는 없습니다. 완료, 이벤트, 받아들여진 호출의 `release`는 메인 스레드에서 호출되며, 호출을 메인 스레드에서 한 경우 그 호출 안에서 호출되는 일은 없습니다. 다른 스레드에서 호출하면 완료가 함수가 반환되기 전에 올 수 있으므로 완료는 `user_data`로 대응시켜 주십시오.
- **`release`.** 완료 콜백을 받는 함수가 `NTK_NOTIFICATION_ERROR_NONE`을 반환하면 받아들여졌다는 뜻입니다. 그러면 콜백은 프로세스가 살아 있는 동안 정확히 한 번 오고, 그 뒤에 `release`(`NULL`이 아니면)가 옵니다. 리스너(`ntk_notification_add_interaction_listener`, `ntk_notification_add_settings_request_listener`)는 제거될 때까지 0개 이상의 이벤트를 받으며, 그 `release`는 제거 뒤에 옵니다. 그 밖의 값은 거부를 뜻합니다. 콜백은 호출되지 않으며, `release`는 함수가 반환되기 전에 호출한 스레드에서 이미 호출되었습니다. `NULL` 콜백은 거부됩니다. 다른 스레드에서 리스너를 제거한 뒤에도 그 `release`까지는 이벤트가 올 수 있으므로, `user_data`는 `release`에서 해제해 주십시오.
- **앱 번들 없음.** 알림 센터에 닿을 수 있는 모든 함수(읽기 함수, `_free` 함수, 내용 세터, `ntk_notification_listener_remove`를 제외한 전부)는 앱 번들이 없는 프로세스에서 다른 어떤 확인보다 먼저 `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`를 반환합니다. `ntk_notification_install`은 그보다 먼저 스레드를 확인합니다.
- **내용 빌더**(`ntk_notification_content`)는 세터가 받은 것을 복사하며, 스레드 안전하지 않습니다. 작업은 내용을 복사하므로 호출이 반환된 뒤에 내용을 해제하거나 바꿔도 됩니다. `_free(NULL)`은 아무것도 하지 않습니다.
- **macOS의 제한.** `ntk_notification_content_create`는 빈 id나 제목을 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`로 거부합니다. `A-Z`, `a-z`, `0-9`, `-`, `_`로 이루어진 1~128자가 아닌 id, 128자를 넘는 제목, 1024자를 넘는 본문은 빌더가 받아들이지만, `show`와 `schedule`을 `INVALID_PARAMETER`로 완료시킵니다(권한이 없으면 `PERMISSION_DENIED`가 먼저 옵니다). `ntk_notification_update_async`는 내용의 id를 사용하지 않습니다. 인수 `identifier`가 알림의 식별자이며(`NULL`이나 `""`는 호출에서 `INVALID_PARAMETER`), 위 규칙을 벗어난 `identifier`나 제한을 넘는 제목 또는 본문은 이를 `INVALID_PARAMETER`로 완료시킵니다. 카테고리 id는 1~64자입니다. iOS에는 빈 id 외에 이런 제한이 없습니다.
- **구조체.** 0으로 채우고 `struct_size`에 구조체의 `sizeof`를 설정한 것이 기본값이며, `reserved` 필드는 0이어야 합니다. 0으로 채운 `ntk_notification_trigger`는 0초의 `TIME_INTERVAL` 트리거이며 거부되므로, `kind`와 사용하는 종류의 필드를 설정해 주십시오. `NULL` 트리거는 `IMMEDIATE`입니다. 범위를 벗어난 값, 알 수 없는 비트, 필요한 곳의 빈 식별자, 잘못된 `struct_size`는 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다. 이 버전이 아는 구조체 너머의 0이 아닌 바이트는 `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED`를 반환합니다. `ntk_notification_trigger`와 `ntk_notification_action`의 플래그는 `uint8_t`입니다.
- **문자열**은 NUL로 끝나는 UTF-8이며 엄격하게 확인됩니다. 잘못된 UTF-8은 `INVALID_PARAMETER`입니다. 반환되는 텍스트는 핸들이 해제될 때까지 유효합니다. `out_size`는 `NULL`이어도 됩니다.
- **U+0000을 포함한 식별자.** 식별자에 U+0000을 포함한 알림은 라이브러리 밖의 코드만 만들 수 있으며, 테스트되지 않았고 지원하지 않습니다. C ABI가 그 알림에 대해 넘겨주는 식별자로는 그 알림을 삭제하거나 대체하지 못할 수 있습니다.
- **권한 확인.** Swift API와 달리 `ntk_notification_show_async`, `_update_async`, `_schedule_async`는 먼저 권한을 읽습니다. 상태가 authorized나 provisional이 아니면 `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED`로 완료되며 아무것도 추가하지 않습니다(`update`는 아무것도 대체하지 않습니다). 확인 직후에 바뀐 상태는 잡지 못합니다.
- **권한 요청**에는 포그라운드가 필요하지 않습니다. 시스템은 알림 센터에서 묻습니다. 거부는 `NTK_NOTIFICATION_ERROR_NONE`과 값 0으로 완료됩니다.
- **`system_code`**와 `ntk_last_system_code()`는 macOS에서 항상 0입니다.
- **콜백은 예외를 던지면 안 됩니다**(C++나 C#의 예외, Rust의 panic이 콜백 밖으로 나가면 안 됩니다). 또한 메인 스레드를 오래 막으면 안 됩니다. 열거형은 값이 늘어날 수 있으므로 `default` 분기를 작성해 주십시오.

#### delegate 설치와 이벤트 수신

```c
static void NTK_CALL on_interaction(void* user_data, ntk_notification_interaction* event)
{
    /* 메인 스레드에서. 이벤트는 받는 쪽의 것이므로 지금이든 나중이든 해제해 주십시오. */
    size_t id_size = 0;
    const char* notification_id = ntk_notification_interaction_notification_id(event, &id_size);
    const char* action_id = ntk_notification_interaction_action_id(event, NULL);
    const char* user_text = ntk_notification_interaction_user_text(event, NULL);       /* 텍스트 입력 액션이 아니면 NULL */
    const char* user_info = ntk_notification_interaction_user_info_json(event, NULL);  /* 문자열로 된 JSON 객체 */
    int32_t launched_the_app = ntk_notification_interaction_is_launch(event);
    if (user_text != NULL) {
        /* 답장(빈 답장이면 ""): 샘플 카테고리의 "reply". */
    } else if (action_id != NULL && strcmp(action_id, "com.apple.UNNotificationDefaultActionIdentifier") == 0) {
        /* 본문 클릭. */
    } else {
        /* 액션 버튼: 샘플 카테고리의 "open". */
    }
    (void)user_data; (void)notification_id; (void)user_info; (void)launched_the_app;
    ntk_notification_interaction_free(event);
}

static void NTK_CALL on_settings_request(void* user_data, ntk_notification_settings_request* request)
{
    /* 시스템이 앱 자체의 알림 설정을 표시해 달라고 요청했습니다. */
    const char* notification_id = ntk_notification_settings_request_notification_id(request, NULL);
    if (notification_id == NULL) {
        /* 요청이 알림에서 온 것이 아닙니다. */
    }
    (void)user_data;
    ntk_notification_settings_request_free(request);
}

static void NTK_CALL on_launch_response(void* user_data, ntk_notification_error error, uint32_t system_code,
                                        ntk_notification_interaction* response)
{
    /* 앱을 실행한 응답이 없거나 아직 도착하지 않았으면 NULL입니다. */
    if (error == NTK_NOTIFICATION_ERROR_NONE && response != NULL) {
        /* 같은 응답이 is_launch가 설정된 채로 상호작용 리스너에도 전달됩니다. */
    }
    (void)user_data; (void)system_code;
    ntk_notification_interaction_free(response);   /* NULL이면 아무것도 하지 않음 */
}

static void NTK_CALL release_user_data(void* user_data)
{
    /* 접수된 등록마다 마지막 콜백 뒤에 정확히 한 번 호출됩니다. */
    (void)user_data;
}

/* 호스트의 시작 코드에서, 메인 스레드에서: main의 NSApplicationMain 전, 또는
   applicationWillFinishLaunching:에서. */
ntk_notification_error error = ntk_notification_install();
if (error == NTK_NOTIFICATION_ERROR_WRONG_THREAD) {
    return;   /* 메인 스레드가 아님: 아무것도 설치되지 않았습니다. */
}
if (error == NTK_NOTIFICATION_ERROR_NOT_SUPPORTED) {
    return;   /* 앱 번들이 없음(명령줄 도구): 알림을 사용할 수 없습니다. */
}

/* 리스너도 앱 시작 중에 추가합니다. 첫 번째 C 리스너가 추가될 때까지 라이브러리는 두 종류를
   합쳐 마지막 32개의 이벤트를 보관하며(Swift의 이벤트 핸들러가 이미 받고 있으면 보관하지 않습니다),
   앱을 실행한 클릭도 여기에 포함되어 첫 번째 추가 때 전달됩니다. 그 뒤로는 그 종류의 리스너가
   하나도 활성화되어 있지 않은 동안 온 이벤트를 종류별로 마지막 32개까지 보관해 다음 리스너에 전달합니다. */
ntk_notification_listener* interactions = NULL;
error = ntk_notification_add_interaction_listener(&on_interaction, NULL, &release_user_data, &interactions);
ntk_notification_listener* settings_requests = NULL;
error = ntk_notification_add_settings_request_listener(&on_settings_request, NULL, &release_user_data,
                                                       &settings_requests);
if (error == NTK_NOTIFICATION_ERROR_NOT_INITIALIZED) {
    /* ntk_notification_install이 delegate를 설치하지 않았습니다. */
}

/* 아직 리스너를 등록할 수 없는 곳에서는 대신 실행 시 응답을 요청합니다. */
error = ntk_notification_get_launch_response_async(&on_launch_response, NULL, &release_user_data);

/* 더 이상 필요 없음. 메인 스레드에서 호출하면 이후 이벤트가 콜백에 오지 않습니다. 다른
   스레드에서 호출하면 release_user_data까지 이벤트가 올 수 있습니다. 핸들은 이제 무효입니다. */
ntk_notification_listener_remove(interactions);
ntk_notification_listener_remove(settings_requests);
```

`action_id`는 원래의 식별자입니다. 카테고리 액션의 식별자이거나, 본문 클릭에서는 시스템의 `com.apple.UNNotificationDefaultActionIdentifier`입니다. userInfo JSON은 문자열 값만 담으며, 라이브러리의 키는 제거됩니다.

#### 권한과 설정

```c
static void NTK_CALL on_permission(void* user_data, ntk_notification_error error, uint32_t system_code,
                                   int32_t granted)
{
    if (error == NTK_NOTIFICATION_ERROR_NONE) {
        /* granted는 1 또는 0: 거부는 NONE과 0입니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED) {
        /* 요청 자체가 실패했습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL on_status(void* user_data, ntk_notification_error error, uint32_t system_code,
                               ntk_notification_authorization_status status)
{
    /* 실패한 완료의 상태는 NOT_DETERMINED입니다. */
    switch (status) {
    case NTK_NOTIFICATION_STATUS_NOT_DETERMINED:
    case NTK_NOTIFICATION_STATUS_DENIED:
    case NTK_NOTIFICATION_STATUS_AUTHORIZED:
    case NTK_NOTIFICATION_STATUS_PROVISIONAL:
    case NTK_NOTIFICATION_STATUS_UNSUPPORTED:
    default:
        break;
    }
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL on_settings_opened(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED) {
        /* 시스템이 페이지를 열지 않았습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0이면 ALERT, SOUND, BADGE를 요청합니다. 요청은 항상 시스템에 전달되므로, 나중에
   추가된 옵션도 요청됩니다. */
ntk_notification_permission_options options = NTK_NOTIFICATION_PERMISSION_ALERT | NTK_NOTIFICATION_PERMISSION_SOUND
                                            | NTK_NOTIFICATION_PERMISSION_BADGE
                                            | NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS;
ntk_notification_error error = ntk_notification_request_permission_async(options, &on_permission, NULL,
                                                                         &release_user_data);
if (error != NTK_NOTIFICATION_ERROR_NONE) {
    /* 거부됨(알 수 없는 비트): on_permission은 호출되지 않으며, release_user_data는 이미 호출되었습니다. */
}

/* authorized와 provisional이면 1, 그 밖에는 0입니다. */
error = ntk_notification_has_permission_async(&on_permission, NULL, &release_user_data);
error = ntk_notification_get_authorization_status_async(&on_status, NULL, &release_user_data);

/* 시스템 설정의 알림 페이지. */
error = ntk_notification_open_settings_async(&on_settings_opened, NULL, &release_user_data);

uint32_t system_code = ntk_last_system_code();   /* macOS에서는 항상 0 */
```

설정 요청 리스너가 요청을 받는 것은 앱이 `NTK_NOTIFICATION_PERMISSION_PROVIDES_APP_SETTINGS`를 요청한 경우뿐입니다.

#### 내용 빌더, 표시, 예약

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_PERMISSION_DENIED) {
        /* 권한 없음: 아무것도 추가되지 않았습니다(update는 아무것도 대체하지 않았습니다). */
    } else if (error == NTK_NOTIFICATION_ERROR_INVALID_PARAMETER) {
        /* id, title, body가 macOS의 제한을 벗어남: 아무것도 추가되지 않았습니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED) {
        /* 시스템이 요청을 추가하지 않았습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 콘텐츠: id와 title은 필수이며 비어 있으면 안 됩니다. */
ntk_notification_content* content = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Immediate Notification", &content)
        != NTK_NOTIFICATION_ERROR_NONE) {
    return;
}
ntk_notification_content_set_body(content, "Displayed now");
ntk_notification_content_set_subtitle(content, "MacLibraryExample");    /* NULL이면 제거됩니다 */
ntk_notification_content_set_category(content, "mac-sample-category");  /* NULL 또는 ""이면 제거됩니다 */
/* 문자열 값. 같은 키는 항목을 대체합니다. "com.jonghyunkim.nativetoolkit"은 거부됩니다. */
ntk_notification_content_add_user_info(content, "source", "MacLibraryExample");
ntk_notification_content_add_user_info(content, "id", "mac-sample-notification");
ntk_notification_content_set_badge(content, -1);                        /* 0 이상. -1: 설정되지 않음 */

/* 지금: NULL 트리거는 IMMEDIATE입니다. 요청의 식별자는 content의 id입니다. */
ntk_notification_error error = ntk_notification_show_async(content, NULL, &on_done, NULL, &release_user_data);

/* 10초 뒤: 1 이상이며, 반복할 때는 60 이상입니다. */
ntk_notification_trigger trigger;
memset(&trigger, 0, sizeof trigger);
trigger.struct_size = (uint32_t)sizeof trigger;
trigger.kind = NTK_NOTIFICATION_TRIGGER_TIME_INTERVAL;
trigger.seconds = 10.0;
error = ntk_notification_show_async(content, &trigger, &on_done, NULL, &release_user_data);
ntk_notification_content_free(content);

/* 매주 월요일 9:00. 비트가 설정된 필드만 읽습니다. weekday 1은 일요일입니다. */
ntk_notification_content* scheduled = NULL;
if (ntk_notification_content_create("mac-sample-scheduled", "Scheduled Calendar", &scheduled)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(scheduled, "Scheduled by calendar");
    memset(&trigger, 0, sizeof trigger);
    trigger.struct_size = (uint32_t)sizeof trigger;
    trigger.kind = NTK_NOTIFICATION_TRIGGER_CALENDAR;
    trigger.calendar_fields = NTK_NOTIFICATION_CALENDAR_WEEKDAY | NTK_NOTIFICATION_CALENDAR_HOUR
                            | NTK_NOTIFICATION_CALENDAR_MINUTE;
    trigger.weekday = 2;
    trigger.hour = 9;
    trigger.minute = 0;
    trigger.repeats = 1;
    /* schedule은 TIME_INTERVAL 또는 CALENDAR를 받습니다. IMMEDIATE와 NULL은 INVALID_PARAMETER입니다. */
    error = ntk_notification_schedule_async(scheduled, &trigger, &on_done, NULL, &release_user_data);
    ntk_notification_content_free(scheduled);
}

/* "mac-sample-notification"을 대체합니다(없으면 추가합니다). NULL 트리거: 지금. 식별자는 첫 번째
   인수이며, content의 id는 사용하지 않습니다. */
ntk_notification_content* updated = NULL;
if (ntk_notification_content_create("mac-sample-notification", "Updated Notification", &updated)
        == NTK_NOTIFICATION_ERROR_NONE) {
    ntk_notification_content_set_body(updated, "This content was updated");
    error = ntk_notification_update_async("mac-sample-notification", updated, NULL, &on_done, NULL,
                                          &release_user_data);
    ntk_notification_content_free(updated);
}
```

범위를 벗어난 트리거(유한하지 않거나 0보다 크지 않은 seconds, 반복하지 않을 때 1 미만 또는 반복할 때 60 미만, 필드가 없는 캘린더 트리거, 범위를 벗어난 필드: month 1-12, day 1-31, hour 0-23, minute와 second 0-59, weekday 1-7)는 아무것도 추가되기 전에 호출에서 `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER`를 반환합니다.

#### 삭제와 목록

```c
static void NTK_CALL on_list(void* user_data, ntk_notification_error error, uint32_t system_code,
                             ntk_notification_list* list)
{
    /* error가 NONE이 아니면 list는 NULL입니다. 목록은 받는 쪽의 것이므로 해제해 주십시오. */
    size_t count = (error == NTK_NOTIFICATION_ERROR_NONE) ? ntk_notification_list_count(list) : 0;
    size_t i;
    for (i = 0; i < count; ++i) {
        const char* identifier = ntk_notification_list_identifier_at(list, i, NULL);
        const char* title = ntk_notification_list_title_at(list, i, NULL);
        const char* body = ntk_notification_list_body_at(list, i, NULL);          /* NULL: 없음 */
        int64_t delivered_at = ntk_notification_list_date_millis_at(list, i);     /* 예약이면 0 */
        (void)identifier; (void)title; (void)body; (void)delivered_at;
    }
    (void)user_data; (void)system_code;
    ntk_notification_list_free(list);
}

static void NTK_CALL on_removed(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    /* 시스템의 제거 호출이 반환된 뒤입니다. 제거한 뒤에 요청을 추가하려면 여기서 추가해 주십시오. */
    (void)user_data; (void)error; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 대기 중인 요청과 전달된 알림: userInfo도 트리거도 없습니다. */
ntk_notification_error error = ntk_notification_get_scheduled_async(&on_list, NULL, &release_user_data);
error = ntk_notification_get_delivered_async(&on_list, NULL, &release_user_data);

/* ""는 아무것도 제거하지 않고 NONE으로 완료됩니다. NULL은 INVALID_PARAMETER입니다. */
error = ntk_notification_cancel_scheduled_async("mac-sample-scheduled", &on_removed, NULL, &release_user_data);
error = ntk_notification_remove_delivered_async("mac-sample-notification", &on_removed, NULL, &release_user_data);

/* 호스트 앱이 직접 예약하거나 전달한 것도 제거합니다. */
error = ntk_notification_cancel_all_scheduled_async(&on_removed, NULL, &release_user_data);
error = ntk_notification_remove_all_delivered_async(&on_removed, NULL, &release_user_data);
```

`ntk_notification_list_date_millis_at`은 1970년부터의 밀리초(1970년 이전은 음수)이며, 예약된 알림이나 범위를 벗어난 인덱스에서는 0입니다.

#### 배지와 카테고리

```c
static void NTK_CALL on_done(void* user_data, ntk_notification_error error, uint32_t system_code)
{
    if (error == NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED) {
        /* 시스템이 배지 개수를 설정하지 않았습니다. */
    } else if (error == NTK_NOTIFICATION_ERROR_STORAGE_FAILED) {
        /* 카테고리를 다시 읽었을 때 카테고리 변경이 보이지 않았습니다. 그래도 반영될 수 있습니다. */
    }
    (void)user_data; (void)system_code;
}

static void NTK_CALL release_user_data(void* user_data)
{
    (void)user_data;
}

/* 0이면 배지가 사라집니다. 음수는 INVALID_PARAMETER입니다. */
ntk_notification_error error = ntk_notification_set_badge_count_async(1, &on_done, NULL, &release_user_data);

/* 샘플 카테고리: Open(앱을 앞으로 가져옴)과 Reply(텍스트 입력). 배열의 모든
   요소는 같은 struct_size를 가집니다. */
ntk_notification_action actions[2];
memset(actions, 0, sizeof actions);
actions[0].struct_size = (uint32_t)sizeof actions[0];
actions[0].id = "open";
actions[0].title = "Open";
actions[0].is_foreground = 1;
actions[1].struct_size = (uint32_t)sizeof actions[1];
actions[1].id = "reply";
actions[1].title = "Reply";
actions[1].is_text_input = 1;
actions[1].text_input_placeholder = "MacLibraryExample reply";   /* is_text_input일 때만 */

ntk_notification_category category;
memset(&category, 0, sizeof category);
category.struct_size = (uint32_t)sizeof category;
category.id = "mac-sample-category";   /* 1~64자 */
category.actions = actions;
category.action_count = 2;

/* 호출한 순서대로 적용되며, 같은 id의 카테고리를 대체합니다. 다른 카테고리는 남습니다.
   콜백은 카테고리를 다시 읽은 뒤에 옵니다. 그 카테고리를 사용하는 알림은 여기서 보내 주십시오. */
error = ntk_notification_register_category_async(&category, &on_done, NULL, &release_user_data);

/* ""는 아무것도 제거하지 않고 NONE으로 완료됩니다. 64자를 넘으면 INVALID_PARAMETER입니다. */
error = ntk_notification_remove_category_async("mac-sample-category", &on_done, NULL, &release_user_data);
```

#### 오류 값과 Swift API

`ntk_notification_error`입니다. 값 0~5는 macOS C ABI의 모든 기능에서 같은 의미입니다. 0~20의 모든 값은 모든 OS에서 선언되어 있으며, macOS의 알림 함수는 5~9, 11, 12, 14, 17을 반환하지 않습니다.

| 값 | 이름 | 조건 |
|---|---|---|
| 0 | `NTK_NOTIFICATION_ERROR_NONE` | 성공. 콜백을 받는 함수에서는 받아들여짐 |
| 1 | `NTK_NOTIFICATION_ERROR_INVALID_PARAMETER` | 잘못된 인수: `NULL`, 잘못된 UTF-8, 빈 식별자, 범위를 벗어난 값, 알 수 없는 비트, 잘못된 `struct_size` 또는 0이 아닌 `reserved`, 예약된 userInfo 키, 잘못된 트리거. 완료에서는 내용과 카테고리에 대한 macOS의 제한 |
| 2 | `NTK_NOTIFICATION_ERROR_NOT_INITIALIZED` | `ntk_notification_install`(또는 `installDelegate()`) 전의 리스너 또는 실행 시 응답 |
| 3 | `NTK_NOTIFICATION_ERROR_NOT_SUPPORTED` | 앱 번들이 없는 프로세스, macOS 15.0보다 오래된 OS, 또는 이 버전이 모르는 부분에 구조체가 0이 아닌 값을 가지고 있음 |
| 4 | `NTK_NOTIFICATION_ERROR_UNKNOWN` | 그 밖의 실패(자세한 내용은 로그에 있음) |
| 10 | `NTK_NOTIFICATION_ERROR_PERMISSION_DENIED` | 권한이 없는 상태에서의 `show`, `update`, `schedule` |
| 13 | `NTK_NOTIFICATION_ERROR_STORAGE_FAILED` | 카테고리를 다시 읽었을 때 카테고리 변경이 보이지 않음(그래도 적용될 수 있음) |
| 15 | `NTK_NOTIFICATION_ERROR_SETTINGS_NOT_OPENED` | 시스템이 설정 페이지를 열지 않음 |
| 16 | `NTK_NOTIFICATION_ERROR_WRONG_THREAD` | 메인 스레드가 아닌 곳에서의 `ntk_notification_install`(그 반환값으로만) |
| 18 | `NTK_NOTIFICATION_ERROR_ADD_REQUEST_FAILED` | 시스템이 요청을 추가하지 않음 |
| 19 | `NTK_NOTIFICATION_ERROR_SET_BADGE_COUNT_FAILED` | 시스템이 배지 수를 설정하지 않음 |
| 20 | `NTK_NOTIFICATION_ERROR_AUTHORIZATION_FAILED` | 권한 요청 자체가 실패함(거부가 아님) |

| Swift API | C ABI |
|---|---|
| `MacNotificationManager.shared` | -(함수는 매니저가 필요 없습니다) |
| `installDelegate()` / `isDelegateInstalled` | `ntk_notification_install`(`.installed`, `.alreadyInstalled`, `.reinstalled`는 `NONE`) / - |
| `NotificationContent` | `ntk_notification_content_create`와 그 세터 |
| `NotificationTrigger` | `ntk_notification_trigger`(`NULL`은 `IMMEDIATE`) |
| `NotificationAction` / `NotificationCategory` | `ntk_notification_action` / `ntk_notification_category` |
| `show` / `update` / `schedule` | `ntk_notification_show_async` / `_update_async` / `_schedule_async`(권한 확인 포함) |
| `cancelScheduled` / `cancelAllScheduled`(completion 포함) | `ntk_notification_cancel_scheduled_async` / `_cancel_all_scheduled_async` |
| `removeDelivered` / `removeAllDelivered`(completion 포함) | `ntk_notification_remove_delivered_async` / `_remove_all_delivered_async` |
| `getScheduled` / `getDelivered` | `ntk_notification_get_scheduled_async` / `_get_delivered_async`(트리거 없음) |
| `hasPermission` / `getAuthorizationStatus` | `ntk_notification_has_permission_async` / `_get_authorization_status_async` |
| `requestPermission(options:presenter: .applicationModal)` | `ntk_notification_request_permission_async` |
| `openNotificationSettings` | `ntk_notification_open_settings_async` |
| `setBadgeCount` | `ntk_notification_set_badge_count_async` |
| `registerCategory` / `removeCategory` | `ntk_notification_register_category_async` / `_remove_category_async` |
| `events`(`.response` / `.openSettings`) | `ntk_notification_add_interaction_listener` / `_add_settings_request_listener` |
| `events.remove(_:)` | `ntk_notification_listener_remove` |
| `launchResponse()` | `ntk_notification_get_launch_response_async` |

C ABI에 없는 것: 성공 이외의 `installDelegate()` 결과, `isDelegateInstalled`, 권한 요청의 1.x 형식(거부를 실패로 보고), `presenter: .foreground`와 `.window(_:)`, 목록으로 얻은 예약 알림의 트리거, completion이 없는 삭제, 시스템 실패의 `FailureDetail`, 사용 중단된 리시버입니다.
