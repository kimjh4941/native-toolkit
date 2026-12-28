# native-toolkit

네이티브 앱에서 사용할 수 있는 네이티브 플랫폼 기능을 플랫폼별로 모아둔 툴킷입니다.

- Android: Kotlin API와 그 위의 C ABI
- iOS: Swift API와 그 위의 C ABI
- macOS: Swift API와 그 위의 C ABI
- Windows: C++ API와 그 위의 C ABI

OS별 기능 목록은 [매뉴얼](https://kimjh4941.github.io/native-toolkit/latest/ko/)을 참고합니다.

> 목표: 네이티브 앱에서 각 OS의 표준 기능을 공통된 호출 방식으로 사용할 수 있게 한다.

다른 언어 README:

- English: [README.md](README.md)
- Japanese: [README.ja.md](README.ja.md)

## 빠른 시작

1. [최신 릴리스](https://github.com/kimjh4941/native-toolkit/releases/latest)에서 OS별 zip을 내려받습니다([배포 산출물](#배포-산출물)).
2. 연동 절차는 [매뉴얼](https://kimjh4941.github.io/native-toolkit/latest/ko/)에서 해당 OS의 가이드를 확인합니다.
3. API 참조는 매뉴얼 사이드바의 "API 레퍼런스"에서 엽니다.

## 문서

- 최신: [한국어](https://kimjh4941.github.io/native-toolkit/latest/ko/) / [English](https://kimjh4941.github.io/native-toolkit/latest/) / [日本語](https://kimjh4941.github.io/native-toolkit/latest/ja/)
- [버전 목록](https://kimjh4941.github.io/native-toolkit/)
- 이 저장소에 있는 매뉴얼 원고: [한국어](website/src/content/docs/ko/index.md) / [English](website/src/content/docs/index.md) / [日本語](website/src/content/docs/ja/index.md). 읽을 때는 사이트를 사용합니다(GitHub에서는 이미지가 표시되지 않습니다).

1.15.0까지의 문서는 [docs/](docs/README.md)에 있습니다.

## 버전

- [최신 릴리스](https://github.com/kimjh4941/native-toolkit/releases/latest)
- 이 소스가 설명하는 릴리스와 OS별 라이브러리 버전: [website/release.json](website/release.json)

## 지원 OS

- Android 12 이상
- iOS 18 이상
- Windows 11 이상
- macOS 15 이상

버전 번호가 약속하는 것과 수정이 제공되는 릴리스: [Versions and support](https://kimjh4941.github.io/native-toolkit/latest/spec/versions/)(영어)

버그를 찾으면 [이슈를 등록한다](https://github.com/kimjh4941/native-toolkit/issues/new/choose). 취약점은 이슈에 쓰지 말고 [SECURITY.md](SECURITY.md)(영어)의 방법으로 알린다.

## 배포 산출물

1.16.0부터 [릴리스](https://github.com/kimjh4941/native-toolkit/releases)에 `android`, `ios`, `mac`, `windows`별 `native-toolkit-<version>-<os>.zip`, iOS와 macOS의 디버그 심볼, 확인용 `SHA256SUMS`가 첨부됩니다. 같은 파일은 이 저장소의 `dist/<version>/<os>/`에도 있습니다(1.15.0까지는 여기에만 있습니다).

라이브러리 버전은 OS마다 따로 있습니다.

- Android:
  - `android-native-toolkit-<library version>.aar`(Kotlin API)
  - `android-native-toolkit-capi-<library version>.aar`(C ABI), 헤더는 `include/NativeToolkitC/`
- iOS:
  - `ios-native-toolkit-<library version>.xcframework`(Swift API)
  - `ios-native-toolkit-capi-<library version>.xcframework`(C ABI), 헤더는 `include/NativeToolkitC/`
- macOS:
  - `mac-native-toolkit-<library version>.xcframework`(Swift API)
  - `mac-native-toolkit-capi-<library version>.xcframework`(C ABI), 헤더는 `include/NativeToolkitC/`
- Windows:
  - `windows-native-toolkit-<library version>.nupkg`(C++ API)
  - `windows-native-toolkit-capi-<library version>.nupkg`(C ABI)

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
  - 문서: Doxygen (`windows/WindowsLibraryCApi/Doxyfile`)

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

mac/
  MacWorkspace.xcworkspace  # 아래 3개 프로젝트를 엽니다
  MacLibrary/
  MacLibraryCApi/
  MacLibraryExample/

windows/
  WindowsLibrary/           # C++ API (정적 라이브러리)
  WindowsLibraryCApi/       # C ABI (DLL)
  WindowsLibraryExample/

website/                    # 문서 사이트(매뉴얼 원고와 공개 도구)

manual/
  <version>/                # 1.15.0까지

docs/
  <version>/                # 1.15.0까지
  latest/
```

## 필요 환경

- Android: Gradle 실행에 JDK 17 이상(빌드에 쓰는 JetBrains Runtime 21은 Gradle이 준비) / Android SDK / Android Studio
- iOS: 소스에서 라이브러리를 빌드하려면 Xcode 26.4 이상(Swift 6.3)이 필요합니다. 빌드된 framework를 사용하는 앱은 매뉴얼을 참고하세요(Xcode 26.3 이상. C ABI만 사용하는 앱은 Xcode 26이면 모두 가능)
- macOS: 소스에서 라이브러리를 빌드하려면 Xcode 26.4 이상(Swift 6.3)이 필요합니다
- Windows: Visual Studio 2022(C++)

## 빌드(배포 산출물)

`<version>` 에 릴리스 버전을, `<library version>` 에 라이브러리 버전을 넣습니다.

```bash
# Android AAR (전체 모듈)
./scripts/android/build_android_library_aar.sh -b release -m android_library -m android_library_capi -v "<library version>" -r "<version>" --m2

# iOS XCFramework (전체 모듈). Xcode 26.4 이상이 필요하며 DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer 로 선택
./scripts/ios/build_ios_library_xcframework.sh -c release -m IosLibrary -m IosLibraryCApi -v "<library version>" --output-dir dist/"<version>"/ios

# macOS XCFramework (전체 모듈). Xcode 26.4 이상이 필요하며 DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer 로 선택
./scripts/mac/build_mac_library_xcframework.sh -c release -m MacLibrary -m MacLibraryCApi -v "<library version>" --output-dir dist/"<version>"/mac

# Windows(두 라이브러리, 헤더, NuGet 패키지). Windows에서 실행
./scripts/windows/build_windows_library_dll.ps1 -c release -v "<library version>" -r "<version>" -Package
```

## API 레퍼런스

API 레퍼런스는 문서 사이트의 일부이며, 릴리스마다 한 벌씩 있습니다. GitHub Actions가 소스에서(Dokka, DocC, Doxygen으로) 만들어 매뉴얼과 함께 공개합니다. 저장소에는 두지 않습니다. `docs/<version>/`과 `manual/<version>/`은 1.15.0까지의 문서를 공개했을 때 그대로 남긴 것입니다.

Mac에서 만들려면:

```bash
# 하나만 만들어 변경 결과를 봅니다(경로는 website/api-roots.json에 있습니다)
python3 -I website/scripts/build_api.py make --version "<version>" --only ios/swift --any-tools --out /tmp/api
```

`--only`와 `--any-tools`를 붙이지 않으면 `website/api-tools.json`에 적힌 버전의 Xcode와 Doxygen으로 전부 만듭니다. 사이트 도구 목록은 [scripts/README.md](scripts/README.md)에 있습니다.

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
