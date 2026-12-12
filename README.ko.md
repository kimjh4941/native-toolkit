# native-toolkit

네이티브 앱에서 사용할 수 있는 네이티브 플랫폼 기능을 플랫폼별로 모아둔 툴킷입니다.

- Android: Kotlin API와 그 위의 C ABI
- iOS: Swift API와 그 위의 C ABI
- macOS: Swift API와 그 위의 C ABI
- Windows: C++ API와 그 위의 C ABI

OS별 기능 목록은 매뉴얼(`docs/<version>/manual/index.ko.md`)을 참고합니다.

> 목표: 네이티브 앱에서 각 OS의 표준 기능을 공통된 호출 방식으로 사용할 수 있게 한다.

다른 언어 README:

- English: [README.md](README.md)
- Japanese: [README.ja.md](README.ja.md)

## 빠른 시작

1. 사전 빌드 산출물을 사용할 경우 `dist/<version>/` 에서 OS별 파일을 가져옵니다.
2. 연동 절차는 `docs/<version>/manual/index.ko.md` 를 확인합니다.
3. API 참조는 `docs/<version>/` 또는 `docs/latest/` 를 사용합니다.

예시 (`1.15.0`):

- 매뉴얼: `docs/1.15.0/manual/index.ko.md`
- 배포 문서: `docs/1.15.0/manual/`

## 상세 문서

- 최신(한국어): [docs/latest/manual/index.ko.md](docs/latest/manual/index.ko.md)
- 최신(English): [docs/latest/manual/index.md](docs/latest/manual/index.md)
- 최신(日本語): [docs/latest/manual/index.ja.md](docs/latest/manual/index.ja.md)

## 버전

- 현재 릴리스: 1.15.0
- 최신 공개 문서 버전: [docs/latest/VERSION.txt](docs/latest/VERSION.txt)

## 지원 OS (1.15.0)

- Android 12 이상
- iOS 18 이상
- Windows 11 이상
- macOS 15 이상

## 배포 산출물 (1.15.0)

- Android:
  - `dist/1.15.0/android/android-native-toolkit-2.0.0.aar`(Kotlin API)
  - `dist/1.15.0/android/android-native-toolkit-capi-2.0.0.aar`(C ABI)
- iOS:
  - `dist/1.15.0/ios/ios-native-toolkit-2.0.0.xcframework`(Swift API)
  - `dist/1.15.0/ios/ios-native-toolkit-capi-2.0.0.xcframework`(C ABI), 헤더는 `dist/1.15.0/ios/include/NativeToolkitC/`
- macOS:
  - `dist/1.15.0/mac/mac-native-toolkit-2.0.0.xcframework`(Swift API)
  - `dist/1.15.0/mac/mac-native-toolkit-capi-2.0.0.xcframework`(C ABI), 헤더는 `dist/1.15.0/mac/include/NativeToolkitC/`
- Windows:
  - `dist/1.15.0/windows/windows-native-toolkit-2.0.0.nupkg`(C++ API)
  - `dist/1.15.0/windows/windows-native-toolkit-capi-2.0.0.nupkg`(C ABI)

## 포함 모듈(개요)

### Android

- `android/android_library`
  - 핵심: `AndroidDialogFragment` / Android 알림 API / `ShareUseCases` / `ClipboardUseCases`
  - 지원: Simple / Confirm / Single Choice / Multi Choice / Text Input / Login / Notification / Share / Clipboard
  - 문서: Dokka

- `android/android_library_capi` (AAR `android-native-toolkit-capi`의 `libntk.so`)
  - Kotlin API 위의 범용 C ABI: `ntk_*` 함수, UTF-8 문자열, 불투명 핸들
  - 헤더: `android/android_library_capi/src/main/cpp/include/NativeToolkitC/`
  - C, C++, C#, Rust 등 다른 언어용

### iOS

- `ios/IosLibrary`
  - 핵심: `IosDialogManager` / `IosNotificationManager` / `IosShareManager` / `IosClipboardManager`
  - 지원: Alert / Confirm / Destructive / ActionSheet / TextInput / Login / Notification / Share / Clipboard
  - 문서: DocC (`.docc`)

- `ios/IosLibraryCApi` (XCFramework `ios-native-toolkit-capi`의 `IosLibraryCApi.framework`)
  - Swift API 위의 범용 C ABI: `ntk_*` 함수, UTF-8 문자열, 불투명 핸들
  - 헤더: `ios/IosLibraryCApi/include/NativeToolkitC/`
  - 문서: Doxygen (`ios/IosLibraryCApi/Doxyfile`)
  - C, C++, C#, Rust 등 다른 언어용

### macOS

- `mac/MacLibrary`
  - 핵심: `MacDialogManager` / `MacNotificationManager` / `MacShareManager` / `MacClipboardManager`
  - 지원: Alert / File / MultiFile / Folder / MultiFolder / Save / Notification / Share / Clipboard
  - 문서: DocC (`.docc`)

- `mac/MacLibraryCApi` (XCFramework `mac-native-toolkit-capi`의 `MacLibraryCApi.framework`, macOS 2.0.0부터)
  - Swift API 위의 범용 C ABI: `ntk_*` 함수, UTF-8 문자열, 불투명 핸들
  - 헤더: `mac/MacLibraryCApi/include/NativeToolkitC/`
  - C, C++, C#, Rust 등 다른 언어용

### Windows

- `windows/WindowsLibrary` (`WindowsLibrary.vcxproj`, 정적 라이브러리)
  - C++ API: `NativeToolkit::Dialog`, `NativeToolkit::Notification`, `NativeToolkit::Clipboard`
  - 헤더: `windows/WindowsLibrary/include/NativeToolkit/`
  - 네이티브 C++ 앱은 `windows/WindowsLibrary/build/NativeToolkit.WindowsLibrary.props`로 링크
  - 문서: Doxygen (`windows/WindowsLibrary/Doxyfile`)

- `windows/WindowsLibraryCApi` (DLL, `NativeToolkitC.dll`)
  - C++ API 위의 범용 C ABI: `ntk_*` 함수, UTF-8 문자열, 불투명 핸들
  - 헤더: `windows/WindowsLibraryCApi/include/NativeToolkitC/`
  - C#, Rust, Python 등 다른 언어용

## 디렉터리 구조

```text
android/
  android_library/
  android_library_capi/
  AndroidLibraryExample/

ios/
  IosWorkspace.xcworkspace  # 아래 3개 프로젝트를 엽니다
  IosLibrary/
  IosLibraryCApi/
  IosLibraryExample/
  generate_docc.sh

mac/
  MacWorkspace.xcworkspace  # 아래 3개 프로젝트를 엽니다
  MacLibrary/
  MacLibraryCApi/
  MacLibraryExample/
  generate_docc.sh

windows/
  WindowsLibrary/           # C++ API (정적 라이브러리)
  WindowsLibraryCApi/       # C ABI (DLL)
  WindowsLibraryExample/

manual/
  <version>/

docs/
  <version>/
  latest/
```

## 필요 환경

- Android: JDK 11 / Android SDK / Android Studio
- iOS: 소스에서 라이브러리를 빌드하려면 Xcode 26.4 이상(Swift 6.3)이 필요합니다(1.14.0은 Xcode 26.6으로 빌드). 빌드된 framework를 사용하는 앱은 매뉴얼을 참고하세요(Xcode 26.3 이상. C ABI만 사용하는 앱은 Xcode 26이면 모두 가능)
- macOS: 소스에서 라이브러리를 빌드하려면 Xcode 26.4 이상(Swift 6.3)이 필요합니다(`dist/1.15.0/mac`의 macOS 2.0.0 framework는 Xcode 26.6으로 빌드)
- Windows: Visual Studio 2022(C++), 문서 생성 시 Doxygen

## 빌드(배포 산출물)

```bash
# Android AAR (전체 모듈)
./scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v 2.0.0 -r 1.15.0 --m2

# iOS XCFramework (전체 모듈). Xcode 26.4 이상이 필요하며 DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer 로 선택
./scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/ios

# macOS XCFramework (전체 모듈). Xcode 26.4 이상이 필요하며 DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer 로 선택
./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v 2.0.0 --output-dir dist/1.15.0/mac

# Windows C ABI (DLL, import 라이브러리, 헤더)
./scripts/windows/build_windows_library_dll.ps1 -c release -v 2.0.0
```

## API 문서 생성

### Android

```bash
cd android
./gradlew :android_library:dokkaGeneratePublicationHtml
```

### iOS (DocC)

```bash
cd ios
./generate_docc.sh
```

### iOS C ABI (Doxygen)

```bash
cd ios/IosLibraryCApi
doxygen Doxyfile
```

### macOS (DocC)

```bash
cd mac
./generate_docc.sh
```

### macOS C ABI (Doxygen)

```bash
cd mac/MacLibraryCApi
doxygen Doxyfile
```

### Windows (Doxygen)

```bash
cd windows/WindowsLibrary
doxygen Doxyfile
```

## 문서 배포(version / latest)

`docs/<version>/` 를 생성하고, `docs/latest/` 는 `docs/` 내 가장 높은 버전으로 갱신됩니다.

```bash
./scripts/common/publish_docs.sh 1.15.0
```

생성 없이 복사만 할 경우:

```bash
./scripts/common/publish_docs.sh 1.15.0 --skip-build
```

manual 복사 원본은 `manual/<version>/` 입니다.

## 네이티브 연동 참조 경로

플랫폼별 네이티브 연동은 “코어 라이브러리” 문서를 시작점으로 확인하세요.

- Android: `android/android_library/MODULE.md`
- iOS: `ios/IosLibrary/IosLibrary/IosLibrary.docc/IosLibrary.md`
- macOS: `mac/MacLibrary/MacLibrary/MacLibrary.docc/MacLibrary.md`
- Windows: `windows/WindowsLibrary/include/NativeToolkit/` (C++ API), `windows/WindowsLibraryCApi/include/NativeToolkitC/` (C ABI)

## Unity Native Toolkit (Unity 6)

- Unity 6 이상에서 네이티브 기능을 제공하는 툴킷입니다.
- 패키지에는 Android / iOS / Windows / macOS용 네이티브 플러그인과 샘플 씬이 포함되며, 각 플랫폼의 네이티브 기능을 싱글톤 API로 다룰 수 있습니다.
- Editor 창에서 네이티브 라이브러리와 Gradle / Xcode 설정을 추가해, 빌드 후 프로젝트 정리 과정을 워크플로우로 구성할 수 있습니다.
- Repository: [unity-native-plugin](https://github.com/kimjh4941/unity-native-plugin)

## 라이선스

Apache License 2.0 (자세한 내용은 `LICENSE` 참조).
