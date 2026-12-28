---
title: "Android"
sidebar:
  order: 1
---

<!-- id: supported-platform-android-12-api-31-and-later -->
## Supported platform: Android 12 (API 31) and later

The Android library ships as two AARs:

| AAR | For | Contents |
|---|---|---|
| `android-native-toolkit-{{lib.android}}.aar` | Kotlin and Java callers | The Kotlin API (`com.jonghyunkim.nativetoolkit.*`) |
| `android-native-toolkit-capi-{{lib.android}}.aar` | C, C++ and other languages | The C ABI: `libntk.so` (`arm64-v8a`, `x86_64`), its headers through Prefab, and the Kotlin side it calls. It depends on the Kotlin API AAR |

Requirements:

- `minSdk` 31 or later and `compileSdk` 36 or later
- Android Gradle Plugin 8.9.1 or later (the AndroidX dependencies require it)
- Kotlin 2.1 or later if your app is written in Kotlin (the library needs `kotlin-stdlib` 2.2 or later at run time, which Gradle resolves)
- A minor version of the library can add errors, enum values and new kinds of an existing sealed type: write an `else` branch in Kotlin and `default` in C. See [Versions and support](../../spec/versions.md)

<!-- id: option-a-the-maven-repository-recommended -->
### Option A: the Maven repository (recommended)

`dist/{{release}}/android/m2/` is a Maven repository with both AARs and their dependency information, so Gradle resolves the AndroidX and Kotlin libraries the AARs need.

1. Copy `dist/{{release}}/android/m2/` into your project, for example as `third_party/native-toolkit-m2/`.
2. Add it as a repository in `settings.gradle.kts`.
3. Add the dependency in `app/build.gradle.kts`.
4. Run Gradle sync and build.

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
    // The Kotlin API.
    implementation("io.github.kimjh4941:android-native-toolkit:{{lib.android}}")
    // The C ABI, if you call the library from C or another language. It needs the Kotlin API at run
    // time and brings it as a runtime dependency; keep the line above if your own Kotlin or Java code
    // calls the Kotlin API too.
    implementation("io.github.kimjh4941:android-native-toolkit-capi:{{lib.android}}")
}
```

<!-- id: option-b-the-aar-files -->
### Option B: the AAR files

If you place the AAR files yourself, Gradle does not know what they depend on, so add the dependencies below as well.

1. Place `android-native-toolkit-{{lib.android}}.aar` (and `android-native-toolkit-capi-{{lib.android}}.aar` for the C ABI) in `app/libs`.
2. Add the AARs and the dependencies in `app/build.gradle.kts`.

**app/build.gradle.kts:**

```kotlin
dependencies {
    implementation(files("libs/android-native-toolkit-{{lib.android}}.aar"))
    implementation(files("libs/android-native-toolkit-capi-{{lib.android}}.aar")) // C ABI only

    // What the AARs need at run time.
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

<!-- id: initialization -->
### Initialization

The library initializes itself when the app starts, through AndroidX App Startup (`androidx.startup.InitializationProvider`, which the AARs add to the merged manifest). Nothing has to be called.

Initialize it yourself before the first call when App Startup does not run first:

- your app disables App Startup (or removes the library's initializer from the merged manifest);
- you call the library from a process other than the app's default one (App Startup runs in the default process only);
- you call it from your own `ContentProvider`, which may be created before App Startup's.

How:

- Kotlin API: `LibraryRuntime.ensureInitialized(activity)` (`com.jonghyunkim.nativetoolkit.common.runtime`), from the first Activity's `onCreate`, passing that Activity. The library tracks the foreground Activity from then on; given only the application context, it misses the Activity already on screen, and dialogs and the permission request complete with "not in the foreground" until the next Activity starts
- C ABI: `ntk_android_init(env, activity)` from C, or `NativeToolkitCApi.init(activity)` from Kotlin. Pass the current Activity if there is one, so that dialogs and other foreground features can find it. Neither waits: `ntk_android_init` may return `NTK_ANDROID_ERROR_IN_PROGRESS` (another thread is initializing) or `NTK_ANDROID_ERROR_JNI_FAILURE`, and `NativeToolkitCApi.init` `IN_PROGRESS` or `RETRYABLE_ERROR`; call it again later. `ntk_android_is_initialized()` tells whether the C ABI is ready

<!-- id: permissions-and-components-added-to-your-app -->
### Permissions and components added to your app

The Kotlin API AAR declares the permissions its notification features use, and they are merged into your app's manifest. Remove the ones you do not need with `tools:node="remove"`:

| Permission | What stops working without it | Also remove |
|---|---|---|
| `POST_NOTIFICATIONS` | Notifications are not shown on Android 13 and later; `hasPermission` is false and a permission request is denied at once | - |
| `RECEIVE_BOOT_COMPLETED` | Scheduled notifications are not restored after a reboot | - |
| `SCHEDULE_EXACT_ALARM` | Schedules use inexact alarms (`canScheduleExactAlarms` is false) | - |
| `USE_FULL_SCREEN_INTENT` | Full-screen intents show as heads-up notifications | - |
| `FOREGROUND_SERVICE` | Progress and call-style notifications cannot start their foreground services | Both services below, and do not call those APIs |
| `FOREGROUND_SERVICE_DATA_SYNC` | Progress notifications cannot start their foreground service | `com.jonghyunkim.nativetoolkit.notification.presentation.progress.ProgressForegroundService` |
| `FOREGROUND_SERVICE_SPECIAL_USE` | Call-style notifications cannot start their foreground service | `com.jonghyunkim.nativetoolkit.notification.presentation.call.CallStyleForegroundService` |

**AndroidManifest.xml (your app):**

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

<!-- id: debug-log -->
### Debug log

The library writes warnings and errors to logcat. To also see each call it receives, turn its debug log on for the device, then use the app; nothing has to be rebuilt:

```bash
adb shell setprop log.tag.NativeToolkit DEBUG
```

Logcat then shows lines with the tag `ntk` (the C ABI) or a tag that starts with `com.jonghyunkim.nativetoolkit` (the Kotlin code). The setting lasts until the device restarts; `INFO` in place of `DEBUG` turns it off. Clipboard text, dialog input, notification texts and data values, and shared texts and file names are never logged: at most their length or whether they are there. The titles, messages, items and button texts of dialogs are logged.

<!-- id: crash-reports -->
### Crash reports

In a native crash of your app, logcat and the tombstone show the frames in `libntk.so` as addresses. The C ABI's AAR carries the library with its debug symbols for Prefab, next to the smaller one that goes into your app. `ndk-stack` from the Android NDK turns the addresses into functions and lines with it:

```bash
unzip android-native-toolkit-capi-{{lib.android}}.aar 'prefab/*' -d ntk
ndk-stack -sym ntk/prefab/modules/ntk/libs/android.arm64-v8a -dump crash.txt
```

Use the AAR of the release your app was built with, and `android.x86_64` for a crash on an x86_64 device. The Kotlin classes keep their names in the AARs. When your app is built with R8, its own `mapping.txt` covers them too.

<!-- id: c-abi -->
### C ABI

The C ABI is for apps that call the library from C, C++ or another language. A Kotlin or Java app calls the Kotlin API directly; going through the C ABI would only add a round trip through JNI.

- The app is an ordinary Android app with Kotlin or Java code (`android:hasCode="true"`): the C functions call the Kotlin API through JNI, and the AAR's Kotlin classes and manifest entries must be in the app. Copying `libntk.so` alone does not work
- `libntk.so` is built for `arm64-v8a` and `x86_64` only. On a 32-bit device, or in an app built only for 32-bit ABIs, the library is not there: the app still starts, but loading `libntk.so` fails (for example `DllNotFoundException` in C#). Handle that, or build your app for 64-bit ABIs only. If a module that depends on the C ABI AAR has Prefab enabled and builds native code for a 32-bit ABI, the build itself stops with `CXX1210` (see below), even when that code does not use `ntk::ntk`.
- Completions, events and the `release` of an accepted call come on the Android main thread, which is not your thread. A runtime that can only take callbacks on the thread that registered them cannot use the C ABI as is. (A call rejected at the entry returns its error and calls `release` on the calling thread before it returns; it never completes)
- Dialogs, Share, the settings screens and a notification permission request that has not been granted yet need the app in the foreground; called from the background they complete with `NOT_FOREGROUND`

For C and C++ with CMake, the AAR provides the headers and `libntk.so` through Prefab:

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

Limit the CMake build that uses `ntk::ntk` to the 64-bit ABIs as above. Prefab has no `libntk.so` for 32-bit ABIs, and the Android Gradle Plugin checks the Prefab package for every ABI the CMake build targets and stops with `CXX1210`; an `if()` in `CMakeLists.txt` does not avoid that. If your app also ships 32-bit native code of its own, build it in a separate module that does not use Prefab.

Other languages load `libntk.so` by name (`ntk`) after the app has started. Each feature page's Android section has a C ABI part with the functions, the threads and the errors.

The C ABI ships an R8 rule in its AAR, so minified release builds need nothing more. If your app disables App Startup and calls `NativeToolkitCApi.init` by reflection or from another runtime, keep that class. `NativeToolkitCApi` is a Kotlin `object` and `init` is not static: call it on the `INSTANCE` field (from Java, `NativeToolkitCApi.INSTANCE.init(activity)`).

```
-keep class com.jonghyunkim.nativetoolkit.capi.NativeToolkitCApi { *; }
-keep class com.jonghyunkim.nativetoolkit.capi.NativeToolkitCApi$InitResult { *; }
```
