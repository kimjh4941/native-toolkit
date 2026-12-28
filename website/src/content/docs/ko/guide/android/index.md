---
title: "Android"
sidebar:
  order: 1
translation:
  intro: "6d612a86"
---

<!-- id: supported-platform-android-12-api-31-and-later src: b71ad1f2 -->
## 지원 플랫폼: Android 12(API 31) 이상

Android 라이브러리는 두 개의 AAR로 배포합니다.

| AAR | 대상 | 내용 |
|---|---|---|
| `android-native-toolkit-{{lib.android}}.aar` | Kotlin, Java에서 호출하는 경우 | Kotlin API(`com.jonghyunkim.nativetoolkit.*`) |
| `android-native-toolkit-capi-{{lib.android}}.aar` | C, C++, 그리고 다른 언어에서 호출하는 경우 | C ABI. `libntk.so`(`arm64-v8a`, `x86_64`), Prefab으로 제공하는 그 헤더, 그리고 거기서 호출하는 Kotlin 측을 포함합니다. Kotlin API AAR에 의존합니다 |

요구 사항:

- `minSdk` 31 이상, `compileSdk` 36 이상
- Android Gradle Plugin 8.9.1 이상(AndroidX 의존성이 이를 요구하기 때문)
- 앱을 Kotlin으로 작성하는 경우 Kotlin 2.1 이상(라이브러리는 실행 시 `kotlin-stdlib` 2.2 이상이 필요하며, Gradle이 이를 해결합니다)
- 라이브러리의 마이너 버전에서 오류와 enum 값, 기존 sealed 타입의 종류가 추가될 수 있습니다. Kotlin에서는 `else`, C에서는 `default` 분기를 작성해 주세요. [Versions and support](../../spec/versions.md)(영어)를 참고하세요

<!-- id: option-a-the-maven-repository-recommended src: afe194ac -->
### 방법 A: Maven 저장소(권장)

`dist/{{release}}/android/m2/`는 두 AAR과 그 의존성 정보를 담은 Maven 저장소입니다. AAR이 필요로 하는 AndroidX와 Kotlin 라이브러리는 Gradle이 해결합니다.

1. `dist/{{release}}/android/m2/`를 프로젝트에 복사합니다(예: `third_party/native-toolkit-m2/`).
2. `settings.gradle.kts`에 저장소로 추가합니다.
3. `app/build.gradle.kts`에 의존성을 추가합니다.
4. Gradle 동기화를 실행하고 빌드합니다.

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
    // Kotlin API입니다.
    implementation("io.github.kimjh4941:android-native-toolkit:{{lib.android}}")
    // C ABI입니다. C나 다른 언어에서 라이브러리를 호출하는 경우에 추가합니다. 실행 시 Kotlin API가 필요하며
    // 이를 런타임 의존성으로 가져옵니다. 앱 자체의 Kotlin, Java 코드도 Kotlin API를 호출한다면
    // 위의 줄도 남겨 두세요.
    implementation("io.github.kimjh4941:android-native-toolkit-capi:{{lib.android}}")
}
```

<!-- id: option-b-the-aar-files src: 6468ed6f -->
### 방법 B: AAR 파일

AAR 파일을 직접 배치하는 경우 Gradle은 그 의존 대상을 알 수 없으므로, 아래 의존성도 함께 추가해 주세요.

1. `android-native-toolkit-{{lib.android}}.aar`(C ABI를 사용하는 경우 `android-native-toolkit-capi-{{lib.android}}.aar`도)를 `app/libs`에 배치합니다.
2. `app/build.gradle.kts`에 AAR과 의존성을 추가합니다.

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation(files("libs/android-native-toolkit-{{lib.android}}.aar"))
    implementation(files("libs/android-native-toolkit-capi-{{lib.android}}.aar")) // C ABI를 사용하는 경우에만

    // AAR이 실행 시 필요로 하는 것입니다.
    implementation("org.jetbrains.kotlin:kotlin-stdlib:2.2.21")
    implementation("org.jetbrains.kotlin:kotlin-parcelize-runtime:2.2.21")
    implementation("androidx.core:core-ktx:1.18.0")
    implementation("androidx.fragment:fragment:1.9.1")
    implementation("androidx.media:media:1.8.0")
    implementation("androidx.startup:startup-runtime:1.2.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.9.0")
}
```

<!-- ntk-android-dependencies: the list above is checked against the Gradle Module Metadata of the release by scripts/check_android_dist.py -->

<!-- id: initialization src: 43759eea -->
### 초기화

라이브러리는 앱이 시작될 때 AndroidX App Startup(`androidx.startup.InitializationProvider`. AAR이 병합된 매니페스트에 추가합니다)을 통해 스스로 초기화됩니다. 따로 호출할 것은 없습니다.

App Startup이 먼저 실행되지 않는 다음 경우에는 첫 호출 전에 직접 초기화해 주세요.

- 앱이 App Startup을 비활성화한 경우(또는 병합된 매니페스트에서 라이브러리의 initializer를 제거한 경우)
- 앱의 기본 프로세스가 아닌 다른 프로세스에서 라이브러리를 호출하는 경우(App Startup은 기본 프로세스에서만 실행됩니다)
- 직접 만든 `ContentProvider`에서 호출하는 경우(App Startup의 것보다 먼저 생성될 수 있습니다)

방법:

- Kotlin API: 첫 Activity의 `onCreate`에서 그 Activity를 넘겨 `LibraryRuntime.ensureInitialized(activity)`(`com.jonghyunkim.nativetoolkit.common.runtime`)를 호출합니다. 라이브러리는 그 이후로 포그라운드 Activity를 추적합니다. 애플리케이션 컨텍스트만 넘기면 이미 화면에 표시된 Activity를 놓치며, 다음 Activity가 시작될 때까지 다이얼로그와 권한 요청은 "포그라운드에 없음"으로 완료됩니다
- C ABI: C에서는 `ntk_android_init(env, activity)`, Kotlin에서는 `NativeToolkitCApi.init(activity)`를 호출합니다. 다이얼로그 등 포그라운드에서 동작하는 기능이 Activity를 찾을 수 있도록, 현재 Activity가 있으면 넘겨 주세요. 둘 다 기다리지 않습니다. `ntk_android_init`은 `NTK_ANDROID_ERROR_IN_PROGRESS`(다른 스레드가 초기화 중)나 `NTK_ANDROID_ERROR_JNI_FAILURE`를, `NativeToolkitCApi.init`은 `IN_PROGRESS`나 `RETRYABLE_ERROR`를 반환할 수 있습니다. 그 경우 나중에 다시 호출해 주세요. C ABI가 준비되었는지는 `ntk_android_is_initialized()`로 확인할 수 있습니다

<!-- id: permissions-and-components-added-to-your-app src: 28d3fa26 -->
### 앱에 추가되는 권한과 컴포넌트

Kotlin API AAR은 알림 기능이 사용하는 권한을 선언하며, 이 권한들은 앱의 매니페스트에 병합됩니다. 필요 없는 것은 `tools:node="remove"`로 제거해 주세요.

| 권한 | 없을 때 동작하지 않는 것 | 함께 제거할 것 |
|---|---|---|
| `POST_NOTIFICATIONS` | Android 13 이상에서 알림이 표시되지 않습니다. `hasPermission`은 false가 되고 권한 요청은 즉시 거부됩니다 | - |
| `RECEIVE_BOOT_COMPLETED` | 기기 재부팅 후 예약 알림이 복원되지 않습니다 | - |
| `SCHEDULE_EXACT_ALARM` | 예약에 부정확한 알람을 사용합니다(`canScheduleExactAlarms`는 false) | - |
| `USE_FULL_SCREEN_INTENT` | 전체 화면 인텐트가 헤드업 알림으로 표시됩니다 | - |
| `FOREGROUND_SERVICE` | 진행 상황 알림과 통화 스타일 알림이 포어그라운드 서비스를 시작할 수 없습니다 | 아래 두 서비스. 해당 API도 호출하지 마세요 |
| `FOREGROUND_SERVICE_DATA_SYNC` | 진행 상황 알림이 포어그라운드 서비스를 시작할 수 없습니다 | `com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundService` |
| `FOREGROUND_SERVICE_SPECIAL_USE` | 통화 스타일 알림이 포어그라운드 서비스를 시작할 수 없습니다 | `com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService` |

**AndroidManifest.xml(앱 측):**

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:tools="http://schemas.android.com/tools">

    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_DATA_SYNC" tools:node="remove" />

    <application>
        <service
            android:name="com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundService"
            tools:node="remove" />
    </application>
</manifest>
```

<!-- id: debug-log src: 5d5409c4 -->
### 디버그 로그

라이브러리는 경고와 오류를 logcat에 출력합니다. 받은 호출까지 보려면 기기에서 디버그 로그를 켠 뒤 앱을 사용합니다. 다시 빌드할 필요는 없습니다.

```bash
adb shell setprop log.tag.NativeToolkit DEBUG
```

logcat에 태그가 `ntk`(C ABI)인 줄과 `com.jonghyunkim.nativetoolkit`으로 시작하는 태그(Kotlin 코드)의 줄이 나옵니다. 이 설정은 기기를 다시 시작할 때까지 유지됩니다. `DEBUG` 대신 `INFO`를 지정하면 꺼집니다. 클립보드 내용, 대화 상자 입력, 알림 문구와 `data` 값, 공유하는 문구와 파일 이름은 기록하지 않습니다. 나오는 것은 많아야 길이나 유무뿐입니다. 대화 상자의 제목, 메시지, 항목, 버튼 문구는 기록됩니다.

<!-- id: crash-reports src: ed6d1e77 -->
### 크래시 리포트

앱이 네이티브 코드에서 크래시하면 logcat과 tombstone에는 `libntk.so`의 줄이 주소로 나옵니다. C ABI의 AAR에는 앱에 들어가는 작은 라이브러리 외에 Prefab용으로 디버그 심볼이 포함된 라이브러리가 들어 있습니다. Android NDK의 `ndk-stack`에 이것을 넘기면 주소를 함수 이름과 줄 번호로 바꿀 수 있습니다.

```bash
unzip android-native-toolkit-capi-{{lib.android}}.aar 'prefab/*' -d ntk
ndk-stack -sym ntk/prefab/modules/ntk/libs/android.arm64-v8a -dump crash.txt
```

앱에 넣은 것과 같은 릴리스의 AAR을 사용해 주세요. x86_64 기기에서 난 크래시에는 `android.x86_64`를 사용합니다. Kotlin 클래스의 이름은 AAR 안에서도 그대로입니다. 앱을 R8으로 빌드하는 경우 앱의 `mapping.txt`에 라이브러리 클래스도 포함됩니다.

<!-- id: c-abi src: 46386d2b -->
### C ABI

C ABI는 C, C++, 그리고 다른 언어에서 라이브러리를 호출하는 앱을 위한 것입니다. Kotlin, Java 앱은 Kotlin API를 직접 호출해 주세요. C ABI를 거치면 JNI 왕복만 늘어날 뿐입니다.

- 앱은 Kotlin, Java 코드를 가진 일반 Android 앱입니다(`android:hasCode="true"`). C 함수는 JNI를 통해 Kotlin API를 호출하므로, AAR의 Kotlin 클래스와 매니페스트 항목이 앱에 포함되어 있어야 합니다. `libntk.so`만 복사해서는 동작하지 않습니다
- `libntk.so`는 `arm64-v8a`와 `x86_64`용으로만 빌드되어 있습니다. 32비트 기기나 32비트 ABI만으로 빌드한 앱에는 이 라이브러리가 없습니다. 앱은 시작되지만 `libntk.so` 로드에 실패합니다(예: C#에서는 `DllNotFoundException`). 이를 처리하거나 앱을 64비트 ABI만으로 빌드해 주세요. C ABI AAR에 의존하는 모듈에서 Prefab이 활성화되어 있고 32비트 ABI용 네이티브 코드를 빌드하는 경우, 그 코드가 `ntk::ntk`를 사용하지 않더라도 빌드 자체가 `CXX1210`으로 중단됩니다(아래 참조)
- 완료, 이벤트, 수락된 호출의 `release`는 Android 메인 스레드에서 전달되며, 호출한 스레드가 아닙니다. 콜백을 등록한 스레드에서만 콜백을 받을 수 있는 런타임은 C ABI를 그대로 사용할 수 없습니다. (입구에서 거부된 호출은 오류를 반환하고, 반환하기 전에 호출한 스레드에서 `release`를 호출합니다. 완료는 전달되지 않습니다)
- 다이얼로그, Share, 설정 화면, 아직 허용되지 않은 알림 권한 요청은 앱이 포그라운드에 있어야 합니다. 백그라운드에서 호출하면 `NOT_FOREGROUND`로 완료됩니다

CMake를 사용하는 C, C++에서는 AAR이 Prefab을 통해 헤더와 `libntk.so`를 제공합니다.

**app/build.gradle.kts:**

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

**CMakeLists.txt:**

```cmake
find_package(ntk REQUIRED CONFIG)
target_link_libraries(your_library PRIVATE ntk::ntk)
```

`ntk::ntk`를 사용하는 CMake 빌드는 위와 같이 64비트 ABI로 한정해 주세요. Prefab에는 32비트 ABI용 `libntk.so`가 없습니다. Android Gradle Plugin은 CMake 빌드가 대상으로 하는 모든 ABI에 대해 Prefab 패키지를 검사하고 `CXX1210`으로 중단됩니다. `CMakeLists.txt`의 `if()`로는 이를 피할 수 없습니다. 앱에 자체 32비트 네이티브 코드도 포함된다면, Prefab을 사용하지 않는 별도의 모듈에서 빌드해 주세요.

다른 언어에서는 앱이 시작된 뒤 `libntk.so`를 이름(`ntk`)으로 로드합니다. 함수, 스레드, 오류는 각 기능 페이지의 Android 절에 있는 C ABI 항목에 정리되어 있습니다.

C ABI AAR에는 R8 규칙이 포함되어 있으므로, minify를 활성화한 릴리스 빌드에서도 추가 설정이 필요 없습니다. 앱이 App Startup을 비활성화하고 `NativeToolkitCApi.init`을 리플렉션이나 다른 런타임에서 호출하는 경우에는 해당 클래스를 keep해 주세요. `NativeToolkitCApi`는 Kotlin의 `object`이며 `init`은 static이 아닙니다. `INSTANCE` 필드에 대해 호출해 주세요(Java에서는 `NativeToolkitCApi.INSTANCE.init(activity)`).

```
-keep class com.jonghyunkim.nativetoolkit.capi.NativeToolkitCApi { *; }
-keep class com.jonghyunkim.nativetoolkit.capi.NativeToolkitCApi$InitResult { *; }
```
